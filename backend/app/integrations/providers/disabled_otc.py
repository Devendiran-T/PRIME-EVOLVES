"""Placeholder adapter for unconfigured or unavailable market feeds.

Never fabricates prices, never uses random number generators, and never
substitutes live market feeds for OTC instruments.
"""

from app.core.exceptions import ProviderUnavailableException
from app.integrations.providers.base import (
    BaseMarketProvider,
    CandleData,
    InstrumentInfo,
    QuoteCallback,
    QuoteData,
)


class UnconfiguredMarketProvider(BaseMarketProvider):
    """Adapter representing a provider slot without an active authorized feed."""

    async def connect(self) -> bool:
        self._health.connected = False
        self._health.status = "UNAVAILABLE"
        self._health.last_error = "No authorized feed configured"
        return False

    async def disconnect(self) -> None:
        self._health.connected = False
        self._health.status = "DISCONNECTED"
        self._health.subscriptions.clear()

    async def authenticate(self) -> bool:
        return False

    async def get_supported_instruments(self) -> list[InstrumentInfo]:
        return []

    async def get_current_quote(self, symbol: str) -> QuoteData | None:
        return None

    async def subscribe_price_updates(
        self, symbols: list[str], callback: QuoteCallback
    ) -> None:
        raise ProviderUnavailableException(
            f"Provider '{self.code}' has no authorized feed configured."
        )

    async def unsubscribe_price_updates(self, symbols: list[str]) -> None:
        for sym in symbols:
            self._health.subscriptions.discard(sym)

    async def get_historical_candles(
        self, symbol: str, timeframe: str, limit: int = 100
    ) -> list[CandleData]:
        return []
