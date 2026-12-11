"""PyQuotex market data adapter implementing BaseMarketDataProvider with LIVE/OTC isolation."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.market_data.base_provider import (
    BaseMarketDataProvider,
    MarketType,
    ProviderAssetSpec,
    QuoteHandler,
    StandardizedCandle,
    StandardizedQuote,
)
from app.integrations.market_data.candle_aggregator import aggregate_candles
from app.integrations.quotex.client_manager import (
    QuotexConnectionManager,
    get_quotex_connection_manager,
)
from app.integrations.quotex.timeframe_mapper import (
    SUPPORTED_PLATFORM_TIMEFRAMES,
    map_timeframe_to_seconds,
)

logger = get_logger(__name__)


def _is_otc_symbol(symbol: str) -> bool:
    lowered = symbol.strip().lower()
    return lowered.endswith("_otc") or "(otc)" in lowered


def _classify_category(symbol: str) -> str:
    upper = symbol.upper().replace("_OTC", "")
    crypto_prefixes = ("BTC", "ETH", "SOL", "XRP", "LTC", "DOGE", "ADA", "BNB", "BCH")
    commodity_prefixes = ("XAU", "XAG", "UKO", "USO", "GOLD", "SILVER", "OIL")
    index_prefixes = ("SPX", "NDX", "DJI", "DAX", "FTSE", "UK100", "US30", "US100", "US500")
    if any(upper.startswith(p) for p in crypto_prefixes):
        return "CRYPTO"
    if any(upper.startswith(p) for p in commodity_prefixes):
        return "COMMODITIES"
    if any(upper.startswith(p) for p in index_prefixes):
        return "INDICES"
    if len(upper) == 6 and upper.isalpha():
        return "FOREX"
    return "STOCKS"


class QuotexMarketDataProvider(BaseMarketDataProvider):
    """Market data adapter backed by PyQuotex with strict LIVE vs OTC separation."""

    def __init__(
        self,
        *,
        code: str = "quotex_live",
        name: str = "Quotex Market Feed",
        category_scope: str = "MULTI",
        market_type: MarketType = "LIVE",
        manager: QuotexConnectionManager | None = None,
    ) -> None:
        super().__init__(
            code=code,
            name=name,
            category_scope=category_scope,
            market_type=market_type,
        )
        self._manager = manager or get_quotex_connection_manager()
        self._subscriptions: dict[str, QuoteHandler] = {}
        self._poll_task: asyncio.Task[None] | None = None

    def _is_authorized_for_market_type(self, symbol: str) -> bool:
        settings = get_settings()
        is_otc = _is_otc_symbol(symbol)
        if self.market_type == "OTC":
            return settings.quotex_otc_enabled and is_otc
        return not is_otc

    async def connect(self) -> bool:
        if self.market_type == "OTC" and not get_settings().quotex_otc_enabled:
            self._connected = False
            self._status = "UNAVAILABLE"
            self._error_message = "Authorized OTC feed is disabled."
            return False

        self._status = "CONNECTING"
        ok = await self._manager.connect()
        self._connected = ok
        if ok:
            self._status = "CONNECTED"
            self._last_connected_at = self._manager.last_connected_at
            self._error_message = None
        else:
            self._status = "UNAVAILABLE" if not self._manager.is_configured else "DISCONNECTED"
            self._error_message = self._manager.last_error
        return ok

    async def disconnect(self) -> None:
        if self._poll_task is not None:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
            self._poll_task = None
        self._subscriptions.clear()
        self._connected = False
        self._status = "DISCONNECTED"

    async def authenticate(self) -> bool:
        if not self._manager.is_configured:
            self._connected = False
            self._status = "UNAVAILABLE"
            self._error_message = "Quotex credentials not configured."
            return False
        if self.market_type == "OTC" and not get_settings().quotex_otc_enabled:
            self._connected = False
            self._status = "UNAVAILABLE"
            self._error_message = "Quotex OTC feed disabled."
            return False
        return await self.connect()

    async def get_supported_assets(self) -> list[ProviderAssetSpec]:
        client = await self._manager.get_client()
        if client is None:
            return []

        settings = get_settings()
        try:
            instruments = await client.get_instruments(timeout=settings.quotex_timeout_seconds)
        except Exception as exc:  # noqa: BLE001
            self._error_message = str(exc)
            logger.warning("Quotex get_instruments failed: %s", exc)
            return []

        specs: list[ProviderAssetSpec] = []
        for item in instruments or []:
            if not isinstance(item, (list, tuple)) or len(item) < 3:
                continue
            provider_symbol = str(item[1])
            display_name = str(item[2]).replace("\n", " ").strip()
            if not self._is_authorized_for_market_type(provider_symbol):
                continue

            is_otc = _is_otc_symbol(provider_symbol)
            clean_sym = provider_symbol.replace("_otc", "").replace("_OTC", "")
            category_code = "OTC" if is_otc else _classify_category(provider_symbol)
            specs.append(
                ProviderAssetSpec(
                    provider_symbol=provider_symbol,
                    symbol=provider_symbol if is_otc else clean_sym,
                    display_name=display_name or provider_symbol,
                    category_code=category_code,
                    market_type="OTC" if is_otc else "LIVE",
                    price_precision=5,
                    supported_timeframes=SUPPORTED_PLATFORM_TIMEFRAMES,
                )
            )
        return specs

    async def get_quote(self, provider_symbol: str) -> StandardizedQuote | None:
        if not self._is_authorized_for_market_type(provider_symbol):
            logger.warning(
                "Rejected cross-market quote request for '%s' on %s provider '%s'.",
                provider_symbol,
                self.market_type,
                self.code,
            )
            return None

        client = await self._manager.get_client()
        if client is None:
            self._status = "UNAVAILABLE"
            return None

        settings = get_settings()
        try:
            # Never allow force_open=True (prevents LIVE -> OTC fallback)
            _, asset_info = await client.check_asset_open(provider_symbol)
            if not asset_info or not asset_info[2]:
                self._status = "MARKET_CLOSED"
                self._error_message = f"Instrument '{provider_symbol}' is currently closed."
                return None

            ticks = await client.get_realtime_price(provider_symbol)
            if not ticks:
                await client.start_realtime_price(
                    provider_symbol,
                    period=60,
                    timeout=settings.quotex_timeout_seconds,
                )
                ticks = await client.get_realtime_price(provider_symbol)

            if not ticks:
                return None

            latest = ticks[-1]
            raw_price = latest.get("price") if isinstance(latest, dict) else None
            if raw_price is None:
                return None

            price = Decimal(str(raw_price))
            if not price.is_finite() or price <= Decimal("0"):
                return None

            raw_ts = latest.get("time") if isinstance(latest, dict) else None
            ts = (
                datetime.fromtimestamp(float(raw_ts), tz=timezone.utc)
                if raw_ts
                else datetime.now(timezone.utc)
            )

            self._last_update_at = ts
            self._status = "CONNECTED"
            self._error_message = None

            return StandardizedQuote(
                symbol=provider_symbol,
                category="OTC" if self.market_type == "OTC" else _classify_category(provider_symbol),
                market_type=self.market_type,
                provider=self.code,
                price=price,
                bid=price,
                ask=price,
                timestamp=ts,
                status="CONNECTED",
                is_stale=False,
            )
        except (InvalidOperation, ValueError, TypeError) as exc:
            self._error_message = str(exc)
            logger.warning("Invalid quote payload from Quotex for %s: %s", provider_symbol, exc)
            return None
        except Exception as exc:  # noqa: BLE001
            self._error_message = str(exc)
            self._status = "DISCONNECTED"
            logger.warning("Quotex get_quote error for %s: %s", provider_symbol, exc)
            return None

    async def subscribe(self, symbols: list[str], handler: QuoteHandler) -> None:
        client = await self._manager.get_client()
        if client is None:
            return
        for symbol in symbols:
            if not self._is_authorized_for_market_type(symbol):
                continue
            self._subscriptions[symbol] = handler
            try:
                await client.start_candles_stream(symbol, 60)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to subscribe Quotex stream for %s: %s", symbol, exc)

        if self._subscriptions and self._poll_task is None:
            self._poll_task = asyncio.create_task(self._poll_subscriptions())

    async def unsubscribe(self, symbols: list[str]) -> None:
        client = await self._manager.get_client()
        for symbol in symbols:
            self._subscriptions.pop(symbol, None)
            if client is not None:
                try:
                    await client.stop_candles_stream(symbol)
                except Exception:  # noqa: BLE001
                    pass

        if not self._subscriptions and self._poll_task is not None:
            self._poll_task.cancel()
            self._poll_task = None

    async def _poll_subscriptions(self) -> None:
        while self._subscriptions:
            for symbol, handler in list(self._subscriptions.items()):
                quote = await self.get_quote(symbol)
                if quote is not None:
                    await handler(quote)
            await asyncio.sleep(1.0)

    async def get_historical_candles(
        self,
        provider_symbol: str,
        timeframe: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[StandardizedCandle]:
        if not self._is_authorized_for_market_type(provider_symbol):
            return []

        aggregate_target: str | None = None
        fetch_tf = timeframe
        fetch_limit = limit
        if timeframe.strip().lower() == "3m":
            aggregate_target = "3m"
            fetch_tf = "1m"
            fetch_limit = min(limit * 3, 500)

        period = map_timeframe_to_seconds(fetch_tf)
        client = await self._manager.get_client()
        if client is None:
            return []

        settings = get_settings()
        end_epoch = end_time.timestamp() if end_time else datetime.now(timezone.utc).timestamp()
        offset_seconds = max(period * max(fetch_limit, 1), period)

        try:
            raw_candles = await client.get_candles(
                provider_symbol,
                end_epoch,
                offset_seconds,
                period,
                timeout=settings.quotex_timeout_seconds,
            )
        except Exception as exc:  # noqa: BLE001
            self._error_message = str(exc)
            logger.warning("Quotex get_candles failed for %s: %s", provider_symbol, exc)
            return []

        if not raw_candles:
            return []

        self._connected = True
        self._status = "CONNECTED"
        self._last_update_at = datetime.now(timezone.utc)
        self._error_message = None

        normalized: list[StandardizedCandle] = []
        for item in raw_candles[-fetch_limit:]:
            if not isinstance(item, dict):
                continue
            try:
                t_val = item.get("time")
                o_val = Decimal(str(item["open"]))
                h_val = Decimal(str(item["high"]))
                l_val = Decimal(str(item["low"]))
                c_val = Decimal(str(item["close"]))
                if t_val is None or o_val <= 0 or h_val <= 0 or l_val <= 0 or c_val <= 0:
                    continue
                candle_time = datetime.fromtimestamp(float(t_val), tz=timezone.utc)
                if start_time and candle_time < start_time:
                    continue
                normalized.append(
                    StandardizedCandle(
                        market_type=self.market_type,
                        timeframe=fetch_tf,
                        time=candle_time,
                        open=o_val,
                        high=h_val,
                        low=l_val,
                        close=c_val,
                        volume=Decimal(str(item.get("volume", 0) or 0)),
                        provider=self.code,
                    )
                )
            except (KeyError, InvalidOperation, ValueError, TypeError):
                continue

        if aggregate_target:
            return aggregate_candles(normalized, aggregate_target)[-limit:]
        return normalized
