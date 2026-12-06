"""Asset catalog service."""

from app.core.exceptions import NotFoundException, ValidationException
from app.models.market import Asset
from app.repositories.market_repository import MarketRepository
from app.schemas.market import (
    AssetCategoryOut,
    AssetDetailOut,
    AssetListResponse,
    AssetOut,
    MarketSessionOut,
)


def _to_asset_out(asset: Asset) -> AssetOut:
    primary_provider = next(
        (m.provider.code for m in asset.provider_mappings if m.is_primary and m.provider),
        None,
    )
    return AssetOut(
        id=asset.id,
        symbol=asset.symbol,
        display_name=asset.display_name,
        category_id=asset.category_id,
        category_code=asset.category.code if asset.category else None,
        category_name=asset.category.name if asset.category else None,
        market_type="OTC" if asset.market_type == "OTC" else "LIVE",
        base_currency=asset.base_currency,
        quote_currency=asset.quote_currency,
        price_precision=asset.price_precision,
        min_price_increment=asset.min_price_increment,
        is_tradable=asset.is_tradable,
        is_active=asset.is_active,
        status=asset.status,
        supported_timeframes=asset.supported_timeframes or [],
        supported_expiry_options=asset.supported_expiry_options or [],
        min_trade_amount=asset.min_trade_amount,
        max_trade_amount=asset.max_trade_amount,
        payout_percentage=asset.payout_percentage,
        last_data_update_at=asset.last_data_update_at,
        primary_provider_code=primary_provider,
    )


class AssetService:
    """Business logic for market categories and instruments."""

    def __init__(self, repository: MarketRepository) -> None:
        self.repository = repository

    def list_categories(self) -> list[AssetCategoryOut]:
        categories = self.repository.list_categories(active_only=True)
        return [AssetCategoryOut.model_validate(c) for c in categories]

    def list_assets(
        self,
        *,
        category: str | None = None,
        market_type: str | None = None,
        provider: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> AssetListResponse:
        if market_type and market_type.upper() not in {"LIVE", "OTC"}:
            raise ValidationException(
                "Invalid market_type filter. Expected 'LIVE' or 'OTC'."
            )

        assets = self.repository.list_assets(
            category=category,
            market_type=market_type,
            provider=provider,
            status=status,
            search=search,
        )
        items = [_to_asset_out(a) for a in assets]
        return AssetListResponse(items=items, total=len(items))

    def get_asset_detail(self, asset_id: int) -> AssetDetailOut:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        asset = self.repository.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        base = _to_asset_out(asset)
        sessions = [MarketSessionOut.model_validate(s) for s in asset.sessions]
        return AssetDetailOut(**base.model_dump(), sessions=sessions)

    def list_favorites(self, user_id: int) -> list[int]:
        return self.repository.list_favorite_asset_ids(user_id)

    def add_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        if self.repository.get_asset_by_id(asset_id) is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        self.repository.add_favorite(user_id, asset_id)
        self.repository.db.commit()
        return self.repository.list_favorite_asset_ids(user_id)

    def remove_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        self.repository.remove_favorite(user_id, asset_id)
        self.repository.db.commit()
        return self.repository.list_favorite_asset_ids(user_id)

    def list_favorites(self, user_id: int) -> list[int]:
        return self.repository.list_favorite_asset_ids(user_id)

    def add_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        if self.repository.get_asset_by_id(asset_id) is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        self.repository.add_favorite(user_id, asset_id)
        self.repository.db.commit()
        return self.repository.list_favorite_asset_ids(user_id)

    def remove_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        self.repository.remove_favorite(user_id, asset_id)
        self.repository.db.commit()
        return self.repository.list_favorite_asset_ids(user_id)

    def list_favorite_ids(self, user_id: int) -> list[int]:
        return self.repository.list_favorite_asset_ids(user_id)

    def add_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        if self.repository.get_asset_by_id(asset_id) is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        self.repository.add_favorite(user_id, asset_id)
        return self.repository.list_favorite_asset_ids(user_id)

    def remove_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        self.repository.remove_favorite(user_id, asset_id)
        return self.repository.list_favorite_asset_ids(user_id)
