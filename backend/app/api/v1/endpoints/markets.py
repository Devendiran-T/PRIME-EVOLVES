"""Market catalog, quotes, historical candles, status, and favorites API endpoints."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.integrations.market_data.base_provider import ProviderStatusSnapshot
from app.integrations.market_data.provider_registry import get_market_data_registry
from app.models.user import User
from app.repositories.market_repository import MarketRepository
from app.schemas.market import AssetCategoryOut, AssetDetailOut, AssetListResponse
from app.schemas.market_data import (
    AssetMarketStatusOut,
    AssetSyncResultOut,
    CandleListResponse,
    QuoteOut,
)
from app.services.assets.asset_service import AssetService
from app.services.market_data.asset_sync_service import AssetSyncService
from app.services.market_data.market_data_service import MarketDataService
from app.utils.sanitization import sanitize_search_query

router = APIRouter(prefix="/markets", tags=["Markets"])


def get_asset_service(db: Session = Depends(get_db)) -> AssetService:
    return AssetService(MarketRepository(db))


def get_market_data_service(db: Session = Depends(get_db)) -> MarketDataService:
    return MarketDataService(db)


@router.get("/categories", response_model=list[AssetCategoryOut])
def list_categories(
    service: AssetService = Depends(get_asset_service),
) -> list[AssetCategoryOut]:
    """List active asset categories."""
    return service.list_categories()


@router.get("/assets", response_model=AssetListResponse)
def list_assets(
    category: str | None = Query(default=None, description="Category code filter"),
    market_type: str | None = Query(default=None, description="LIVE or OTC"),
    provider: str | None = Query(default=None, description="Provider code filter"),
    status: str | None = Query(default=None, description="Asset status filter"),
    search: str | None = Query(default=None, description="Symbol or name search"),
    service: AssetService = Depends(get_asset_service),
) -> AssetListResponse:
    """List dynamic market instruments with optional filters."""
    return service.list_assets(
        category=sanitize_search_query(category, max_length=32),
        market_type=sanitize_search_query(market_type, max_length=16),
        provider=sanitize_search_query(provider, max_length=64),
        status=sanitize_search_query(status, max_length=32),
        search=sanitize_search_query(search, max_length=64),
    )


@router.get("/assets/{asset_id}", response_model=AssetDetailOut)
def get_asset_detail(
    asset_id: int,
    service: AssetService = Depends(get_asset_service),
) -> AssetDetailOut:
    """Retrieve detailed metadata and sessions for a single instrument."""
    return service.get_asset_detail(asset_id)


@router.get("/assets/{asset_id}/quote", response_model=QuoteOut)
async def get_asset_quote(
    asset_id: int,
    market_type: str | None = Query(default=None, description="Enforce LIVE or OTC"),
    service: MarketDataService = Depends(get_market_data_service),
) -> QuoteOut:
    """Retrieve latest validated quote for an instrument."""
    return await service.get_latest_quote(
        asset_id, market_type=sanitize_search_query(market_type, max_length=16)
    )


@router.get("/assets/{asset_id}/candles", response_model=CandleListResponse)
async def get_asset_candles(
    asset_id: int,
    timeframe: str = Query(default="1m", description="1m, 2m, 5m, 15m, 1h"),
    from_ts: datetime | None = Query(default=None, alias="from"),
    to_ts: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, ge=1, le=500),
    market_type: str | None = Query(default=None, description="Enforce LIVE or OTC"),
    service: MarketDataService = Depends(get_market_data_service),
) -> CandleListResponse:
    """Retrieve validated historical OHLCV candles for an instrument."""
    return await service.get_historical_candles(
        asset_id,
        timeframe=timeframe,
        from_ts=from_ts,
        to_ts=to_ts,
        limit=limit,
        market_type=sanitize_search_query(market_type, max_length=16),
    )


@router.get("/assets/{asset_id}/status", response_model=AssetMarketStatusOut)
def get_asset_market_status(
    asset_id: int,
    service: MarketDataService = Depends(get_market_data_service),
) -> AssetMarketStatusOut:
    """Retrieve market session and data quality status for an instrument."""
    return service.get_asset_status(asset_id)


@router.get("/providers/status", response_model=list[ProviderStatusSnapshot])
def get_market_providers_status() -> list[ProviderStatusSnapshot]:
    """Return runtime health status for market data provider adapters."""
    return get_market_data_registry().list_statuses()


@router.post("/sync/{provider_code}", response_model=AssetSyncResultOut)
async def sync_provider_catalog(
    provider_code: str,
    _admin: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AssetSyncResultOut:
    """Synchronize supported instruments from a configured provider adapter."""
    return await AssetSyncService(db).sync_provider(provider_code)


@router.get("/favorites", response_model=list[int])
def list_favorites(
    current_user: User = Depends(get_current_user),
    service: AssetService = Depends(get_asset_service),
) -> list[int]:
    """List favorite asset IDs for the authenticated user."""
    return service.list_favorites(current_user.id)


@router.post("/favorites/{asset_id}", response_model=list[int])
def add_favorite(
    asset_id: int,
    current_user: User = Depends(get_current_user),
    service: AssetService = Depends(get_asset_service),
) -> list[int]:
    """Add an asset to the authenticated user's favorites."""
    return service.add_favorite(current_user.id, asset_id)


@router.delete("/favorites/{asset_id}", response_model=list[int])
def remove_favorite(
    asset_id: int,
    current_user: User = Depends(get_current_user),
    service: AssetService = Depends(get_asset_service),
) -> list[int]:
    """Remove an asset from the authenticated user's favorites."""
    return service.remove_favorite(current_user.id, asset_id)
