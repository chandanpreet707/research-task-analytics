from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_forecast_service, get_stats_service
from app.core.config import Settings, get_settings
from app.models.user import User
from app.schemas.analytics import ForecastResponse, StatsResponse
from app.services.forecast_service import ForecastService
from app.services.stats_service import StatsService

router = APIRouter(tags=["analytics"])


@router.get("/stats", response_model=StatsResponse)
def get_stats(
    current_user: User = Depends(get_current_user),
    stats_service: StatsService = Depends(get_stats_service),
) -> StatsResponse:
    return stats_service.get_user_stats(user_id=current_user.id)


@router.get("/forecast", response_model=ForecastResponse)
def get_forecast(
    current_user: User = Depends(get_current_user),
    forecast_service: ForecastService = Depends(get_forecast_service),
    settings: Settings = Depends(get_settings),
) -> ForecastResponse:
    return forecast_service.get_user_forecast(
        user_id=current_user.id,
        use_python_aggregation=(settings.forecast_aggregation_mode == "python"),
    )