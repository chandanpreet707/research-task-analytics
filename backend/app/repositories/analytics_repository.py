import uuid
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority, TaskStatus


@dataclass(frozen=True)
class RawTaskStats:
    total_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    low_priority_tasks: int
    medium_priority_tasks: int
    high_priority_tasks: int
    avg_completion_hours: float | None


class AnalyticsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_task_stats_for_user(self, user_id: uuid.UUID) -> RawTaskStats:
        duration_hours = func.extract("epoch", Task.completed_at - Task.created_at) / 3600.0

        stmt = select(
            func.count(Task.id).label("total_tasks"),
            func.count(Task.id)
            .filter(Task.status == TaskStatus.TODO)
            .label("todo_tasks"),
            func.count(Task.id)
            .filter(Task.status == TaskStatus.IN_PROGRESS)
            .label("in_progress_tasks"),
            func.count(Task.id)
            .filter(Task.status == TaskStatus.DONE)
            .label("completed_tasks"),
            func.count(Task.id)
            .filter(Task.priority == TaskPriority.LOW)
            .label("low_priority_tasks"),
            func.count(Task.id)
            .filter(Task.priority == TaskPriority.MEDIUM)
            .label("medium_priority_tasks"),
            func.count(Task.id)
            .filter(Task.priority == TaskPriority.HIGH)
            .label("high_priority_tasks"),
            func.avg(duration_hours)
            .filter(Task.status == TaskStatus.DONE)
            .label("avg_completion_hours"),
        ).where(Task.user_id == user_id)

        row = self.db.execute(stmt).one()

        return RawTaskStats(
            total_tasks=int(row.total_tasks or 0),
            todo_tasks=int(row.todo_tasks or 0),
            in_progress_tasks=int(row.in_progress_tasks or 0),
            completed_tasks=int(row.completed_tasks or 0),
            low_priority_tasks=int(row.low_priority_tasks or 0),
            medium_priority_tasks=int(row.medium_priority_tasks or 0),
            high_priority_tasks=int(row.high_priority_tasks or 0),
            avg_completion_hours=(
                float(row.avg_completion_hours)
                if row.avg_completion_hours is not None
                else None
            ),
        )

    def get_daily_completion_counts_in_window(
        self,
        user_id: uuid.UUID,
        start_utc: datetime,
        end_utc: datetime,
    ) -> dict[date, int]:
        """Aggregate completed tasks per UTC day directly in PostgreSQL."""
        utc_day = func.date(func.timezone("UTC", Task.completed_at)).label("utc_day")

        stmt = (
            select(
                utc_day,
                func.count().label("completed_count"),
            )
            .where(
                Task.user_id == user_id,
                Task.status == TaskStatus.DONE,
                Task.completed_at >= start_utc,
                Task.completed_at < end_utc,
            )
            .group_by(utc_day)
            .order_by(utc_day.asc())
        )

        rows = self.db.execute(stmt).all()
        return {row.utc_day: int(row.completed_count) for row in rows}

    def get_completed_timestamps_in_window(
        self,
        user_id: uuid.UUID,
        start_utc: datetime,
        end_utc: datetime,
    ) -> list[datetime]:
        """Fetch only completed_at timestamps for Python-side baseline benchmarking."""
        stmt = select(Task.completed_at).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.DONE,
            Task.completed_at >= start_utc,
            Task.completed_at < end_utc,
        )
        return [ts for ts in self.db.scalars(stmt).all() if ts is not None]