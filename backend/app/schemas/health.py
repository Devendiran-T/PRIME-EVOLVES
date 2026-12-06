"""Health check response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ComponentHealth(BaseModel):
    """Health status of a single infrastructure dependency."""

    name: str
    status: Literal["healthy", "unhealthy"]
    detail: str


class HealthResponse(BaseModel):
    """Overall service health payload."""

    status: Literal["healthy", "degraded", "unhealthy"]
    service: str
    environment: str
    timestamp: datetime
    real_trading_enabled: bool
    components: list[ComponentHealth] = []
