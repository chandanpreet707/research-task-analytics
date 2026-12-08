from datetime import date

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


class DailyCompletionCount(BaseModel):
    date: date
    completed_count: int


class DailyForecastPrediction(BaseModel):
    date: date
    predicted_completions: float


class ForecastResponse(BaseModel):
    window_days: int
    horizon_days: int
    window_start_utc: date
    window_end_utc: date
    daily_moving_average: float
    predicted_7_day_total: float
    methodology: str
    historical_daily: list[DailyCompletionCount]
    daily_predictions: list[DailyForecastPrediction]