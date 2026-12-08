"""Asset catalog, search, status, and favorites service."""

import math
from decimal import Decimal
from typing import Any

from app.core.exceptions import NotFoundException, ValidationException
from app.integrations.market_data.provider_registry import get_market_data_registry
from app.models.market import Asset
from app.repositories.market_repository import MarketRepository
from app.schemas.market import (
    AssetCategoryOut,
    AssetDetailOut,
    AssetListResponse,
    AssetOut,
    FavoriteAssetItemOut,
    MarketFeedStatusSummary,
    MarketSessionOut,
)

VALID_AVAILABILITY_FILTERS = {"ALL", "AVAILABLE", "UNAVAILABLE"}
VALID_SORT_OPTIONS = {"default", "alphabetical", "name", "gain", "loss", "recent"}


def _to_asset_out(
    asset: Asset,
    metrics: dict[str, Any] | None = None,
    provider_statuses: dict[str, str] | None = None,
) -> AssetOut:
    primary_mapping = next(
        (m for m in asset.provider_mappings if m.is_primary and m.provider),
        None,
    )
    primary_provider_code = (
        primary_mapping.provider.code if primary_mapping and primary_mapping.provider else None
    )
    provider_name = (
        primary_mapping.provider.name if primary_mapping and primary_mapping.provider else None
    )
    provider_status = None
    if primary_provider_code:
        if provider_statuses and primary_provider_code in provider_statuses:
            provider_status = provider_statuses[primary_provider_code]
        elif primary_mapping and primary_mapping.provider:
            provider_status = primary_mapping.provider.status

    m = metrics or {}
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
        exchange=asset.exchange,
        instrument_type=asset.instrument_type,
        price_unit=asset.price_unit,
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
        last_data_update_at=m.get("last_data_update_at") or asset.last_data_update_at,
        primary_provider_code=primary_provider_code,
        provider_name=provider_name,
        provider_status=provider_status,
        latest_price=m.get("latest_price"),
        price_change_pct=m.get("price_change_pct"),
        open_price=m.get("open_price"),
        high_price=m.get("high_price"),
        low_price=m.get("low_price"),
        prev_close_price=m.get("prev_close_price"),
    )


def _sort_asset_items(items: list[AssetOut], sort_by: str) -> list[AssetOut]:
    mode = sort_by.lower()
    if mode == "alphabetical":
        return sorted(items, key=lambda x: x.symbol.lower())
    if mode == "name":
        return sorted(items, key=lambda x: (x.display_name.lower(), x.symbol.lower()))
    if mode == "gain":
        return sorted(
            items,
            key=lambda x: (
                x.price_change_pct is None,
                -(x.price_change_pct if x.price_change_pct is not None else Decimal("0")),
                x.symbol.lower(),
            ),
        )
    if mode == "loss":
        return sorted(
            items,
            key=lambda x: (
                x.price_change_pct is None,
                x.price_change_pct if x.price_change_pct is not None else Decimal("0"),
                x.symbol.lower(),
            ),
        )
    if mode == "recent":
        return sorted(
            items,
            key=lambda x: (
                x.last_data_update_at is None,
                -(x.last_data_update_at.timestamp() if x.last_data_update_at else 0.0),
                x.symbol.lower(),
            ),
        )
    return items


class AssetService:
    """Business logic for market categories, asset explorer, search, and watchlist."""

    def __init__(self, repository: MarketRepository) -> None:
        self.repository = repository

    def _provider_status_map(self) -> dict[str, str]:
        return {p.code: p.status for p in get_market_data_registry().list_statuses()}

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
        availability: str | None = None,
        favorite_user_id: int | None = None,
        search: str | None = None,
        sort_by: str = "default",
        page: int = 1,
        page_size: int = 100,
    ) -> AssetListResponse:
        if market_type and market_type.upper() not in {"LIVE", "OTC"}:
            raise ValidationException(
                "Invalid market_type filter. Expected 'LIVE' or 'OTC'."
            )
        if availability and availability.upper() not in VALID_AVAILABILITY_FILTERS:
            raise ValidationException(
                "Invalid availability filter. Expected ALL, AVAILABLE, or UNAVAILABLE."
            )
        if sort_by.lower() not in VALID_SORT_OPTIONS:
            raise ValidationException(
                "Invalid sort_by parameter. Expected default, alphabetical, name, gain, loss, or recent."
            )

        avail_filter = (
            availability.upper()
            if availability and availability.upper() != "ALL"
            else None
        )
        assets = self.repository.list_assets(
            category=category,
            market_type=market_type,
            provider=provider,
            status=status,
            availability=avail_filter,
            favorite_user_id=favorite_user_id,
            search=search,
        )

        metrics_by_id = self.repository.get_latest_market_metrics(assets)
        provider_statuses = self._provider_status_map()
        items = [
            _to_asset_out(a, metrics_by_id.get(a.id), provider_statuses)
            for a in assets
        ]
        items = _sort_asset_items(items, sort_by)

        total = len(items)
        safe_page_size = max(1, min(page_size, 250))
        total_pages = max(1, math.ceil(total / safe_page_size))
        safe_page = max(1, min(page, total_pages))
        start = (safe_page - 1) * safe_page_size
        paged_items = items[start : start + safe_page_size]

        return AssetListResponse(
            items=paged_items,
            total=total,
            page=safe_page,
            page_size=safe_page_size,
            total_pages=total_pages,
        )

    def get_asset_detail(self, asset_id: int) -> AssetDetailOut:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        asset = self.repository.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        metrics_by_id = self.repository.get_latest_market_metrics([asset])
        base = _to_asset_out(
            asset, metrics_by_id.get(asset.id), self._provider_status_map()
        )
        sessions = [MarketSessionOut.model_validate(s) for s in asset.sessions]
        return AssetDetailOut(**base.model_dump(), sessions=sessions)

    def get_market_status(self) -> MarketFeedStatusSummary:
        providers = get_market_data_registry().list_statuses()
        live_providers = [p for p in providers if p.market_type == "LIVE"]
        otc_providers = [p for p in providers if p.market_type == "OTC"]
        live_connected = [p for p in live_providers if p.connected]
        otc_connected = [p for p in otc_providers if p.connected]

        timestamps = [p.last_update_at for p in providers if p.last_update_at]
        last_updated = max(timestamps) if timestamps else None

        otc_available = len(otc_connected) > 0
        live_available = len(live_connected) > 0

        if not otc_available and live_available:
            msg = "LIVE feeds connected where authorized; OTC remains unavailable until an authorized OTC provider is configured."
        elif not otc_available and not live_available:
            msg = "External LIVE and OTC feeds are awaiting provider configuration. Catalog browsing remains available without fabricated pricing."
        else:
            msg = "Authorized LIVE and OTC market feeds are connected."

        return MarketFeedStatusSummary(
            live_available=live_available,
            otc_available=otc_available,
            live_providers_total=len(live_providers),
            live_providers_connected=len(live_connected),
            otc_providers_total=len(otc_providers),
            otc_providers_connected=len(otc_connected),
            message=msg,
            last_updated_at=last_updated,
            providers=providers,
        )

    def list_favorites(
        self, user_id: int, market_type: str | None = None
    ) -> list[int]:
        if market_type and market_type.upper() not in {"LIVE", "OTC"}:
            raise ValidationException(
                "Invalid market_type filter. Expected 'LIVE' or 'OTC'."
            )
        return self.repository.list_favorite_asset_ids(
            user_id, market_type=market_type
        )

    def list_favorite_items(
        self, user_id: int, market_type: str | None = None
    ) -> list[FavoriteAssetItemOut]:
        if market_type and market_type.upper() not in {"LIVE", "OTC"}:
            raise ValidationException(
                "Invalid market_type filter. Expected 'LIVE' or 'OTC'."
            )
        rows = self.repository.list_favorite_items(user_id, market_type=market_type)
        assets = [r.asset for r in rows if r.asset is not None]
        metrics_by_id = self.repository.get_latest_market_metrics(assets)
        provider_statuses = self._provider_status_map()
        return [
            FavoriteAssetItemOut(
                asset_id=row.asset_id,
                market_type="OTC" if row.market_type == "OTC" else "LIVE",
                sort_order=row.sort_order,
                created_at=row.created_at,
                asset=_to_asset_out(
                    row.asset, metrics_by_id.get(row.asset_id), provider_statuses
                ),
            )
            for row in rows
            if row.asset is not None
        ]

    def add_favorite(
        self,
        user_id: int,
        asset_id: int,
        expected_market_type: str | None = None,
    ) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        asset = self.repository.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Asset with id={asset_id} was not found.")
        if expected_market_type and expected_market_type.upper() != asset.market_type:
            raise ValidationException(
                f"Instrument {asset.symbol} belongs to {asset.market_type}, not {expected_market_type.upper()}."
            )
        self.repository.add_favorite(user_id, asset_id, market_type=asset.market_type)
        return self.repository.list_favorite_asset_ids(user_id)

    def remove_favorite(self, user_id: int, asset_id: int) -> list[int]:
        if asset_id <= 0:
            raise ValidationException("Asset ID must be a positive integer.")
        self.repository.remove_favorite(user_id, asset_id)
        return self.repository.list_favorite_asset_ids(user_id)

    def reorder_favorites(
        self,
        user_id: int,
        asset_ids: list[int],
        market_type: str | None = None,
    ) -> list[FavoriteAssetItemOut]:
        if market_type and market_type.upper() not in {"LIVE", "OTC"}:
            raise ValidationException(
                "Invalid market_type filter. Expected 'LIVE' or 'OTC'."
            )
        self.repository.reorder_favorites(
            user_id, asset_ids, market_type=market_type
        )
        return self.list_favorite_items(user_id, market_type=market_type)
