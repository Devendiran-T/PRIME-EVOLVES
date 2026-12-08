"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import check_database_health
from app.core.logging import configure_logging, get_logger
from app.core.redis import check_redis_health, close_redis, init_redis
from app.middleware.error_handler import register_exception_handlers
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.schemas.health import HealthResponse
from app.services.health_service import HealthService
from app.services.market_data.stream_coordinator import market_stream_coordinator
from app.websockets.routes import ws_router
from app.workers.settlement_worker import settlement_worker

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown lifecycle."""
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info(
        "Starting %s (env=%s, real_trading_enabled=%s)",
        settings.app_name,
        settings.app_env,
        settings.real_trading_enabled,
    )

    db_ok, db_detail = check_database_health()
    logger.info("Database startup check: ok=%s (%s)", db_ok, db_detail)

    try:
        await init_redis()
        redis_ok, redis_detail = await check_redis_health()
        logger.info("Redis startup check: ok=%s (%s)", redis_ok, redis_detail)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis unavailable at startup: %s", exc)

    if settings.app_env != "test":
        settlement_worker.start()
        market_stream_coordinator.start()

    yield

    await market_stream_coordinator.stop()
    await settlement_worker.stop()
    await close_redis()
    logger.info("Shutdown complete for %s", settings.app_name)


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    register_exception_handlers(app)

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    def root_health() -> HealthResponse:
        """Lightweight liveness endpoint."""
        return HealthService.get_basic_health()

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    app.include_router(ws_router)

    return app


app = create_app()
