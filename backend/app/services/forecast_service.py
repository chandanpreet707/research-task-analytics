import uuid
from collections import Counter
from datetime import UTC, date, datetime, timedelta

from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    DailyCompletionCount,
    DailyForecastPrediction,
    ForecastResponse,
)

DEFAULT_WINDOW_DAYS = 28
DEFAULT_HORIZON_DAYS = 7

METHODOLOGY_DESCRIPTION = (
    "28-day simple moving average over completed tasks grouped by UTC calendar day. "
    "Includes zero-completion days and excludes the current incomplete UTC day. "
    "The daily mean is projected uniformly over the next 7 UTC days."
)


def compute_utc_window_bounds(
    reference_utc: datetime,
    window_days: int = DEFAULT_WINDOW_DAYS,
) -> tuple[datetime, datetime, date]:
    """Return [start_utc, end_utc) covering `window_days` full UTC days before today."""
    utc_now = reference_utc.astimezone(UTC)
    today_utc = utc_now.date()
    end_utc = datetime(today_utc.year, today_utc.month, today_utc.day, tzinfo=UTC)
    start_utc = end_utc - timedelta(days=window_days)
    return start_utc, end_utc, today_utc


def build_moving_average_forecast(
    counts_by_date: dict[date, int],
    today_utc: date,
    window_days: int = DEFAULT_WINDOW_DAYS,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
) -> ForecastResponse:
    """Pure, database-free 28-day moving average forecast calculation."""
    window_start = today_utc - timedelta(days=window_days)
    window_end = today_utc - timedelta(days=1)

    historical_daily: list[DailyCompletionCount] = []
    total_completed_in_window = 0

    for offset in range(window_days):
        day = window_start + timedelta(days=offset)
        count = int(counts_by_date.get(day, 0))
        total_completed_in_window += count
        historical_daily.append(DailyCompletionCount(date=day, completed_count=count))

    daily_avg_raw = total_completed_in_window / window_days if window_days > 0 else 0.0
    daily_avg_rounded = round(daily_avg_raw, 2)
    predicted_total = round(daily_avg_raw * horizon_days, 2)

    daily_predictions = [
        DailyForecastPrediction(
            date=today_utc + timedelta(days=offset),
            predicted_completions=daily_avg_rounded,
        )
        for offset in range(horizon_days)
    ]

    return ForecastResponse(
        window_days=window_days,
        horizon_days=horizon_days,
        window_start_utc=window_start,
        window_end_utc=window_end,
        daily_moving_average=daily_avg_rounded,
        predicted_7_day_total=predicted_total,
        methodology=METHODOLOGY_DESCRIPTION,
        historical_daily=historical_daily,
        daily_predictions=daily_predictions,
    )


class ForecastService:
    def __init__(self, analytics_repo: AnalyticsRepository) -> None:
        self.analytics_repo = analytics_repo

    def get_user_forecast(
        self,
        user_id: uuid.UUID,
        *,
        window_days: int = DEFAULT_WINDOW_DAYS,
        horizon_days: int = DEFAULT_HORIZON_DAYS,
        reference_utc: datetime | None = None,
        use_python_aggregation: bool = False,
    ) -> ForecastResponse:
        now_utc = reference_utc if reference_utc is not None else datetime.now(UTC)
        start_utc, end_utc, today_utc = compute_utc_window_bounds(now_utc, window_days)

        if use_python_aggregation:
            timestamps = self.analytics_repo.get_completed_timestamps_in_window(
                user_id=user_id,
                start_utc=start_utc,
                end_utc=end_utc,
            )
            counts_by_date = dict(Counter(ts.astimezone(UTC).date() for ts in timestamps))
        else:
            counts_by_date = self.analytics_repo.get_daily_completion_counts_in_window(
                user_id=user_id,
                start_utc=start_utc,
                end_utc=end_utc,
            )

        return build_moving_average_forecast(
            counts_by_date=counts_by_date,
            today_utc=today_utc,
            window_days=window_days,
            horizon_days=horizon_days,
        )