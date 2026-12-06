"""Market provider schemas (publicly safe, never exposes credentials)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProviderOut(BaseModel):
    """Configured market data provider summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    category_scope: str
    market_type: str
    status: str
    priority: int
    heartbeat_interval_sec: int
    rate_limit_per_min: int
    timeout_ms: int
    is_enabled: bool
    last_heartbeat_at: datetime | None = None
    last_error: str | None = None


class ProviderStatusOut(BaseModel):
    """Runtime adapter health status."""

    code: str
    name: str
    category_scope: str
    market_type: str
    status: str
    connected: bool
    last_heartbeat_at: datetime | None = None
    last_error: str | None = None
