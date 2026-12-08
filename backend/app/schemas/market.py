"""Market catalog and asset schemas."""

from datetime import datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.integrations.market_data.base_provider import ProviderStatusSnapshot


class AssetCategoryOut(BaseModel):
    """Asset category representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: str | None = None
    sort_order: int
    status: str


class MarketSessionOut(BaseModel):
    """UTC market session schedule."""

    model_config = ConfigDict(from_attributes=True)

    day_of_week: int
    open_time_utc: time
    close_time_utc: time
    is_24_7: bool
    status: str


class AssetOut(BaseModel):
    """Market instrument summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    symbol: str
    display_name: str
    category_id: int
    category_code: str | None = None
    category_name: str | None = None
    market_type: Literal["LIVE", "OTC"]
    base_currency: str | None = None
    quote_currency: str | None = None
    exchange: str | None = None
    instrument_type: str | None = None
    price_unit: str | None = None
    price_precision: int
    min_price_increment: Decimal
    is_tradable: bool
    is_active: bool
    status: str
    supported_timeframes: list[str]
    supported_expiry_options: list[int]
    min_trade_amount: Decimal
    max_trade_amount: Decimal
    payout_percentage: Decimal | None = None
    last_data_update_at: datetime | None = None
    primary_provider_code: str | None = None
    provider_name: str | None = None
    provider_status: str | None = None
    latest_price: Decimal | None = None
    price_change_pct: Decimal | None = None
    open_price: Decimal | None = None
    high_price: Decimal | None = None
    low_price: Decimal | None = None
    prev_close_price: Decimal | None = None


class AssetDetailOut(AssetOut):
    """Detailed market instrument response including sessions."""

    sessions: list[MarketSessionOut] = []


class AssetListResponse(BaseModel):
    """Filtered asset catalog response."""

    items: list[AssetOut]
    total: int
    page: int = 1
    page_size: int = 100
    total_pages: int = 1


class MarketFeedStatusSummary(BaseModel):
    """Overall market feed connectivity summary with LIVE/OTC isolation."""

    live_available: bool
    otc_available: bool
    live_providers_total: int
    live_providers_connected: int
    otc_providers_total: int
    otc_providers_connected: int
    message: str
    last_updated_at: datetime | None = None
    providers: list[ProviderStatusSnapshot] = []


class FavoriteCreateRequest(BaseModel):
    """Payload to add an instrument to favorites with strict market_type verification."""

    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"] | None = None


class FavoriteReorderRequest(BaseModel):
    """Payload to persist custom favorite display order."""

    asset_ids: list[int] = Field(min_length=1)
    market_type: Literal["LIVE", "OTC"] | None = None


class FavoriteAssetItemOut(BaseModel):
    """Ordered user watchlist entry with embedded asset metadata."""

    asset_id: int
    market_type: Literal["LIVE", "OTC"]
    sort_order: int
    created_at: datetime
    asset: AssetOut
