"""Data access repository for market categories and assets."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, desc, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.market import (
    Asset,
    AssetCategory,
    MarketCandle,
    MarketProvider,
    MarketQuote,
    ProviderAsset,
    UserFavoriteAsset,
)


class MarketRepository:
    """Queries for dynamic asset categories and instruments."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_categories(self, active_only: bool = True) -> list[AssetCategory]:
        stmt = select(AssetCategory).order_by(AssetCategory.sort_order.asc(), AssetCategory.id.asc())
        if active_only:
            stmt = stmt.where(AssetCategory.status == "ACTIVE")
        return list(self.db.scalars(stmt).all())

    def list_assets(
        self,
        *,
        category: str | None = None,
        market_type: str | None = None,
        provider: str | None = None,
        status: str | None = None,
        availability: str | None = None,
        favorite_user_id: int | None = None,
        search: str | None = None,
    ) -> list[Asset]:
        stmt = (
            select(Asset)
            .join(AssetCategory, Asset.category_id == AssetCategory.id)
            .options(
                selectinload(Asset.category),
                selectinload(Asset.provider_mappings).selectinload(ProviderAsset.provider),
            )
            .where(Asset.is_active.is_(True))
            .order_by(AssetCategory.sort_order.asc(), Asset.symbol.asc())
        )

        if category:
            stmt = stmt.where(AssetCategory.code == category.upper())
        if market_type:
            stmt = stmt.where(Asset.market_type == market_type.upper())
        if status:
            stmt = stmt.where(Asset.status == status.upper())
        if availability:
            avail = availability.upper()
            if avail == "AVAILABLE":
                stmt = stmt.where(Asset.is_tradable.is_(True), Asset.status == "ACTIVE")
            elif avail == "UNAVAILABLE":
                stmt = stmt.where(or_(Asset.is_tradable.is_(False), Asset.status != "ACTIVE"))
        if favorite_user_id is not None:
            stmt = stmt.join(
                UserFavoriteAsset,
                (UserFavoriteAsset.asset_id == Asset.id)
                & (UserFavoriteAsset.user_id == favorite_user_id),
            )
        if provider:
            stmt = (
                stmt.join(ProviderAsset, ProviderAsset.asset_id == Asset.id)
                .join(MarketProvider, ProviderAsset.provider_id == MarketProvider.id)
                .where(MarketProvider.code == provider.lower())
            )
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Asset.symbol.ilike(pattern),
                    Asset.display_name.ilike(pattern),
                    Asset.base_currency.ilike(pattern),
                    Asset.quote_currency.ilike(pattern),
                    Asset.exchange.ilike(pattern),
                    AssetCategory.code.ilike(pattern),
                    AssetCategory.name.ilike(pattern),
                )
            )

        return list(self.db.scalars(stmt).unique().all())

    def get_latest_market_metrics(self, assets: list[Asset]) -> dict[int, dict[str, Any]]:
        """Read only genuine stored quotes and candles for the given assets (no fabrication)."""
        if not assets:
            return {}
        asset_ids = [a.id for a in assets]
        asset_market_types = {a.id: a.market_type for a in assets}
        metrics: dict[int, dict[str, Any]] = {}

        quote_rows = self.db.scalars(
            select(MarketQuote)
            .where(MarketQuote.asset_id.in_(asset_ids))
            .order_by(desc(MarketQuote.provider_timestamp), desc(MarketQuote.id))
        ).all()
        for q in quote_rows:
            if q.asset_id in metrics:
                continue
            if q.market_type != asset_market_types.get(q.asset_id):
                continue
            metrics[q.asset_id] = {
                "latest_price": q.price,
                "last_data_update_at": q.provider_timestamp,
                "price_change_pct": None,
                "open_price": None,
                "high_price": None,
                "low_price": None,
                "prev_close_price": None,
            }

        candle_rows = self.db.scalars(
            select(MarketCandle)
            .where(MarketCandle.asset_id.in_(asset_ids))
            .order_by(desc(MarketCandle.candle_timestamp), desc(MarketCandle.id))
        ).all()
        candles_by_asset: dict[int, list[MarketCandle]] = {}
        for c in candle_rows:
            if c.market_type != asset_market_types.get(c.asset_id):
                continue
            bucket = candles_by_asset.setdefault(c.asset_id, [])
            if len(bucket) < 20:
                bucket.append(c)

        for aid, bucket in candles_by_asset.items():
            latest_candle = bucket[0]
            prev_candle = bucket[1] if len(bucket) > 1 else None
            entry = metrics.setdefault(
                aid,
                {
                    "latest_price": latest_candle.close,
                    "last_data_update_at": latest_candle.candle_timestamp,
                    "price_change_pct": None,
                    "open_price": None,
                    "high_price": None,
                    "low_price": None,
                    "prev_close_price": None,
                },
            )
            if entry["latest_price"] is None:
                entry["latest_price"] = latest_candle.close
            if entry["last_data_update_at"] is None or (
                isinstance(entry["last_data_update_at"], datetime)
                and latest_candle.candle_timestamp > entry["last_data_update_at"]
            ):
                entry["last_data_update_at"] = latest_candle.candle_timestamp

            entry["open_price"] = bucket[-1].open
            entry["high_price"] = max(c.high for c in bucket)
            entry["low_price"] = min(c.low for c in bucket)
            reference_close = prev_candle.close if prev_candle is not None else latest_candle.open
            entry["prev_close_price"] = reference_close
            latest_px = entry["latest_price"]
            if latest_px is not None and reference_close and reference_close > Decimal("0"):
                pct = ((Decimal(latest_px) - Decimal(reference_close)) / Decimal(reference_close)) * Decimal("100")
                entry["price_change_pct"] = pct.quantize(Decimal("0.01"))

        return metrics

    def get_asset_by_id(self, asset_id: int) -> Asset | None:
        stmt = (
            select(Asset)
            .options(
                selectinload(Asset.category),
                selectinload(Asset.sessions),
                selectinload(Asset.provider_mappings).selectinload(ProviderAsset.provider),
            )
            .where(Asset.id == asset_id)
        )
        return self.db.scalar(stmt)

    def list_favorite_asset_ids(
        self, user_id: int, market_type: str | None = None
    ) -> list[int]:
        stmt = (
            select(UserFavoriteAsset.asset_id)
            .where(UserFavoriteAsset.user_id == user_id)
            .order_by(
                UserFavoriteAsset.sort_order.asc(),
                UserFavoriteAsset.id.asc(),
            )
        )
        if market_type:
            stmt = stmt.where(UserFavoriteAsset.market_type == market_type.upper())
        return list(self.db.scalars(stmt).all())

    def list_favorite_items(
        self, user_id: int, market_type: str | None = None
    ) -> list[UserFavoriteAsset]:
        stmt = (
            select(UserFavoriteAsset)
            .options(
                selectinload(UserFavoriteAsset.asset).selectinload(Asset.category),
                selectinload(UserFavoriteAsset.asset)
                .selectinload(Asset.provider_mappings)
                .selectinload(ProviderAsset.provider),
            )
            .where(UserFavoriteAsset.user_id == user_id)
            .order_by(
                UserFavoriteAsset.sort_order.asc(),
                UserFavoriteAsset.id.asc(),
            )
        )
        if market_type:
            stmt = stmt.where(UserFavoriteAsset.market_type == market_type.upper())
        return list(self.db.scalars(stmt).unique().all())

    def add_favorite(
        self, user_id: int, asset_id: int, market_type: str = "LIVE"
    ) -> None:
        existing = self.db.scalar(
            select(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        if existing is None:
            current_ids = self.list_favorite_asset_ids(user_id)
            self.db.add(
                UserFavoriteAsset(
                    user_id=user_id,
                    asset_id=asset_id,
                    market_type=market_type,
                    sort_order=len(current_ids),
                )
            )
            self.db.commit()

    def remove_favorite(self, user_id: int, asset_id: int) -> None:
        self.db.execute(
            delete(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        self.db.commit()

    def reorder_favorites(
        self, user_id: int, asset_ids: list[int], market_type: str | None = None
    ) -> list[int]:
        stmt = select(UserFavoriteAsset).where(UserFavoriteAsset.user_id == user_id)
        if market_type:
            stmt = stmt.where(UserFavoriteAsset.market_type == market_type.upper())
        rows = list(self.db.scalars(stmt).all())
        by_asset = {row.asset_id: row for row in rows}
        order = 0
        for aid in asset_ids:
            if aid in by_asset:
                by_asset[aid].sort_order = order
                order += 1
        for row in rows:
            if row.asset_id not in asset_ids:
                row.sort_order = order
                order += 1
        self.db.commit()
        return self.list_favorite_asset_ids(user_id, market_type=market_type)
