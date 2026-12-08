"""PRD 10 schemas for provider registry, health monitoring, mappings, and paper routing."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AuthorizationSafeguardsOut(BaseModel):
    live_market_data_enabled: bool
    live_account_enabled: bool
    live_execution_enabled: bool
    production_provider_approved: bool
    jurisdiction_approved: bool
    real_trading_enabled: bool
    paper_routing_enabled: bool = True
    production_blocked_reason: str


class ProviderRegistryDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    category_scope: str
    market_type: str
    provider_type: str
    environment: str
    api_base_url: str | None = None
    ws_endpoint: str | None = None
    auth_type: str
    status: str
    is_enabled: bool
    execution_enabled: bool
    last_heartbeat_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime


class ProviderCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9_]+$")
    name: str = Field(min_length=2, max_length=120)
    category_scope: str = Field(min_length=2, max_length=64)
    market_type: Literal["LIVE", "OTC"]
    provider_type: str = Field(default="API", max_length=32)
    environment: Literal["SANDBOX", "PRODUCTION"] = "SANDBOX"
    api_base_url: str | None = Field(default=None, max_length=255)
    ws_endpoint: str | None = Field(default=None, max_length=255)
    auth_type: Literal["API_KEY", "OAUTH2", "HMAC", "PUBLIC"] = "API_KEY"
    is_enabled: bool = True


class ProviderUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    is_enabled: bool | None = None
    environment: Literal["SANDBOX", "PRODUCTION"] | None = None
    api_base_url: str | None = Field(default=None, max_length=255)
    ws_endpoint: str | None = Field(default=None, max_length=255)


class ProviderHealthLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider_id: int
    service_type: str
    status: str
    latency_ms: int | None = None
    error_code: str | None = None
    message: str | None = None
    checked_at: datetime


class ProviderHealthSummaryOut(BaseModel):
    provider_id: int
    code: str
    name: str
    environment: str
    market_type: str
    is_enabled: bool
    market_data_status: str
    execution_status: str
    supports_execution: bool
    supports_paper_orders: bool
    latency_ms: int | None = None
    error_count: int
    last_successful_at: datetime | None = None
    last_checked_at: datetime
    message: str | None = None
    recent_logs: list[ProviderHealthLogOut] = []


class InstrumentMappingOut(BaseModel):
    id: int
    provider_id: int
    provider_code: str
    provider_name: str
    provider_market_type: str
    asset_id: int
    asset_symbol: str
    provider_symbol: str
    exchange: str | None = None
    price_precision: int
    is_primary: bool
    status: str


class InstrumentSummaryOut(BaseModel):
    asset_id: int
    symbol: str
    display_name: str
    category_code: str | None = None
    market_mode: Literal["LIVE", "OTC"]
    is_tradable: bool
    status: str
    price_precision: int
    mappings: list[InstrumentMappingOut] = []


class CreateInstrumentMappingRequest(BaseModel):
    provider_id: int = Field(gt=0)
    provider_symbol: str = Field(min_length=1, max_length=120)
    exchange: str | None = Field(default=None, max_length=64)
    price_precision: int = Field(default=5, ge=0, le=10)
    is_primary: bool = False
    status: Literal["ACTIVE", "DISABLED"] = "ACTIVE"


class PaperOrderCreateRequest(BaseModel):
    provider_id: int | None = Field(default=None, gt=0)
    asset_id: int = Field(gt=0)
    market_mode: Literal["LIVE", "OTC"] = "LIVE"
    environment: Literal["PAPER", "SANDBOX", "PRODUCTION"] = "PAPER"
    order_type: Literal["MARKET", "LIMIT", "FIXED_EXPIRY"] = "MARKET"
    direction: Literal["CALL", "PUT"]
    amount: Decimal = Field(gt=Decimal("0"))
    expiry_seconds: int | None = Field(default=60, gt=0)
    idempotency_key: str = Field(min_length=8, max_length=128)


class ProviderExecutionEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_request_id: int
    provider_event_id: str | None = None
    event_type: str
    previous_status: str | None = None
    new_status: str
    event_payload: dict[str, Any] | None = None
    event_timestamp: datetime
    created_at: datetime


class PaperOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    provider_id: int
    asset_id: int
    environment: str
    market_mode: str
    order_type: str
    direction: str
    amount: Decimal
    expiry_seconds: int | None = None
    idempotency_key: str
    provider_order_id: str | None = None
    status: str
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    events: list[ProviderExecutionEventOut] = []


class PaperOrderListOut(BaseModel):
    items: list[PaperOrderOut]
    total: int
