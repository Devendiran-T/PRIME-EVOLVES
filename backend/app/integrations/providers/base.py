"""Common market data provider adapter interface and reliability primitives."""

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Literal

from app.core.logging import get_logger

logger = get_logger(__name__)

MarketType = Literal["LIVE", "OTC"]


@dataclass(frozen=True)
class InstrumentInfo:
    """Normalized instrument metadata returned by a provider."""

    provider_symbol: str
    display_name: str
    market_type: MarketType
    base_currency: str | None = None
    quote_currency: str | None = None
    price_precision: int = 5


@dataclass(frozen=True)
class QuoteData:
    """Normalized market quote using Decimal precision."""

    symbol: str
    market_type: MarketType
    bid: Decimal
    ask: Decimal
    timestamp: datetime
    provider_code: str

    @property
    def mid(self) -> Decimal:
        return (self.bid + self.ask) / Decimal("2")


@dataclass(frozen=True)
class CandleData:
    """Normalized OHLCV candle using Decimal precision."""

    symbol: str
    timeframe: str
    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal = Decimal("0")


@dataclass
class ProviderHealth:
    """Runtime health and reliability state for a provider adapter."""

    code: str
    name: str
    category_scope: str
    market_type: str
    status: str = "DISCONNECTED"
    connected: bool = False
    last_heartbeat_at: datetime | None = None
    last_error: str | None = None
    consecutive_errors: int = 0
    subscriptions: set[str] = field(default_factory=set)


QuoteCallback = Callable[[QuoteData], Awaitable[None]]


class BaseMarketProvider(ABC):
    """Abstract interface all market data provider adapters must implement."""

    def __init__(
        self,
        *,
        code: str,
        name: str,
        category_scope: str,
        market_type: str,
        timeout_ms: int = 5000,
        rate_limit_per_min: int = 60,
    ) -> None:
        self.code = code
        self.name = name
        self.category_scope = category_scope
        self.market_type = market_type
        self.timeout_ms = timeout_ms
        self.rate_limit_per_min = rate_limit_per_min
        self._last_quotes: dict[str, QuoteData] = {}
        self._health = ProviderHealth(
            code=code,
            name=name,
            category_scope=category_scope,
            market_type=market_type,
        )

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to the external provider."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Gracefully close provider connections."""

    @abstractmethod
    async def authenticate(self) -> bool:
        """Authenticate using configured provider credentials."""

    @abstractmethod
    async def get_supported_instruments(self) -> list[InstrumentInfo]:
        """Return instruments offered by this provider."""

    @abstractmethod
    async def get_current_quote(self, symbol: str) -> QuoteData | None:
        """Fetch latest quote for a symbol, or None if unavailable."""

    @abstractmethod
    async def subscribe_price_updates(
        self, symbols: list[str], callback: QuoteCallback
    ) -> None:
        """Subscribe to real-time price updates for symbols."""

    @abstractmethod
    async def unsubscribe_price_updates(self, symbols: list[str]) -> None:
        """Unsubscribe from real-time price updates."""

    @abstractmethod
    async def get_historical_candles(
        self, symbol: str, timeframe: str, limit: int = 100
    ) -> list[CandleData]:
        """Fetch historical OHLCV candles."""

    def get_provider_status(self) -> ProviderHealth:
        """Return current provider health snapshot."""
        return self._health

    async def handle_connection_error(self, error: Exception) -> None:
        """Record connection failure and update health status."""
        self._health.connected = False
        self._health.status = "ERROR"
        self._health.consecutive_errors += 1
        self._health.last_error = str(error)
        logger.error(
            "Provider %s connection error (%d): %s",
            self.code,
            self._health.consecutive_errors,
            error,
        )

    def record_heartbeat(self) -> None:
        """Update last heartbeat timestamp."""
        self._health.last_heartbeat_at = datetime.now(timezone.utc)
        if self._health.connected:
            self._health.status = "CONNECTED"
            self._health.consecutive_errors = 0

    def validate_and_deduplicate_quote(self, quote: QuoteData) -> QuoteData | None:
        """Reject invalid/non-positive prices and duplicate updates."""
        try:
            if quote.bid <= Decimal("0") or quote.ask <= Decimal("0"):
                logger.warning("Rejected non-positive quote for %s", quote.symbol)
                return None
            if quote.ask < quote.bid:
                logger.warning("Rejected inverted spread quote for %s", quote.symbol)
                return None
            if not quote.bid.is_finite() or not quote.ask.is_finite():
                logger.warning("Rejected non-finite quote for %s", quote.symbol)
                return None
        except (InvalidOperation, TypeError):
            logger.warning("Rejected malformed quote for %s", quote.symbol)
            return None

        previous = self._last_quotes.get(quote.symbol)
        if (
            previous is not None
            and previous.timestamp == quote.timestamp
            and previous.bid == quote.bid
            and previous.ask == quote.ask
        ):
            return None

        self._last_quotes[quote.symbol] = quote
        return quote
