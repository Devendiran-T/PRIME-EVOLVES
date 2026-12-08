"""API-key-gated LIVE market data adapter for Forex, Commodities, Stocks, and Indices."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import httpx

from app.integrations.market_data.base_provider import (
    BaseMarketDataProvider,
    ProviderAssetSpec,
    QuoteHandler,
    StandardizedCandle,
    StandardizedQuote,
    is_placeholder_secret,
)
from app.integrations.market_data.candle_aggregator import (
    aggregate_candles,
    filter_and_sort_candles,
)

TWELVEDATA_INTERVALS: dict[str, str] = {
    "1m": "1min",
    "5m": "5min",
    "15m": "15min",
    "30m": "30min",
    "1h": "1h",
    "4h": "4h",
    "1d": "1day",
    "1w": "1week",
}


class ApiKeyGatedLiveProvider(BaseMarketDataProvider):
    """LIVE adapter that stays UNAVAILABLE until a real API key is configured."""

    BASE_URL = "https://api.twelvedata.com"

    def __init__(
        self,
        *,
        code: str,
        name: str,
        category_scope: str,
        api_key: str,
        provider_name: str,
        default_specs: list[ProviderAssetSpec],
        timeout_ms: int = 5000,
    ) -> None:
        super().__init__(
            code=code,
            name=name,
            category_scope=category_scope,
            market_type="LIVE",
            timeout_ms=timeout_ms,
        )
        self._api_key = api_key
        self._provider_name = provider_name
        self._default_specs = default_specs
        if is_placeholder_secret(api_key):
            self._status = "UNAVAILABLE"
            self._error_message = "API key not configured"

    async def connect(self) -> bool:
        if not await self.authenticate():
            self._connected = False
            self._status = "UNAVAILABLE"
            self._error_message = "Valid API key required"
            return False
        self._connected = True
        self._status = "CONNECTED"
        self._last_connected_at = datetime.now(timezone.utc)
        self._error_message = None
        return True

    async def disconnect(self) -> None:
        self._connected = False
        self._status = "DISCONNECTED"

    async def authenticate(self) -> bool:
        return not is_placeholder_secret(self._api_key)

    async def get_supported_assets(self) -> list[ProviderAssetSpec]:
        if not await self.authenticate():
            return []
        return self._default_specs

    async def get_quote(self, provider_symbol: str) -> StandardizedQuote | None:
        if not await self.authenticate():
            self._status = "UNAVAILABLE"
            return None
        try:
            async with httpx.AsyncClient(timeout=self.timeout_ms / 1000) as client:
                resp = await client.get(
                    f"{self.BASE_URL}/price",
                    params={"symbol": provider_symbol, "apikey": self._api_key},
                )
                if resp.status_code == 429:
                    self._rate_limit_errors += 1
                    self._status = "DELAYED"
                    return None
                if resp.status_code != 200:
                    return None
                data = resp.json()
                if "price" not in data:
                    self._error_message = data.get("message", "Invalid quote response")
                    return None
                self._connected = True
                self._status = "CONNECTED"
                self._last_update_at = datetime.now(timezone.utc)
                return StandardizedQuote(
                    symbol=provider_symbol,
                    category=self.category_scope,
                    market_type="LIVE",
                    provider=self.code,
                    price=Decimal(str(data["price"])),
                    timestamp=datetime.now(timezone.utc),
                    status="CONNECTED",
                )
        except (httpx.HTTPError, ValueError, InvalidOperation) as exc:
            self._connected = False
            self._status = "DISCONNECTED"
            self._error_message = str(exc)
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
        if not await self.authenticate():
            self._status = "UNAVAILABLE"
            return []

        needs_2m = timeframe == "2m"
        interval = "1min" if needs_2m else TWELVEDATA_INTERVALS.get(timeframe)
        if interval is None:
            return []

        try:
            async with httpx.AsyncClient(timeout=self.timeout_ms / 1000) as client:
                resp = await client.get(
                    f"{self.BASE_URL}/time_series",
                    params={
                        "symbol": provider_symbol,
                        "interval": interval,
                        "outputsize": min(max(limit, 1), 500),
                        "apikey": self._api_key,
                    },
                )
                if resp.status_code != 200:
                    return []
                data = resp.json()
                values = data.get("values", [])
        except (httpx.HTTPError, ValueError):
            return []

        candles: list[StandardizedCandle] = []
        base_tf = "1m" if needs_2m else timeframe
        for row in values:
            try:
                ts = datetime.fromisoformat(str(row["datetime"]).replace(" ", "T")).replace(
                    tzinfo=timezone.utc
                )
                candles.append(
                    StandardizedCandle(
                        market_type="LIVE",
                        timeframe=base_tf,
                        time=ts,
                        open=Decimal(str(row["open"])),
                        high=Decimal(str(row["high"])),
                        low=Decimal(str(row["low"])),
                        close=Decimal(str(row["close"])),
                        volume=Decimal(str(row["volume"])) if row.get("volume") else None,
                        provider=self.code,
                    )
                )
            except (KeyError, ValueError, InvalidOperation):
                continue

        ordered = filter_and_sort_candles(candles)
        if needs_2m:
            ordered = aggregate_candles(ordered, "2m")
        return ordered
