import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority, TaskStatus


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


def test_stats_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/stats")
    assert response.status_code == 401


def test_stats_empty_dataset_returns_zeros_and_null_average(client: TestClient) -> None:
    _, headers = _register_and_login(client, "empty_stats@example.com")

    response = client.get("/api/stats", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "total_tasks": 0,
        "completed_tasks": 0,
        "pending_tasks": 0,
        "average_completion_time_hours": None,
        "status_breakdown": {"todo": 0, "in_progress": 0, "done": 0},
        "priority_breakdown": {"low": 0, "medium": 0, "high": 0},
    }


def test_stats_computes_counts_and_average_completion_time(
    client: TestClient,
    db_session: Session,
) -> None:
    user_id, headers = _register_and_login(client, "math_stats@example.com")
    base = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)

    tasks = [
        # Completed in 2.0 hours
        Task(
            user_id=user_id,
            title="Completed A",
            status=TaskStatus.DONE,
            priority=TaskPriority.HIGH,
            created_at=base,
            completed_at=base + timedelta(hours=2),
        ),
        # Completed in 5.5 hours -> avg = (2.0 + 5.5) / 2 = 3.75 hours
        Task(
            user_id=user_id,
            title="Completed B",
            status=TaskStatus.DONE,
            priority=TaskPriority.MEDIUM,
            created_at=base,
            completed_at=base + timedelta(hours=5, minutes=30),
        ),
        # Pending: todo
        Task(
            user_id=user_id,
            title="Pending todo",
            status=TaskStatus.TODO,
            priority=TaskPriority.LOW,
            created_at=base,
            completed_at=None,
        ),
        # Pending: in-progress
        Task(
            user_id=user_id,
            title="Pending in progress",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            created_at=base,
            completed_at=None,
        ),
    ]
    db_session.add_all(tasks)
    db_session.commit()

    response = client.get("/api/stats", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "total_tasks": 4,
        "completed_tasks": 2,
        "pending_tasks": 2,
        "average_completion_time_hours": 3.75,
        "status_breakdown": {"todo": 1, "in_progress": 1, "done": 2},
        "priority_breakdown": {"low": 1, "medium": 1, "high": 2},
    }


def test_stats_are_strictly_isolated_between_users(
    client: TestClient,
    db_session: Session,
) -> None:
    user_a_id, headers_a = _register_and_login(client, "stats_user_a@example.com")
    _, headers_b = _register_and_login(client, "stats_user_b@example.com")
    base = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)

    db_session.add(
        Task(
            user_id=user_a_id,
            title="User A private task",
            status=TaskStatus.DONE,
            priority=TaskPriority.HIGH,
            created_at=base,
            completed_at=base + timedelta(hours=10),
        )
    )
    db_session.commit()

    stats_a = client.get("/api/stats", headers=headers_a).json()
    stats_b = client.get("/api/stats", headers=headers_b).json()

    assert stats_a["total_tasks"] == 1
    assert stats_a["completed_tasks"] == 1
    assert stats_a["average_completion_time_hours"] == 10.0

    assert stats_b["total_tasks"] == 0
    assert stats_b["completed_tasks"] == 0
    assert stats_b["average_completion_time_hours"] is None