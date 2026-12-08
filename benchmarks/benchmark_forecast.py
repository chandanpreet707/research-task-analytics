"""
Reproducible HTTP performance benchmark for GET /api/forecast.

Compares three implementations on the exact same 50,000-row synthetic dataset
in `research_tasks_test` with a fixed random seed:
  1. Python-side aggregation (unindexed)
  2. PostgreSQL-side aggregation (unindexed)
  3. PostgreSQL-side aggregation + composite partial index (idx_tasks_user_completed)
"""

import json
import os
import random
import statistics
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import httpx  # noqa: E402
from sqlalchemy import create_engine, insert, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.models.task import Task, TaskPriority, TaskStatus  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402
from app.services.forecast_service import compute_utc_window_bounds  # noqa: E402

RANDOM_SEED = 42
TOTAL_TASKS = 50_000
TARGET_USER_TASKS = 30_000
OTHER_USERS_COUNT = 4
WARMUP_REQUESTS = 15
MEASURED_REQUESTS = 120
BENCHMARK_PORT = 8011
BASE_URL = f"http://127.0.0.1:{BENCHMARK_PORT}"

CREATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_tasks_user_completed
ON tasks (user_id, completed_at)
WHERE status = 'done';
"""
DROP_INDEX_SQL = "DROP INDEX IF EXISTS idx_tasks_user_completed;"


def percentile(sorted_values: list[float], pct: float) -> float:
    idx = (len(sorted_values) - 1) * (pct / 100.0)
    low = int(idx)
    high = min(low + 1, len(sorted_values) - 1)
    weight = idx - low
    return sorted_values[low] * (1.0 - weight) + sorted_values[high] * weight


def seed_benchmark_dataset(engine) -> tuple[uuid.UUID, str, str]:
    rng = random.Random(RANDOM_SEED)
    now_utc = datetime.now(UTC)
    today_midnight = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=UTC)

    session_factory = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    target_user_id = uuid.uuid4()
    target_email = "benchmark_target@example.com"
    target_password = "BenchPassword123!"

    with session_factory() as db:
        db.execute(text("TRUNCATE TABLE tasks, users RESTART IDENTITY CASCADE"))
        db.commit()

        hashed_pw = AuthService.hash_password(target_password)

        target_user = User(id=target_user_id, email=target_email, hashed_password=hashed_pw)
        other_user_ids = [uuid.uuid4() for _ in range(OTHER_USERS_COUNT)]
        other_users = [
            User(
                id=uid,
                email=f"benchmark_other_{i}@example.com",
                hashed_password=hashed_pw,
            )
            for i, uid in enumerate(other_user_ids)
        ]
        db.add_all([target_user, *other_users])
        db.commit()

        other_tasks_per_user = (TOTAL_TASKS - TARGET_USER_TASKS) // OTHER_USERS_COUNT
        user_allocations = [(target_user_id, TARGET_USER_TASKS)] + [
            (uid, other_tasks_per_user) for uid in other_user_ids
        ]

        batch: list[dict] = []
        priorities = [TaskPriority.LOW, TaskPriority.MEDIUM, TaskPriority.HIGH]
        statuses = [TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE]
        status_weights = [0.15, 0.15, 0.70]

        for user_id, count in user_allocations:
            for i in range(count):
                status = rng.choices(statuses, weights=status_weights)[0]
                priority = rng.choice(priorities)

                if status == TaskStatus.DONE:
                    # Distribute across 180 historical days so 28-day window is ~15% of completions
                    days_ago = rng.randint(1, 180)
                    completed_at = today_midnight - timedelta(
                        days=days_ago,
                        seconds=-rng.randint(0, 86_399),
                    )
                    created_at = completed_at - timedelta(hours=rng.uniform(1.0, 72.0))
                else:
                    days_ago = rng.randint(0, 180)
                    created_at = today_midnight - timedelta(
                        days=days_ago,
                        seconds=-rng.randint(0, 86_399),
                    )
                    completed_at = None

                batch.append(
                    {
                        "id": uuid.uuid4(),
                        "user_id": user_id,
                        "title": f"Synthetic benchmark task {i}",
                        "description": None,
                        "status": status,
                        "priority": priority,
                        "created_at": created_at,
                        "completed_at": completed_at,
                    }
                )

                if len(batch) >= 5_000:
                    db.execute(insert(Task), batch)
                    db.commit()
                    batch.clear()

        if batch:
            db.execute(insert(Task), batch)
            db.commit()

    return target_user_id, target_email, target_password


def run_vacuum_analyze(engine) -> None:
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("VACUUM ANALYZE tasks;"))


def explain_query(engine, user_id: uuid.UUID, mode: str) -> str:
    start_utc, end_utc, _ = compute_utc_window_bounds(datetime.now(UTC))
    if mode == "python":
        sql = """
        EXPLAIN (ANALYZE, BUFFERS)
        SELECT completed_at
        FROM tasks
        WHERE user_id = :user_id
          AND status = 'done'
          AND completed_at >= :start_utc
          AND completed_at < :end_utc;
        """
    else:
        sql = """
        EXPLAIN (ANALYZE, BUFFERS)
        SELECT DATE(timezone('UTC', completed_at)) AS utc_day, COUNT(*) AS completed_count
        FROM tasks
        WHERE user_id = :user_id
          AND status = 'done'
          AND completed_at >= :start_utc
          AND completed_at < :end_utc
        GROUP BY utc_day
        ORDER BY utc_day ASC;
        """
    with engine.connect() as conn:
        rows = conn.execute(
            text(sql),
            {"user_id": user_id, "start_utc": start_utc, "end_utc": end_utc},
        ).all()
    return "\n".join(row[0] for row in rows)


def start_uvicorn(test_db: str, mode: str) -> subprocess.Popen:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(BACKEND_DIR)
    env["POSTGRES_DB"] = test_db
    env["FORECAST_AGGREGATION_MODE"] = mode

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(BENCHMARK_PORT),
            "--log-level",
            "warning",
        ],
        cwd=str(BACKEND_DIR),
        env=env,
    )

    deadline = time.perf_counter() + 15.0
    with httpx.Client(timeout=2.0) as client:
        while time.perf_counter() < deadline:
            try:
                resp = client.get(f"{BASE_URL}/api/health")
                if resp.status_code == 200:
                    return proc
            except httpx.HTTPError:
                time.sleep(0.15)

    proc.terminate()
    raise RuntimeError(f"Uvicorn failed to start for mode={mode}")


def measure_http_endpoint(email: str, password: str) -> tuple[dict, dict]:
    with httpx.Client(base_url=BASE_URL, timeout=15.0) as client:
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        login.raise_for_status()
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Warm-up
        for _ in range(WARMUP_REQUESTS):
            r = client.get("/api/forecast", headers=headers)
            r.raise_for_status()

        # Measured requests
        latencies_ms: list[float] = []
        last_payload: dict = {}
        for _ in range(MEASURED_REQUESTS):
            t0 = time.perf_counter()
            r = client.get("/api/forecast", headers=headers)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            r.raise_for_status()
            latencies_ms.append(elapsed_ms)
            last_payload = r.json()

    sorted_lat = sorted(latencies_ms)
    stats = {
        "requests": MEASURED_REQUESTS,
        "mean_ms": round(statistics.fmean(sorted_lat), 2),
        "median_ms": round(statistics.median(sorted_lat), 2),
        "p95_ms": round(percentile(sorted_lat, 95), 2),
        "p99_ms": round(percentile(sorted_lat, 99), 2),
        "min_ms": round(sorted_lat[0], 2),
        "max_ms": round(sorted_lat[-1], 2),
    }
    return stats, last_payload


def main() -> None:
    settings = get_settings()
    engine = create_engine(
        settings.build_database_url(database_name=settings.postgres_test_db),
        pool_pre_ping=True,
    )

    print(
        f"Seeding {TOTAL_TASKS:,} synthetic tasks into '{settings.postgres_test_db}' "
        f"(seed={RANDOM_SEED})..."
    )
    t_seed = time.perf_counter()
    target_user_id, email, password = seed_benchmark_dataset(engine)
    print(f"Seeded in {time.perf_counter() - t_seed:.2f}s (target_user_id={target_user_id})")

    phases = [
        ("1. Python-side aggregation (unindexed)", "python", False),
        ("2. PostgreSQL-side aggregation (unindexed)", "sql", False),
        ("3. PostgreSQL-side aggregation + composite partial index", "sql", True),
    ]

    results: list[tuple[str, dict, str]] = []
    payloads: list[dict] = []

    try:
        for label, mode, with_index in phases:
            with engine.begin() as conn:
                conn.execute(text(CREATE_INDEX_SQL if with_index else DROP_INDEX_SQL))
            run_vacuum_analyze(engine)

            plan = explain_query(engine, target_user_id, mode)
            proc = start_uvicorn(settings.postgres_test_db, mode)
            try:
                stats, payload = measure_http_endpoint(email, password)
            finally:
                proc.terminate()
                proc.wait(timeout=10)

            results.append((label, stats, plan))
            payloads.append(payload)
            print(f"\nCompleted: {label}")
            print(json.dumps(stats, indent=2))

        assert (
            payloads[0] == payloads[1] == payloads[2]
        ), "Forecast outputs diverged across implementations!"
        print("\nEquivalence check PASSED: All 3 implementations returned identical JSON payloads.")
        print(
            f"Verified forecast -> daily_moving_average={payloads[0]['daily_moving_average']}, "
            f"predicted_7_day_total={payloads[0]['predicted_7_day_total']}"
        )

        print("\n" + "=" * 96)
        print("BENCHMARK SUMMARY TABLE")
        print("=" * 96)
        print(f"{'Implementation':<58} | {'Mean':>7} | {'Median':>7} | {'P95':>7} | {'P99':>7}")
        print("-" * 96)
        for label, s, _ in results:
            print(
                f"{label:<58} | {s['mean_ms']:>6.2f}ms | {s['median_ms']:>6.2f}ms | "
                f"{s['p95_ms']:>6.2f}ms | {s['p99_ms']:>6.2f}ms"
            )

        print("\n" + "=" * 96)
        print("POSTGRESQL EXPLAIN (ANALYZE, BUFFERS)")
        print("=" * 96)
        for label, _, plan in results:
            print(f"\n--- {label} ---\n{plan}")

    finally:
        # Always restore the composite partial index to stay aligned with Alembic head
        with engine.begin() as conn:
            conn.execute(text(CREATE_INDEX_SQL))
        engine.dispose()


if __name__ == "__main__":
    main()