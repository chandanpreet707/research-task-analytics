import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories.analytics_repository import AnalyticsRepository
from app.services.forecast_service import ForecastService, build_moving_average_forecast


def _register_and_login(
    client: TestClient,
    email: str,
    password: str = "StrongPass123!",
) -> tuple[uuid.UUID, dict[str, str]]:
    client.post("/api/auth/register", json={"email": email, "password": password})
    login = client.post("/api/auth/login", json={"email": email, "password": password}).json()
    user_id = uuid.UUID(login["user"]["id"])
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    return user_id, headers


def test_pure_moving_average_handles_missing_days_and_known_math() -> None:
    today = date(2026, 12, 8)
    # 56 total completions across 28 days => daily_avg = 2.0, 7-day total = 14.0
    counts = {
        date(2026, 11, 10): 20,  # first day of 28-day window (today - 28)
        date(2026, 11, 25): 16,
        date(2026, 12, 7): 20,   # last day of 28-day window (yesterday)
    }

    result = build_moving_average_forecast(counts_by_date=counts, today_utc=today)

    assert result.window_days == 28
    assert result.horizon_days == 7
    assert result.window_start_utc == date(2026, 11, 10)
    assert result.window_end_utc == date(2026, 12, 7)
    assert len(result.historical_daily) == 28
    assert sum(1 for d in result.historical_daily if d.completed_count == 0) == 25
    assert result.daily_moving_average == 2.0
    assert result.predicted_7_day_total == 14.0
    assert len(result.daily_predictions) == 7
    assert result.daily_predictions[0].date == date(2026, 12, 8)
    assert result.daily_predictions[-1].date == date(2026, 12, 14)


def test_forecast_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/forecast")
    assert response.status_code == 401


def test_forecast_empty_dataset_returns_zero_series(client: TestClient) -> None:
    _, headers = _register_and_login(client, "empty_forecast@example.com")

    response = client.get("/api/forecast", headers=headers)
    assert response.status_code == 200
    body = response.json()

    assert body["window_days"] == 28
    assert body["horizon_days"] == 7
    assert len(body["historical_daily"]) == 28
    assert all(day["completed_count"] == 0 for day in body["historical_daily"])
    assert body["daily_moving_average"] == 0.0
    assert body["predicted_7_day_total"] == 0.0
    assert len(body["daily_predictions"]) == 7
    assert all(day["predicted_completions"] == 0.0 for day in body["daily_predictions"])


def test_forecast_excludes_today_and_older_than_window_and_isolates_users(
    client: TestClient,
    db_session: Session,
) -> None:
    user_a_id, headers_a = _register_and_login(client, "forecast_a@example.com")
    _, headers_b = _register_and_login(client, "forecast_b@example.com")

    today_utc = datetime.now(UTC).date()
    today_midnight = datetime(today_utc.year, today_utc.month, today_utc.day, tzinfo=UTC)

    tasks = [
        # Inside 28-day window: 28 tasks total => daily avg = 1.0, 7-day total = 7.0
        *[
            Task(
                user_id=user_a_id,
                title=f"In-window task {i}",
                status=TaskStatus.DONE,
                priority=TaskPriority.MEDIUM,
                created_at=today_midnight - timedelta(days=10, hours=2),
                completed_at=today_midnight - timedelta(days=(i % 28) + 1) + timedelta(hours=12),
            )
            for i in range(28)
        ],
        # Excluded: completed today (incomplete UTC day)
        Task(
            user_id=user_a_id,
            title="Completed today",
            status=TaskStatus.DONE,
            priority=TaskPriority.HIGH,
            created_at=today_midnight - timedelta(hours=1),
            completed_at=today_midnight + timedelta(minutes=30),
        ),
        # Excluded: completed 29 days ago (outside 28-day window)
        Task(
            user_id=user_a_id,
            title="Too old",
            status=TaskStatus.DONE,
            priority=TaskPriority.LOW,
            created_at=today_midnight - timedelta(days=30),
            completed_at=today_midnight - timedelta(days=29, hours=-6),
        ),
        # Excluded: not done
        Task(
            user_id=user_a_id,
            title="Still pending",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            created_at=today_midnight - timedelta(days=2),
            completed_at=None,
        ),
    ]
    db_session.add_all(tasks)
    db_session.commit()

    # Verify User A's forecast
    resp_a = client.get("/api/forecast", headers=headers_a)
    assert resp_a.status_code == 200
    body_a = resp_a.json()
    assert body_a["daily_moving_average"] == 1.0
    assert body_a["predicted_7_day_total"] == 7.0
    assert sum(d["completed_count"] for d in body_a["historical_daily"]) == 28

    # Verify User B is isolated from User A's completions
    resp_b = client.get("/api/forecast", headers=headers_b)
    assert resp_b.status_code == 200
    assert resp_b.json()["predicted_7_day_total"] == 0.0

    # Verify SQL aggregation and Python-side baseline produce identical outputs
    service = ForecastService(AnalyticsRepository(db_session))
    sql_result = service.get_user_forecast(user_a_id, use_python_aggregation=False)
    py_result = service.get_user_forecast(user_a_id, use_python_aggregation=True)
    assert sql_result == py_result