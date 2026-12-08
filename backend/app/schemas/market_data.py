"""Schemas for real-time quotes, historical candles, market status, and asset sync."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.integrations.market_data.base_provider import (
    DataQualityStatus,
    SessionStatus,
)


class QuoteOut(BaseModel):
    """Standardized quote response."""

    asset_id: int
    symbol: str
    category: str
    market_type: Literal["LIVE", "OTC"]
    provider: str | None = None
    price: Decimal | None = None
    bid: Decimal | None = None
    ask: Decimal | None = None
    timestamp: datetime | None = None
    status: DataQualityStatus
    is_stale: bool = False
    message: str | None = None


class CandleOut(BaseModel):
    """Standardized OHLCV candle response."""

    asset_id: int
    market_type: Literal["LIVE", "OTC"]
    timeframe: str
    time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = None
    provider: str


class CandleListResponse(BaseModel):
    asset_id: int
    symbol: str
    market_type: Literal["LIVE", "OTC"]
    timeframe: str
    provider: str | None = None
    status: DataQualityStatus
    candles: list[CandleOut]


class AssetMarketStatusOut(BaseModel):
    asset_id: int
    symbol: str
    market_type: Literal["LIVE", "OTC"]
    session_status: SessionStatus
    data_status: DataQualityStatus
    is_tradable: bool
    last_update_at: datetime | None = None


class AssetSyncResultOut(BaseModel):
    provider_code: str
    added: int
    updated: int
    marked_unavailable: int


class TimeframeOptionOut(BaseModel):
    """Timeframe descriptor with per-asset availability flag."""

    id: str
    label: str
    seconds: int
    requires_subminute_feed: bool
    available: bool


class ChartPreferenceOut(BaseModel):
    """Persisted user chart appearance, timezone, and workspace settings."""

    selected_asset_id: int | None = None
    selected_market_type: Literal["LIVE", "OTC"] | None = None
    chart_type: Literal["candlestick", "line", "area", "bar", "heikin_ashi"] = "candlestick"
    timeframe: str = "1m"
    display_timezone: str = "UTC"
    show_grid: bool = True
    show_crosshair: bool = True
    show_price_scale: bool = True
    show_time_scale: bool = True
    show_last_price_line: bool = True
    up_color: str = "#20C997"
    down_color: str = "#F05D5E"
    background_color: str = "#050505"


class ChartPreferenceUpdateRequest(BaseModel):
    """Partial or full update payload for persisted chart preferences."""

    selected_asset_id: int | None = None
    selected_market_type: Literal["LIVE", "OTC"] | None = None
    chart_type: Literal["candlestick", "line", "area", "bar", "heikin_ashi"] | None = None
    timeframe: str | None = None
    display_timezone: str | None = None
    show_grid: bool | None = None
    show_crosshair: bool | None = None
    show_price_scale: bool | None = None
    show_time_scale: bool | None = None
    show_last_price_line: bool | None = None
    up_color: str | None = None
    down_color: str | None = None
    background_color: str | None = None
