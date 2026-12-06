"""Market catalog and asset schemas."""

from datetime import datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict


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


class AssetDetailOut(AssetOut):
    """Detailed market instrument response including sessions."""

    sessions: list[MarketSessionOut] = []


class AssetListResponse(BaseModel):
    """Filtered asset catalog response."""

    items: list[AssetOut]
    total: int
