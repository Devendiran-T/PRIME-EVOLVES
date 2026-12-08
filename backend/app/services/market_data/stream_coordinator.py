"""Real-time market data WebSocket stream coordinator with strict LIVE/OTC isolation."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from app.core.database import get_session_factory
from app.core.logging import get_logger
from app.integrations.market_data.base_provider import ensure_utc
from app.integrations.market_data.candle_aggregator import TIMEFRAME_SECONDS
from app.integrations.market_data.provider_registry import get_market_data_registry
from app.repositories.market_repository import MarketRepository
from app.services.market_data.market_data_service import quality_monitor
from app.websockets.manager import ws_manager

logger = get_logger(__name__)


@dataclass
class _RunningCandle:
    bucket_epoch: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal


def format_md_channel(asset_id: int, market_type: str, timeframe: str) -> str:
    return f"md:{asset_id}:{market_type.upper()}:{timeframe}"


def parse_md_channel(channel: str) -> tuple[int, str, str] | None:
    if not channel.startswith("md:"):
        return None
    parts = channel.split(":")
    if len(parts) != 4:
        return None
    try:
        asset_id = int(parts[1])
    except ValueError:
        return None
    market_type = parts[2].upper()
    timeframe = parts[3]
    if asset_id <= 0 or market_type not in {"LIVE", "OTC"} or timeframe not in TIMEFRAME_SECONDS:
        return None
    return asset_id, market_type, timeframe


class MarketStreamCoordinator:
    """Polls authorized connected market providers only when subscribers are listening."""

    def __init__(self, poll_interval_sec: float = 4.0) -> None:
        self._poll_interval_sec = poll_interval_sec
        self._task: asyncio.Task[None] | None = None
        self._running = False
        self._candles: dict[tuple[int, str, str], _RunningCandle] = {}
        self._last_status: dict[tuple[int, str], str] = {}

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop(), name="market_stream_coordinator")
        logger.info("MarketStreamCoordinator started (interval=%.1fs)", self._poll_interval_sec)

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("MarketStreamCoordinator stopped")

    async def _loop(self) -> None:
        while self._running:
            try:
                await self.tick_once()
            except Exception as exc:  # noqa: BLE001
                logger.warning("MarketStreamCoordinator tick failed: %s", exc)
            await asyncio.sleep(self._poll_interval_sec)

    async def tick_once(self) -> None:
        channels = ws_manager.list_active_channels(prefix="md:")
        if not channels:
            return

        grouped: dict[tuple[int, str], set[str]] = {}
        for ch in channels:
            parsed = parse_md_channel(ch)
            if parsed is None:
                continue
            aid, mtype, tf = parsed
            grouped.setdefault((aid, mtype), set()).add(tf)

        if not grouped:
            return

        registry = get_market_data_registry()
        session = get_session_factory()()
        try:
            repo = MarketRepository(session)
            for (asset_id, market_type), timeframes in grouped.items():
                asset = repo.get_asset_by_id(asset_id)
                if asset is None or asset.market_type != market_type:
                    continue
                mapping = next(
                    (m for m in asset.provider_mappings if m.is_primary and m.provider),
                    None,
                )
                if mapping is None or mapping.provider is None:
                    await self._emit_status_if_changed(
                        asset_id,
                        market_type,
                        timeframes,
                        "UNAVAILABLE",
                        "No provider mapping configured for this instrument.",
                    )
                    continue

                provider = registry.get(
                    mapping.provider.code,
                    required_market_type="OTC" if market_type == "OTC" else "LIVE",
                )
                if provider is None or not await provider.authenticate():
                    reason = (
                        "Authorized OTC provider not configured."
                        if market_type == "OTC"
                        else f"Provider '{mapping.provider.code}' requires configuration."
                    )
                    await self._emit_status_if_changed(
                        asset_id, market_type, timeframes, "UNAVAILABLE", reason
                    )
                    continue

                raw_quote = await provider.get_quote(mapping.provider_symbol)
                if raw_quote is None:
                    snap = provider.get_provider_status()
                    await self._emit_status_if_changed(
                        asset_id,
                        market_type,
                        timeframes,
                        snap.status,
                        snap.error_message or "No live quote received from provider.",
                    )
                    continue

                enriched = raw_quote.model_copy(
                    update={
                        "asset_id": asset.id,
                        "symbol": asset.symbol,
                        "category": asset.category.code if asset.category else "MARKET",
                    }
                )
                validated = quality_monitor.validate_quote(
                    enriched, expected_market_type=market_type
                )
                if validated is None:
                    continue

                ts = ensure_utc(validated.timestamp)
                now_utc = datetime.now(timezone.utc)
                self._last_status[(asset_id, market_type)] = validated.status

                for tf in timeframes:
                    ch = format_md_channel(asset_id, market_type, tf)
                    await ws_manager.broadcast_channel(
                        ch,
                        {
                            "event": "quote_update",
                            "type": "quote",
                            "asset_id": asset.id,
                            "symbol": asset.symbol,
                            "market_type": market_type,
                            "price": str(validated.price),
                            "bid": str(validated.bid) if validated.bid is not None else None,
                            "ask": str(validated.ask) if validated.ask is not None else None,
                            "timestamp": ts.isoformat(),
                            "received_at": now_utc.isoformat(),
                            "provider": validated.provider,
                            "status": validated.status,
                            "is_stale": validated.is_stale,
                        },
                    )

                    tf_sec = TIMEFRAME_SECONDS[tf]
                    bucket_epoch = (int(ts.timestamp()) // tf_sec) * tf_sec
                    key = (asset.id, market_type, tf)
                    running = self._candles.get(key)
                    if running is None or running.bucket_epoch != bucket_epoch:
                        running = _RunningCandle(
                            bucket_epoch=bucket_epoch,
                            open=validated.price,
                            high=validated.price,
                            low=validated.price,
                            close=validated.price,
                        )
                        self._candles[key] = running
                    else:
                        running.high = max(running.high, validated.price)
                        running.low = min(running.low, validated.price)
                        running.close = validated.price

                    bucket_iso = datetime.fromtimestamp(
                        bucket_epoch, tz=timezone.utc
                    ).isoformat()
                    await ws_manager.broadcast_channel(
                        ch,
                        {
                            "event": "candle_update",
                            "asset_id": asset.id,
                            "market_type": market_type,
                            "timeframe": tf,
                            "timestamp": bucket_iso,
                            "open": str(running.open),
                            "high": str(running.high),
                            "low": str(running.low),
                            "close": str(running.close),
                            "provider": validated.provider,
                        },
                    )
        finally:
            session.close()

    async def _emit_status_if_changed(
        self,
        asset_id: int,
        market_type: str,
        timeframes: set[str],
        status: str,
        message: str,
    ) -> None:
        key = (asset_id, market_type)
        if self._last_status.get(key) == status:
            return
        self._last_status[key] = status
        payload = {
            "event": "status",
            "asset_id": asset_id,
            "market_type": market_type,
            "status": status,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        for tf in timeframes:
            await ws_manager.broadcast_channel(
                format_md_channel(asset_id, market_type, tf), payload
            )


market_stream_coordinator = MarketStreamCoordinator()
