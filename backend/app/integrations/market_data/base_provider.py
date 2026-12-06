"""Standardized market data schemas and abstract provider adapter interface."""

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

MarketType = Literal["LIVE", "OTC"]
DataQualityStatus = Literal[
    "CONNECTED",
    "CONNECTING",
    "DISCONNECTED",
    "STALE",
    "DELAYED",
    "UNAVAILABLE",
    "MARKET_CLOSED",
]
SessionStatus = Literal[
    "OPEN",
    "CLOSED",
    "PRE_MARKET",
    "AFTER_HOURS",
    "HALTED",
    "UNKNOWN",
]


class StandardizedQuote(BaseModel):
    """Standardized market quote using Decimal precision and UTC timestamps."""

    asset_id: int | None = None
    symbol: str
    category: str
    market_type: MarketType
    provider: str
    price: Decimal
    bid: Decimal | None = None
    ask: Decimal | None = None
    timestamp: datetime
    status: DataQualityStatus = "CONNECTED"
    is_stale: bool = False


class StandardizedCandle(BaseModel):
    """Standardized OHLCV candle using Decimal precision and UTC timestamps."""

    asset_id: int | None = None
    market_type: MarketType
    timeframe: str
    time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = None
    provider: str


class ProviderAssetSpec(BaseModel):
    """Normalized instrument descriptor returned by a provider adapter."""

    provider_symbol: str
    symbol: str
    display_name: str
    category_code: str
    market_type: MarketType
    base_currency: str | None = None
    quote_currency: str | None = None
    price_precision: int = 5
    supported_timeframes: list[str] = Field(default_factory=lambda: ["1m", "2m", "5m"])


class ProviderStatusSnapshot(BaseModel):
    """Runtime health snapshot for a market data provider."""

    code: str
    name: str
    category_scope: str
    market_type: str
    status: DataQualityStatus
    connected: bool
    last_connected_at: datetime | None = None
    last_update_at: datetime | None = None
    error_message: str | None = None
    reconnect_count: int = 0
    rate_limit_errors: int = 0


QuoteHandler = Callable[[StandardizedQuote], Awaitable[None]]


def ensure_utc(dt: datetime) -> datetime:
    """Normalize a datetime to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_placeholder_secret(value: str | None) -> bool:
    """Return True if an API key is missing or still a placeholder."""
    if not value:
        return True
    lowered = value.strip().lower()
    return lowered == "" or lowered.startswith("your_") or "change_me" in lowered


class BaseMarketDataProvider(ABC):
    """Contract for all LIVE and OTC market data provider adapters."""

    def __init__(
        self,
        *,
        code: str,
        name: str,
        category_scope: str,
        market_type: MarketType,
        timeout_ms: int = 5000,
    ) -> None:
        self.code = code
        self.name = name
        self.category_scope = category_scope
        self.market_type = market_type
        self.timeout_ms = timeout_ms
        self._connected = False
        self._status: DataQualityStatus = "DISCONNECTED"
        self._last_connected_at: datetime | None = None
        self._last_update_at: datetime | None = None
        self._error_message: str | None = None
        self._reconnect_count = 0
        self._rate_limit_errors = 0

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to provider."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect cleanly from provider."""

    @abstractmethod
    async def authenticate(self) -> bool:
        """Validate credentials/authorization with provider."""

    @abstractmethod
    async def get_supported_assets(self) -> list[ProviderAssetSpec]:
        """Return instruments supported by this provider."""

    @abstractmethod
    async def get_quote(self, provider_symbol: str) -> StandardizedQuote | None:
        """Fetch latest quote for provider_symbol, or None if unavailable."""

    @abstractmethod
    async def subscribe(self, symbols: list[str], handler: QuoteHandler) -> None:
        """Subscribe to real-time quote updates."""

    @abstractmethod
    async def unsubscribe(self, symbols: list[str]) -> None:
        """Unsubscribe from real-time quote updates."""

    @abstractmethod
    async def get_historical_candles(
        self,
        provider_symbol: str,
        timeframe: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[StandardizedCandle]:
        """Fetch historical OHLCV candles in chronological order."""

    def get_market_status(self, _provider_symbol: str) -> SessionStatus:
        """Return market session status where supported by provider."""
        return "UNKNOWN"

    def get_provider_status(self) -> ProviderStatusSnapshot:
        """Return current provider health snapshot."""
        return ProviderStatusSnapshot(
            code=self.code,
            name=self.name,
            category_scope=self.category_scope,
            market_type=self.market_type,
            status=self._status,
            connected=self._connected,
            last_connected_at=self._last_connected_at,
            last_update_at=self._last_update_at,
            error_message=self._error_message,
            reconnect_count=self._reconnect_count,
            rate_limit_errors=self._rate_limit_errors,
        )
