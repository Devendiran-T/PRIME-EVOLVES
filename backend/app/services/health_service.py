"""Service health aggregation."""

from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.database import check_database_health
from app.core.redis import check_redis_health
from app.schemas.health import ComponentHealth, HealthResponse


class HealthService:
    """Aggregates application, database, and Redis health."""

    @staticmethod
    def get_basic_health() -> HealthResponse:
        settings = get_settings()
        return HealthResponse(
            status="healthy",
            service=settings.app_name,
            environment=settings.app_env,
            timestamp=datetime.now(timezone.utc),
            real_trading_enabled=settings.real_trading_enabled,
            components=[],
        )

    @staticmethod
    async def get_full_health() -> HealthResponse:
        settings = get_settings()
        db_ok, db_detail = check_database_health()
        redis_ok, redis_detail = await check_redis_health()

        components = [
            ComponentHealth(
                name="mysql",
                status="healthy" if db_ok else "unhealthy",
                detail=db_detail,
            ),
            ComponentHealth(
                name="redis",
                status="healthy" if redis_ok else "unhealthy",
                detail=redis_detail,
            ),
        ]

        if db_ok and redis_ok:
            overall = "healthy"
        elif db_ok or redis_ok:
            overall = "degraded"
        else:
            overall = "unhealthy"

        return HealthResponse(
            status=overall,
            service=settings.app_name,
            environment=settings.app_env,
            timestamp=datetime.now(timezone.utc),
            real_trading_enabled=settings.real_trading_enabled,
            components=components,
        )

    @staticmethod
    def get_database_health() -> ComponentHealth:
        ok, detail = check_database_health()
        return ComponentHealth(
            name="mysql",
            status="healthy" if ok else "unhealthy",
            detail=detail,
        )

    @staticmethod
    async def get_redis_health() -> ComponentHealth:
        ok, detail = await check_redis_health()
        return ComponentHealth(
            name="redis",
            status="healthy" if ok else "unhealthy",
            detail=detail,
        )
