"""Health check API endpoints."""

from fastapi import APIRouter, Response, status

from app.schemas.health import ComponentHealth, HealthResponse
from app.services.health_service import HealthService

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
async def api_health() -> HealthResponse:
    """Return full service and dependency health."""
    return await HealthService.get_full_health()


@router.get("/database", response_model=ComponentHealth)
def database_health(response: Response) -> ComponentHealth:
    """Check MySQL database connectivity."""
    result = HealthService.get_database_health()
    if result.status != "healthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result


@router.get("/redis", response_model=ComponentHealth)
async def redis_health(response: Response) -> ComponentHealth:
    """Check Redis connectivity."""
    result = await HealthService.get_redis_health()
    if result.status != "healthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
