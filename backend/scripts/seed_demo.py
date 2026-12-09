"""Seed the primary development database with a realistic synthetic research dataset."""

import argparse
import getpass
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, insert, select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.task import Task, TaskPriority, TaskStatus  # noqa: E402
from app.repositories.user_repository import UserRepository  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402



TASK_TEMPLATES = [
    ("Clean longitudinal survey dataset", "Normalize missing responses and validate schemas."),
    ("Review peer-reviewed literature batch", "Extract effect sizes and methodology notes."),
    ("Run regression diagnostics", "Check heteroskedasticity and multicollinearity metrics."),
    ("Draft methods subsection", "Document sampling protocol and exclusion criteria."),
    ("Validate synthetic control cohort", "Verify baseline covariate balance across groups."),
    ("Prepare weekly lab presentation", "Summarize KPI trends and open blockers."),
    ("Audit data pipeline reproducibility", "Confirm deterministic seeds and package pins."),
    ("Annotate qualitative interview transcripts", "Apply coding rubric for thematic analysis."),
    ("Benchmark query aggregation latency", "Compare PostgreSQL execution plans on sample data."),
    ("Update IRB compliance checklist", "Verify synthetic-only data handling documentation."),
]


def seed_demo_data(email: str, password: str, task_count: int) -> None:
    rng = random.Random(2026)
    now_utc = datetime.now(UTC)
    today_midnight = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=UTC)

    with SessionLocal() as db:
        user_repo = UserRepository(db)

        for email, password, task_count in [(email, password, task_count)]:
            user = user_repo.get_by_email(email)
            if user is None:
                user = user_repo.create(
                    email=email,
                    hashed_password=AuthService.hash_password(password),
                )
                print(f"Created synthetic demo user: {email}")
            else:
                print(f"Account already exists: {email}. No records changed. Choose a new demo email.")
                return

            existing_count = db.scalar(
                select(func.count(Task.id)).where(Task.user_id == user.id)
            )
            if existing_count and existing_count > 0:
                print(f"Skipping task seeding for {email} ({existing_count} tasks already exist).")
                continue

            rows: list[dict] = []
            for idx in range(task_count):
                title_base, description = TASK_TEMPLATES[idx % len(TASK_TEMPLATES)]
                title = f"{title_base} #{idx + 1}"
                priority = rng.choices(
                    [TaskPriority.LOW, TaskPriority.MEDIUM, TaskPriority.HIGH],
                    weights=[0.25, 0.50, 0.25],
                )[0]
                status = rng.choices(
                    [TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE],
                    weights=[0.18, 0.14, 0.68],
                )[0]

                if status == TaskStatus.DONE:
                    # Spread completions across the past 45 days (excluding today for clean charts)
                    days_ago = rng.randint(1, 45)
                    completed_at = today_midnight - timedelta(
                        days=days_ago,
                        hours=-rng.randint(1, 22),
                        minutes=-rng.randint(0, 59),
                    )
                    duration_hours = rng.uniform(1.5, 48.0)
                    created_at = completed_at - timedelta(hours=duration_hours)
                else:
                    days_ago = rng.randint(0, 14)
                    created_at = now_utc - timedelta(
                        days=days_ago,
                        hours=rng.randint(0, 23),
                    )
                    completed_at = None

                rows.append(
                    {
                        "id": uuid.uuid4(),
                        "user_id": user.id,
                        "title": title,
                        "description": description,
                        "status": status,
                        "priority": priority,
                        "created_at": created_at,
                        "completed_at": completed_at,
                    }
                )

            db.execute(insert(Task), rows)
            db.commit()
            print(f"Seeded {len(rows)} synthetic tasks for {email}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a new synthetic demo account and tasks.")
    parser.add_argument("--email", default="demo-researcher@example.com")
    parser.add_argument("--tasks", type=int, default=120)
    args = parser.parse_args()
    if not args.email.lower().endswith("@example.com"):
        parser.error("Use a synthetic @example.com email.")
    if not 1 <= args.tasks <= 1000:
        parser.error("Task count must be between 1 and 1000.")
    password = getpass.getpass("New demo account password: ")
    if len(password) < 8:
        parser.error("Password must contain at least 8 characters.")
    if password != getpass.getpass("Confirm password: "):
        parser.error("Passwords do not match.")
    seed_demo_data(args.email.strip().lower(), password, args.tasks)