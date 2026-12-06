"""Authorized OTC market data provider adapter (strictly isolated from LIVE feeds)."""

from datetime import datetime

from app.integrations.market_data.base_provider import (
    BaseMarketDataProvider,
    ProviderAssetSpec,
    QuoteHandler,
    StandardizedCandle,
    StandardizedQuote,
    is_placeholder_secret,
)


class AuthorizedOTCProvider(BaseMarketDataProvider):
    """Independent OTC feed adapter.

    Remains UNAVAILABLE unless an authorized OTC provider and key are configured.
    Never substitutes LIVE market prices and never fabricates simulated quotes.
    """

    def __init__(self, *, api_key: str = "", provider_name: str = "") -> None:
        super().__init__(
            code="otc_authorized_primary",
            name="Authorized OTC Feed",
            category_scope="OTC",
            market_type="OTC",
        )
        self._api_key = api_key
        self._provider_name = provider_name
        self._status = "UNAVAILABLE"
        self._error_message = "No authorized OTC feed configured"

    async def connect(self) -> bool:
        if is_placeholder_secret(self._api_key) or not self._provider_name:
            self._connected = False
            self._status = "UNAVAILABLE"
            return False
        return False

    async def disconnect(self) -> None:
        self._connected = False
        self._status = "UNAVAILABLE"

    async def authenticate(self) -> bool:
        return False

    async def get_supported_assets(self) -> list[ProviderAssetSpec]:
        return []

    async def get_quote(self, provider_symbol: str) -> StandardizedQuote | None:
        return None

    async def subscribe(self, symbols: list[str], handler: QuoteHandler) -> None:
        return None

    async def unsubscribe(self, symbols: list[str]) -> None:
        return None

    async def get_historical_candles(
        self,
        provider_symbol: str,
        timeframe: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[StandardizedCandle]:
        return []
