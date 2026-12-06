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
