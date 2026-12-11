"""Real-time quote ingestion, historical candle retrieval, and market status service."""

import json
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ValidationException
from app.core.redis import get_redis
from app.integrations.market_data.base_provider import (
    DataQualityStatus,
    SessionStatus,
    StandardizedQuote,
    ensure_utc,
)
from app.integrations.market_data.candle_aggregator import (
    TIMEFRAME_SECONDS,
    filter_and_sort_candles,
)
from app.integrations.market_data.provider_health import MarketDataQualityMonitor
from app.integrations.market_data.provider_registry import (
    MarketDataProviderRegistry,
    get_market_data_registry,
)
from app.models.market import Asset, MarketCandle, MarketQuote, ProviderAsset
from app.repositories.market_repository import MarketRepository
from app.schemas.market_data import (
    AssetMarketStatusOut,
    CandleListResponse,
    CandleOut,
    QuoteOut,
)

quality_monitor = MarketDataQualityMonitor()


class MarketDataService:
    """Coordinates provider adapters, validation, Redis cache, and MySQL persistence."""

    def __init__(
        self,
        db: Session,
        registry: MarketDataProviderRegistry | None = None,
    ) -> None:
        self.db = db
        self.repo = MarketRepository(db)
        self.registry = registry or get_market_data_registry()

    def _get_asset_and_mapping(
        self, asset_id: int, market_type: str | None = None
    ) -> tuple[Asset, ProviderAsset | None]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        asset = self.repo.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        if market_type and market_type.upper() != asset.market_type:
            raise ValidationException(
                f"Asset {asset.symbol} is {asset.market_type}, not {market_type.upper()}. Cross-market substitution is prohibited."
            )
        primary_mapping = next(
            (m for m in asset.provider_mappings if m.is_primary and m.provider),
            None,
        )
        return asset, primary_mapping

    async def get_latest_quote(
        self,
        asset_id: int,
        market_type: str | None = None,
        *,
        persist_quote: bool = True,
        asset: Asset | None = None,
        mapping: ProviderAsset | None = None,
    ) -> QuoteOut:
        if asset is None:
            asset, mapping = self._get_asset_and_mapping(asset_id, market_type)
        elif mapping is None:
            mapping = next(
                (m for m in asset.provider_mappings if m.is_primary and m.provider),
                None,
            )
        cat_code = asset.category.code if asset.category else "UNKNOWN"
        mtype: str = "OTC" if asset.market_type == "OTC" else "LIVE"

        if mapping is None or mapping.provider is None:
            return QuoteOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                category=cat_code,
                market_type=mtype,  # type: ignore[arg-type]
                status="UNAVAILABLE",
                message="No provider mapping configured for this instrument.",
            )

        provider = self.registry.get(
            mapping.provider.code,
            required_market_type=mtype,  # type: ignore[arg-type]
        )
        if provider is None:
            return QuoteOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                category=cat_code,
                market_type=mtype,  # type: ignore[arg-type]
                provider=mapping.provider.code,
                status="UNAVAILABLE",
                message="Provider adapter not available for this market type.",
            )

        raw_quote = await provider.get_quote(mapping.provider_symbol)
        if raw_quote is not None:
            enriched = raw_quote.model_copy(
                update={"asset_id": asset.id, "symbol": asset.symbol, "category": cat_code}
            )
            validated = quality_monitor.validate_quote(
                enriched, expected_market_type=mtype
            )
            if validated is not None:
                await self._cache_quote(validated)
                if persist_quote:
                    self._persist_quote(asset, mapping.provider_id, validated)
                return QuoteOut(
                    asset_id=asset.id,
                    symbol=asset.symbol,
                    category=cat_code,
                    market_type=mtype,  # type: ignore[arg-type]
                    provider=validated.provider,
                    price=validated.price,
                    bid=validated.bid,
                    ask=validated.ask,
                    timestamp=validated.timestamp,
                    status=validated.status,
                    is_stale=validated.is_stale,
                )

        # Fallback to last stored DB quote ONLY marked as STALE if expired
        last_db = self.db.scalar(
            select(MarketQuote)
            .where(
                MarketQuote.asset_id == asset.id,
                MarketQuote.market_type == mtype,
            )
            .order_by(desc(MarketQuote.provider_timestamp))
            .limit(1)
        )
        if last_db is not None:
            ts = ensure_utc(last_db.provider_timestamp)
            stale = quality_monitor.is_quote_stale(ts)
            return QuoteOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                category=cat_code,
                market_type=mtype,  # type: ignore[arg-type]
                provider=mapping.provider.code,
                price=last_db.price,
                bid=last_db.bid,
                ask=last_db.ask,
                timestamp=ts,
                status="STALE" if stale else provider.get_provider_status().status,
                is_stale=stale,
                message="Last recorded quote (provider disconnected or delayed)." if stale else None,
            )

        return QuoteOut(
            asset_id=asset.id,
            symbol=asset.symbol,
            category=cat_code,
            market_type=mtype,  # type: ignore[arg-type]
            provider=mapping.provider.code,
            status=provider.get_provider_status().status,
            message=provider.get_provider_status().error_message
            or "No live quote available from provider.",
        )

    async def get_historical_candles(
        self,
        asset_id: int,
        *,
        timeframe: str = "1m",
        from_ts: datetime | None = None,
        to_ts: datetime | None = None,
        limit: int = 100,
        market_type: str | None = None,
    ) -> CandleListResponse:
        if timeframe not in TIMEFRAME_SECONDS:
            raise ValidationException(
                f"Unsupported timeframe '{timeframe}'. Supported: {sorted(TIMEFRAME_SECONDS.keys())}"
            )
        if limit < 1 or limit > 500:
            raise ValidationException("limit must be between 1 and 500.")

        asset, mapping = self._get_asset_and_mapping(asset_id, market_type)
        supported_tfs = set(asset.supported_timeframes or [])
        if timeframe in {"5s", "15s", "30s"} and timeframe not in supported_tfs:
            raise ValidationException(
                f"Timeframe '{timeframe}' requires a sub-minute feed not supported by this instrument's source."
            )
        mtype: str = "OTC" if asset.market_type == "OTC" else "LIVE"

        if mapping is None or mapping.provider is None:
            return CandleListResponse(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_type=mtype,  # type: ignore[arg-type]
                timeframe=timeframe,
                status="UNAVAILABLE",
                candles=[],
            )

        provider = self.registry.get(
            mapping.provider.code,
            required_market_type=mtype,  # type: ignore[arg-type]
        )
        if provider is None:
            return CandleListResponse(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_type=mtype,  # type: ignore[arg-type]
                timeframe=timeframe,
                provider=mapping.provider.code,
                status="UNAVAILABLE",
                candles=[],
            )

        raw_candles = await provider.get_historical_candles(
            mapping.provider_symbol,
            timeframe,
            start_time=from_ts,
            end_time=to_ts,
            limit=limit,
        )
        valid_candles = filter_and_sort_candles(raw_candles)

        if valid_candles:
            self._persist_candles(asset, mapping.provider_id, timeframe, valid_candles)
            return CandleListResponse(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_type=mtype,  # type: ignore[arg-type]
                timeframe=timeframe,
                provider=mapping.provider.code,
                status=provider.get_provider_status().status,
                candles=[
                    CandleOut(
                        asset_id=asset.id,
                        market_type=mtype,  # type: ignore[arg-type]
                        timeframe=timeframe,
                        time=ensure_utc(c.time),
                        open=c.open,
                        high=c.high,
                        low=c.low,
                        close=c.close,
                        volume=c.volume,
                        provider=c.provider,
                    )
                    for c in valid_candles
                ],
            )

        # Fallback to persisted candles if provider returned empty/disconnected
        stmt = (
            select(MarketCandle)
            .where(
                MarketCandle.asset_id == asset.id,
                MarketCandle.market_type == mtype,
                MarketCandle.timeframe == timeframe,
            )
        )
        if from_ts is not None:
            stmt = stmt.where(MarketCandle.candle_timestamp >= ensure_utc(from_ts))
        if to_ts is not None:
            stmt = stmt.where(MarketCandle.candle_timestamp <= ensure_utc(to_ts))
        stmt = stmt.order_by(MarketCandle.candle_timestamp.asc()).limit(limit)
        stored = list(self.db.scalars(stmt).all())
        return CandleListResponse(
            asset_id=asset.id,
            symbol=asset.symbol,
            market_type=mtype,  # type: ignore[arg-type]
            timeframe=timeframe,
            provider=mapping.provider.code,
            status=provider.get_provider_status().status,
            candles=[
                CandleOut(
                    asset_id=asset.id,
                    market_type=mtype,  # type: ignore[arg-type]
                    timeframe=timeframe,
                    time=ensure_utc(c.candle_timestamp),
                    open=c.open,
                    high=c.high,
                    low=c.low,
                    close=c.close,
                    volume=c.volume,
                    provider=mapping.provider.code,
                )
                for c in stored
            ],
        )

    def get_asset_status(self, asset_id: int) -> AssetMarketStatusOut:
        asset, mapping = self._get_asset_and_mapping(asset_id)
        mtype: str = "OTC" if asset.market_type == "OTC" else "LIVE"

        session_status: SessionStatus = "UNKNOWN"
        now_utc = datetime.now(timezone.utc)
        if any(s.is_24_7 for s in asset.sessions):
            session_status = "OPEN"
        elif asset.sessions:
            now_t = now_utc.time()
            in_session = any(
                s.open_time_utc <= now_t <= s.close_time_utc for s in asset.sessions
            )
            session_status = "OPEN" if in_session else "CLOSED"

        data_status: DataQualityStatus = "UNAVAILABLE"
        last_update: datetime | None = asset.last_data_update_at
        if mapping and mapping.provider:
            prov = self.registry.get(
                mapping.provider.code,
                required_market_type=mtype,  # type: ignore[arg-type]
            )
            if prov is not None:
                snap = prov.get_provider_status()
                data_status = snap.status
                last_update = snap.last_update_at or last_update

        return AssetMarketStatusOut(
            asset_id=asset.id,
            symbol=asset.symbol,
            market_type=mtype,  # type: ignore[arg-type]
            session_status=session_status,
            data_status=data_status,
            is_tradable=asset.is_tradable,
            last_update_at=last_update,
        )

    async def _cache_quote(self, quote: StandardizedQuote) -> None:
        try:
            redis = await get_redis()
            key = f"market:quote:{quote.asset_id}:{quote.market_type}"
            await redis.set(key, quote.model_dump_json(), ex=120)
        except Exception:  # noqa: BLE001
            pass

    def _persist_quote(
        self, asset: Asset, provider_id: int, quote: StandardizedQuote
    ) -> None:
        now = datetime.now(timezone.utc)
        self.db.add(
            MarketQuote(
                asset_id=asset.id,
                market_type=quote.market_type,
                provider_id=provider_id,
                price=quote.price,
                bid=quote.bid,
                ask=quote.ask,
                provider_timestamp=quote.timestamp,
                received_at=now,
            )
        )
        asset.last_data_update_at = quote.timestamp
        self.db.flush()

        # Bounded retention: retain latest 50 ticks per (asset_id, market_type)
        stale_ids = list(
            self.db.scalars(
                select(MarketQuote.id)
                .where(
                    MarketQuote.asset_id == asset.id,
                    MarketQuote.market_type == quote.market_type,
                )
                .order_by(desc(MarketQuote.id))
                .offset(50)
            ).all()
        )
        if stale_ids:
            from sqlalchemy import delete

            self.db.execute(delete(MarketQuote).where(MarketQuote.id.in_(stale_ids)))
        self.db.commit()

    def _persist_candles(
        self, asset: Asset, provider_id: int, timeframe: str, candles: list
    ) -> None:
        for c in candles:
            ts = ensure_utc(c.time)
            existing = self.db.scalar(
                select(MarketCandle).where(
                    MarketCandle.asset_id == asset.id,
                    MarketCandle.market_type == asset.market_type,
                    MarketCandle.provider_id == provider_id,
                    MarketCandle.timeframe == timeframe,
                    MarketCandle.candle_timestamp == ts,
                )
            )
            if existing is None:
                self.db.add(
                    MarketCandle(
                        asset_id=asset.id,
                        market_type=asset.market_type,
                        provider_id=provider_id,
                        timeframe=timeframe,
                        open=c.open,
                        high=c.high,
                        low=c.low,
                        close=c.close,
                        volume=c.volume,
                        candle_timestamp=ts,
                    )
                )
        self.db.commit()
