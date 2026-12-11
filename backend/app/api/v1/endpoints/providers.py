"""Provider configuration, registry, health monitoring, and runtime status endpoints."""

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.exceptions import ProviderUnavailableException
from app.integrations.market_data.base_provider import (
    ProviderAssetSpec,
    StandardizedCandle,
    StandardizedQuote,
)
from app.integrations.market_data.provider_registry import get_market_data_registry
from app.integrations.providers.registry import get_provider_registry
from app.integrations.quotex.client_manager import get_quotex_connection_manager
from app.models.user import User
from app.repositories.provider_repository import ProviderRepository
from app.schemas.provider import ProviderOut, ProviderStatusOut
from app.schemas.provider_integration import (
    ProviderCreateRequest,
    ProviderHealthSummaryOut,
    ProviderRegistryDetailOut,
    ProviderUpdateRequest,
)
from app.services.providers.provider_architecture_service import (
    ProviderArchitectureService,
    get_quotex_execution_adapter,
)
from app.services.providers.provider_service import ProviderService

router = APIRouter(prefix="/providers", tags=["Providers"])


def get_provider_service(db: Session = Depends(get_db)) -> ProviderService:
    return ProviderService(ProviderRepository(db), get_provider_registry())


@router.get("", response_model=list[ProviderOut])
def list_providers(
    service: ProviderService = Depends(get_provider_service),
) -> list[ProviderOut]:
    """List configured market data providers (without credentials)."""
    return service.list_providers()


@router.get("/status", response_model=list[ProviderStatusOut])
def list_provider_statuses(
    service: ProviderService = Depends(get_provider_service),
) -> list[ProviderStatusOut]:
    """Return runtime health status for registered provider adapters."""
    return service.list_provider_statuses()


@router.get("/quotex/status")
async def get_quotex_status(
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Return non-sensitive Quotex connection and execution health status."""
    manager = get_quotex_connection_manager()
    health = await get_quotex_execution_adapter().health_check()
    return {
        **manager.get_status_summary(),
        "execution_health": health.model_dump(mode="json"),
    }


@router.post("/quotex/connect")
async def connect_quotex_demo(
    _admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
) -> dict[str, Any]:
    """Admin-only: establish or recover Quotex PRACTICE (DEMO) session."""
    manager = get_quotex_connection_manager()
    connected = await manager.connect()
    return {
        "connected": connected,
        **manager.get_status_summary(),
    }


@router.get("/quotex/account")
async def get_quotex_demo_account(
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Return Quotex PRACTICE (DEMO) account balance and status (read-only)."""
    return await get_quotex_execution_adapter().get_account_status()


@router.get("/quotex/assets", response_model=list[ProviderAssetSpec])
async def list_quotex_assets(
    market_type: Literal["LIVE", "OTC"] = Query(default="LIVE"),
    _current_user: User = Depends(get_current_user),
) -> list[ProviderAssetSpec]:
    """List Quotex instruments strictly filtered by LIVE or OTC market_type."""
    code = "quotex_otc" if market_type == "OTC" else "quotex_live"
    provider = get_market_data_registry().get(code, required_market_type=market_type)
    if provider is None:
        return []
    return await provider.get_supported_assets()


@router.get("/quotex/quote", response_model=StandardizedQuote)
async def get_quotex_quote(
    symbol: str = Query(..., min_length=2, max_length=32),
    market_type: Literal["LIVE", "OTC"] = Query(default="LIVE"),
    _current_user: User = Depends(get_current_user),
) -> StandardizedQuote:
    """Fetch a live Quotex quote with strict LIVE/OTC separation."""
    code = "quotex_otc" if market_type == "OTC" else "quotex_live"
    provider = get_market_data_registry().get(code, required_market_type=market_type)
    if provider is None:
        raise ProviderUnavailableException("Quotex market data provider is not available.")
    quote = await provider.get_quote(symbol)
    if quote is None:
        snap = provider.get_provider_status()
        raise ProviderUnavailableException(
            snap.error_message or f"Quote unavailable for {symbol} ({market_type})."
        )
    return quote


@router.get("/quotex/candles", response_model=list[StandardizedCandle])
async def get_quotex_candles(
    symbol: str = Query(..., min_length=2, max_length=32),
    market_type: Literal["LIVE", "OTC"] = Query(default="LIVE"),
    timeframe: str = Query(default="1m"),
    limit: int = Query(default=100, ge=1, le=500),
    _current_user: User = Depends(get_current_user),
) -> list[StandardizedCandle]:
    """Fetch historical OHLCV candles from Quotex with strict LIVE/OTC separation."""
    code = "quotex_otc" if market_type == "OTC" else "quotex_live"
    provider = get_market_data_registry().get(code, required_market_type=market_type)
    if provider is None:
        raise ProviderUnavailableException("Quotex market data provider is not available.")
    return await provider.get_historical_candles(symbol, timeframe, limit=limit)


@router.get("/quotex/history")
async def get_quotex_trade_history(
    page: int = Query(default=1, ge=1, le=50),
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Retrieve Quotex PRACTICE (DEMO) trade history."""
    items = await get_quotex_execution_adapter().get_trade_history(page_number=page)
    return {
        "account_mode": "PRACTICE",
        "page": page,
        "items": items,
        "total": len(items),
    }


@router.get("/{provider_id}", response_model=ProviderRegistryDetailOut)
def get_provider_detail(
    provider_id: int,
    db: Session = Depends(get_db),
) -> ProviderRegistryDetailOut:
    """Return provider configuration metadata (never exposes secrets)."""
    return ProviderArchitectureService(db).get_provider(provider_id)


@router.get("/{provider_id}/health", response_model=ProviderHealthSummaryOut)
async def get_provider_health(
    provider_id: int,
    record: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ProviderHealthSummaryOut:
    """Inspect separate market-data and execution health for a provider."""
    return await ProviderArchitectureService(db).inspect_provider_health(
        provider_id, record_log=record
    )


@router.post(
    "",
    response_model=ProviderRegistryDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def register_provider(
    payload: ProviderCreateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> ProviderRegistryDetailOut:
    """Admin-only provider registration."""
    return ProviderArchitectureService(db).register_provider(admin_user, payload)


@router.patch("/{provider_id}", response_model=ProviderRegistryDetailOut)
def update_provider(
    provider_id: int,
    payload: ProviderUpdateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> ProviderRegistryDetailOut:
    """Admin-only provider enable/disable and endpoint update."""
    return ProviderArchitectureService(db).update_provider(admin_user, provider_id, payload)
