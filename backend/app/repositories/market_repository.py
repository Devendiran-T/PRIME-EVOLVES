"""Data access repository for market categories and assets."""

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.market import (
    Asset,
    AssetCategory,
    MarketProvider,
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
        if provider:
            stmt = stmt.join(ProviderAsset, ProviderAsset.asset_id == Asset.id).join(
                MarketProvider, ProviderAsset.provider_id == MarketProvider.id
            ).where(MarketProvider.code == provider.lower())
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Asset.symbol.ilike(pattern),
                    Asset.display_name.ilike(pattern),
                )
            )

        return list(self.db.scalars(stmt).unique().all())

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

    def list_favorite_asset_ids(self, user_id: int) -> list[int]:
        stmt = (
            select(UserFavoriteAsset.asset_id)
            .where(UserFavoriteAsset.user_id == user_id)
            .order_by(UserFavoriteAsset.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def add_favorite(self, user_id: int, asset_id: int) -> None:
        existing = self.db.scalar(
            select(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        if existing is None:
            self.db.add(UserFavoriteAsset(user_id=user_id, asset_id=asset_id))
            self.db.flush()

    def remove_favorite(self, user_id: int, asset_id: int) -> None:
        self.db.execute(
            delete(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )

    def list_favorite_asset_ids(self, user_id: int) -> list[int]:
        stmt = (
            select(UserFavoriteAsset.asset_id)
            .where(UserFavoriteAsset.user_id == user_id)
            .order_by(UserFavoriteAsset.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def add_favorite(self, user_id: int, asset_id: int) -> None:
        existing = self.db.scalar(
            select(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        if existing is None:
            self.db.add(UserFavoriteAsset(user_id=user_id, asset_id=asset_id))
            self.db.flush()

    def remove_favorite(self, user_id: int, asset_id: int) -> None:
        self.db.execute(
            delete(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        self.db.flush()

    def list_favorite_asset_ids(self, user_id: int) -> list[int]:
        stmt = select(UserFavoriteAsset.asset_id).where(
            UserFavoriteAsset.user_id == user_id
        )
        return list(self.db.scalars(stmt).all())

    def add_favorite(self, user_id: int, asset_id: int) -> None:
        existing = self.db.scalar(
            select(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        if existing is None:
            self.db.add(UserFavoriteAsset(user_id=user_id, asset_id=asset_id))
            self.db.commit()

    def remove_favorite(self, user_id: int, asset_id: int) -> None:
        self.db.execute(
            delete(UserFavoriteAsset).where(
                UserFavoriteAsset.user_id == user_id,
                UserFavoriteAsset.asset_id == asset_id,
            )
        )
        self.db.commit()
