from pydantic import BaseModel


class StatusBreakdown(BaseModel):
    todo: int
    in_progress: int
    done: int


class PriorityBreakdown(BaseModel):
    low: int
    medium: int
    high: int


class StatsResponse(BaseModel):
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    average_completion_time_hours: float | None
    status_breakdown: StatusBreakdown
    priority_breakdown: PriorityBreakdown