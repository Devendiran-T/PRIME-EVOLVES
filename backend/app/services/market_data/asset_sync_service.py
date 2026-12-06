"""Scheduled/on-demand asset catalog synchronization preserving historical IDs."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.core.logging import get_logger
from app.integrations.market_data.provider_registry import (
    MarketDataProviderRegistry,
    get_market_data_registry,
)
from app.integrations.market_data.symbol_mapper import normalize_symbol
from app.models.market import Asset, AssetCategory, MarketProvider, ProviderAsset
from app.schemas.market_data import AssetSyncResultOut

logger = get_logger(__name__)


class AssetSyncService:
    """Synchronizes provider-supported instruments into the dynamic asset catalog."""

    def __init__(
        self,
        db: Session,
        registry: MarketDataProviderRegistry | None = None,
    ) -> None:
        self.db = db
        self.registry = registry or get_market_data_registry()

    async def sync_provider(self, provider_code: str) -> AssetSyncResultOut:
        provider_model = self.db.scalar(
            select(MarketProvider).where(MarketProvider.code == provider_code)
        )
        if provider_model is None:
            raise NotFoundException(f"Provider '{provider_code}' not found in catalog.")

        adapter = self.registry.get(provider_code)
        if adapter is None:
            raise NotFoundException(f"Adapter '{provider_code}' is not registered.")

        specs = await adapter.get_supported_assets()
        added = 0
        updated = 0
        marked_unavailable = 0

        supported_symbols: set[str] = set()
        for spec in specs:
            if spec.market_type != provider_model.market_type and provider_model.market_type != "BOTH":
                continue

            norm_symbol = normalize_symbol(spec.symbol)
            supported_symbols.add(norm_symbol)

            category = self.db.scalar(
                select(AssetCategory).where(AssetCategory.code == spec.category_code.upper())
            )
            if category is None:
                continue

            asset = self.db.scalar(select(Asset).where(Asset.symbol == norm_symbol))
            if asset is None:
                asset = Asset(
                    symbol=norm_symbol,
                    display_name=spec.display_name,
                    category_id=category.id,
                    market_type=spec.market_type,
                    base_currency=spec.base_currency,
                    quote_currency=spec.quote_currency,
                    price_precision=spec.price_precision,
                    min_price_increment=Decimal("10") ** (-spec.price_precision),
                    is_tradable=True,
                    is_active=True,
                    status="ACTIVE",
                    supported_timeframes=spec.supported_timeframes,
                    supported_expiry_options=[60, 120, 300],
                )
                self.db.add(asset)
                self.db.flush()
                self.db.add(
                    ProviderAsset(
                        provider_id=provider_model.id,
                        asset_id=asset.id,
                        provider_symbol=spec.provider_symbol,
                        is_primary=True,
                        status="ACTIVE",
                    )
                )
                added += 1
            else:
                mapping = self.db.scalar(
                    select(ProviderAsset).where(
                        ProviderAsset.provider_id == provider_model.id,
                        ProviderAsset.asset_id == asset.id,
                    )
                )
                if mapping is None:
                    self.db.add(
                        ProviderAsset(
                            provider_id=provider_model.id,
                            asset_id=asset.id,
                            provider_symbol=spec.provider_symbol,
                            is_primary=True,
                            status="ACTIVE",
                        )
                    )
                elif mapping.provider_symbol != spec.provider_symbol:
                    mapping.provider_symbol = spec.provider_symbol
                    mapping.status = "ACTIVE"
                updated += 1

        # Mark previously mapped assets as UNAVAILABLE if provider no longer supports them
        # (never delete historical records).
        if specs:
            existing_mappings = list(
                self.db.scalars(
                    select(ProviderAsset).where(
                        ProviderAsset.provider_id == provider_model.id
                    )
                ).all()
            )
            for m in existing_mappings:
                asset = self.db.get(Asset, m.asset_id)
                if asset and asset.symbol not in supported_symbols:
                    asset.is_tradable = False
                    asset.status = "UNAVAILABLE"
                    m.status = "UNAVAILABLE"
                    marked_unavailable += 1

        self.db.commit()
        logger.info(
            "Synced provider %s: added=%d updated=%d unavailable=%d",
            provider_code,
            added,
            updated,
            marked_unavailable,
        )
        return AssetSyncResultOut(
            provider_code=provider_code,
            added=added,
            updated=updated,
            marked_unavailable=marked_unavailable,
        )
