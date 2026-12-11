"""Cryptocurrency LIVE market data provider adapter (Coinbase Exchange public spot API)."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import httpx

from app.integrations.market_data.base_provider import (
    BaseMarketDataProvider,
    ProviderAssetSpec,
    QuoteHandler,
    SessionStatus,
    StandardizedCandle,
    StandardizedQuote,
)
from app.integrations.market_data.candle_aggregator import (
    aggregate_candles,
    filter_and_sort_candles,
)

COINBASE_GRANULARITY: dict[str, int] = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "1h": 3600,
    "1d": 86400,
}

COINBASE_AGGREGATION_SOURCE: dict[str, tuple[str, int]] = {
    "2m": ("1m", 60),
    "3m": ("1m", 60),
    "10m": ("5m", 300),
    "30m": ("15m", 900),
    "4h": ("1h", 3600),
    "1w": ("1d", 86400),
}

SUPPORTED_CRYPTO_PAIRS: list[tuple[str, str, str, str]] = [
    ("BTC-USD", "BTC/USD", "Bitcoin / USD", "BTC"),
    ("ETH-USD", "ETH/USD", "Ethereum / USD", "ETH"),
    ("LTC-USD", "LTC/USD", "Litecoin / USD", "LTC"),
    ("XRP-USD", "XRP/USD", "Ripple / USD", "XRP"),
    ("SOL-USD", "SOL/USD", "Solana / USD", "SOL"),
    ("ADA-USD", "ADA/USD", "Cardano / USD", "ADA"),
    ("DOGE-USD", "DOGE/USD", "Dogecoin / USD", "DOGE"),
]


def _normalize_coinbase_symbol(symbol: str) -> str:
    """Normalize symbols like 'BTC/USD' or 'BTCUSD' to Coinbase product ID 'BTC-USD'."""
    cleaned = symbol.strip().upper().replace("/", "-")
    if "-" in cleaned:
        return cleaned
    for quote in ("USDT", "USDC", "USD", "EUR", "GBP"):
        if cleaned.endswith(quote) and len(cleaned) > len(quote):
            base = cleaned[: -len(quote)]
            return f"{base}-{quote}"
    return cleaned


class CoinbasePublicCryptoProvider(BaseMarketDataProvider):
    """LIVE cryptocurrency market data adapter using Coinbase Exchange public REST endpoints."""

    BASE_URL = "https://api.exchange.coinbase.com"

    def __init__(self, timeout_ms: int = 5000) -> None:
        super().__init__(
            code="crypto_primary",
            name="Cryptocurrency Primary Feed",
            category_scope="CRYPTO",
            market_type="LIVE",
            timeout_ms=timeout_ms,
        )
        self._subscriptions: set[str] = set()

    async def connect(self) -> bool:
        self._status = "CONNECTING"
        try:
            async with httpx.AsyncClient(timeout=self.timeout_ms / 1000) as client:
                resp = await client.get(f"{self.BASE_URL}/time")
                if resp.status_code == 200:
                    self._connected = True
                    self._status = "CONNECTED"
                    self._last_connected_at = datetime.now(timezone.utc)
                    self._error_message = None
                    return True
                self._status = "DISCONNECTED"
                self._error_message = f"HTTP {resp.status_code}"
                return False
        except Exception as exc:  # noqa: BLE001
            self._connected = False
            self._status = "DISCONNECTED"
            self._error_message = str(exc)
            return False

    async def disconnect(self) -> None:
        self._connected = False
        self._status = "DISCONNECTED"
        self._subscriptions.clear()

    async def authenticate(self) -> bool:
        # Public market data endpoints do not require authentication.
        return True

    async def get_supported_assets(self) -> list[ProviderAssetSpec]:
        return [
            ProviderAssetSpec(
                provider_symbol=psym,
                symbol=sym,
                display_name=name,
                category_code="CRYPTO",
                market_type="LIVE",
                base_currency=base,
                quote_currency="USD",
                price_precision=2,
                supported_timeframes=[
                    "1m",
                    "2m",
                    "3m",
                    "5m",
                    "10m",
                    "15m",
                    "30m",
                    "1h",
                    "4h",
                    "1d",
                    "1w",
                ],
            )
            for psym, sym, name, base in SUPPORTED_CRYPTO_PAIRS
        ]

    async def get_quote(self, provider_symbol: str) -> StandardizedQuote | None:
        normalized_symbol = _normalize_coinbase_symbol(provider_symbol)
        url = f"{self.BASE_URL}/products/{normalized_symbol}/ticker"
        try:
            async with httpx.AsyncClient(timeout=self.timeout_ms / 1000) as client:
                resp = await client.get(url)
                if resp.status_code == 429:
                    self._rate_limit_errors += 1
                    self._status = "DELAYED"
                    self._error_message = "Provider rate limit reached"
                    return None
                if resp.status_code == 404:
                    self._error_message = (
                        f"Unsupported symbol '{normalized_symbol}' on Coinbase (HTTP 404)."
                    )
                    return None
                if resp.status_code != 200:
                    self._error_message = f"Quote HTTP {resp.status_code}"
                    return None
                data = resp.json()
                price = Decimal(str(data["price"]))
                bid = Decimal(str(data["bid"])) if data.get("bid") else None
                ask = Decimal(str(data["ask"])) if data.get("ask") else None
                ts = datetime.fromisoformat(str(data["time"]).replace("Z", "+00:00"))
                self._connected = True
                self._status = "CONNECTED"
                self._last_update_at = datetime.now(timezone.utc)
                self._error_message = None
                return StandardizedQuote(
                    symbol=normalized_symbol.replace("-", "/"),
                    category="CRYPTO",
                    market_type="LIVE",
                    provider=self.code,
                    price=price,
                    bid=bid,
                    ask=ask,
                    timestamp=ts,
                    status="CONNECTED",
                )
        except (httpx.HTTPError, KeyError, ValueError, InvalidOperation) as exc:
            self._connected = False
            self._status = "DISCONNECTED"
            self._error_message = str(exc)
            return None

    async def subscribe(self, symbols: list[str], handler: QuoteHandler) -> None:
        for s in symbols:
            self._subscriptions.add(s)

    async def unsubscribe(self, symbols: list[str]) -> None:
        for s in symbols:
            self._subscriptions.discard(s)

    async def get_historical_candles(
        self,
        provider_symbol: str,
        timeframe: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[StandardizedCandle]:
        agg_source = COINBASE_AGGREGATION_SOURCE.get(timeframe)
        granularity = agg_source[1] if agg_source else COINBASE_GRANULARITY.get(timeframe)
        if granularity is None:
            return []

        params: dict[str, str | int] = {"granularity": granularity}
        if start_time is not None:
            params["start"] = start_time.isoformat()
        if end_time is not None:
            params["end"] = end_time.isoformat()

        normalized_symbol = _normalize_coinbase_symbol(provider_symbol)
        url = f"{self.BASE_URL}/products/{normalized_symbol}/candles"
        try:
            async with httpx.AsyncClient(timeout=self.timeout_ms / 1000) as client:
                resp = await client.get(url, params=params)
                if resp.status_code == 429:
                    self._rate_limit_errors += 1
                    self._status = "DELAYED"
                    self._error_message = "Provider rate limit reached"
                    return []
                if resp.status_code == 404:
                    self._error_message = (
                        f"Unsupported symbol '{normalized_symbol}' on Coinbase (HTTP 404)."
                    )
                    return []
                if resp.status_code != 200:
                    self._error_message = f"Candles HTTP {resp.status_code}"
                    return []
                raw_rows = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            self._connected = False
            self._status = "DISCONNECTED"
            self._error_message = str(exc)
            return []

        candles: list[StandardizedCandle] = []
        base_tf = agg_source[0] if agg_source else timeframe
        for row in raw_rows:
            # Coinbase format: [time, low, high, open, close, volume]
            if not isinstance(row, list) or len(row) < 6:
                continue
            try:
                candles.append(
                    StandardizedCandle(
                        market_type="LIVE",
                        timeframe=base_tf,
                        time=datetime.fromtimestamp(int(row[0]), tz=timezone.utc),
                        open=Decimal(str(row[3])),
                        high=Decimal(str(row[2])),
                        low=Decimal(str(row[1])),
                        close=Decimal(str(row[4])),
                        volume=Decimal(str(row[5])),
                        provider=self.code,
                    )
                )
            except (ValueError, InvalidOperation):
                continue

        ordered = filter_and_sort_candles(candles)
        if agg_source:
            ordered = aggregate_candles(ordered, timeframe)

        self._connected = True
        self._status = "CONNECTED"
        self._last_update_at = datetime.now(timezone.utc)
        return ordered[-limit:] if limit > 0 else ordered

    def get_market_status(self, _provider_symbol: str) -> SessionStatus:
        return "OPEN"
