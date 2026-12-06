"""Redis connection management and health verification."""

from typing import Any, Optional

try:
    import redis.asyncio as aioredis
except ImportError:  # pragma: no cover
    aioredis = None  # type: ignore[assignment]

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: Optional[Any] = None


async def init_redis() -> Optional[Any]:
    """Initialize the async Redis client."""
    global _redis_client
    if _redis_client is None:
        if aioredis is None:
            raise RuntimeError("redis package is not installed")
        settings = get_settings()
        _redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=3,
            socket_timeout=3,
        )
    return _redis_client


async def close_redis() -> None:
    """Close the async Redis client if open."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


def set_redis_client(client: Optional[Any]) -> None:
    """Override the Redis client instance (used in automated tests)."""
    global _redis_client
    _redis_client = client


async def get_redis() -> Any:
    """Return the active Redis client, initializing if needed."""
    client = await init_redis()
    assert client is not None
    return client


async def check_redis_health() -> tuple[bool, str]:
    """Ping Redis to verify connectivity."""
    try:
        client = await get_redis()
        pong = await client.ping()
        return (bool(pong), "connected" if pong else "ping failed")
    except Exception as exc:  # noqa: BLE001
        logger.error("Redis health check failed: %s", exc)
        return False, str(exc)
