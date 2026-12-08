import uuid

from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import PriorityBreakdown, StatsResponse, StatusBreakdown


class StatsService:
    def __init__(self, analytics_repo: AnalyticsRepository) -> None:
        self.analytics_repo = analytics_repo

    def get_user_stats(self, user_id: uuid.UUID) -> StatsResponse:
        raw = self.analytics_repo.get_task_stats_for_user(user_id=user_id)
        pending_tasks = raw.todo_tasks + raw.in_progress_tasks
        avg_hours = (
            round(raw.avg_completion_hours, 2)
            if raw.avg_completion_hours is not None
            else None
        )

        return StatsResponse(
            total_tasks=raw.total_tasks,
            completed_tasks=raw.completed_tasks,
            pending_tasks=pending_tasks,
            average_completion_time_hours=avg_hours,
            status_breakdown=StatusBreakdown(
                todo=raw.todo_tasks,
                in_progress=raw.in_progress_tasks,
                done=raw.completed_tasks,
            ),
            priority_breakdown=PriorityBreakdown(
                low=raw.low_priority_tasks,
                medium=raw.medium_priority_tasks,
                high=raw.high_priority_tasks,
            ),
        )