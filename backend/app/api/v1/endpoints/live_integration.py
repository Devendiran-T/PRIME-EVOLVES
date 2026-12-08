"""PRD 10 Instruments, Live Market Data, Paper Orders, and Execution Status endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.user import User
from app.schemas.market_data import CandleListResponse, QuoteOut
from app.schemas.provider_integration import (
    AuthorizationSafeguardsOut,
    CreateInstrumentMappingRequest,
    InstrumentMappingOut,
    InstrumentSummaryOut,
    PaperOrderCreateRequest,
    PaperOrderListOut,
    PaperOrderOut,
)
from app.services.market_data.market_data_service import MarketDataService
from app.services.providers.provider_architecture_service import (
    OrderRoutingService,
    ProviderArchitectureService,
)

instruments_router = APIRouter(prefix="/instruments", tags=["Instruments & Mappings"])
live_router = APIRouter(prefix="/live", tags=["Live Market Data"])
paper_router = APIRouter(prefix="/paper", tags=["Paper Order Routing"])
execution_router = APIRouter(prefix="/execution", tags=["Execution Safeguards"])


@instruments_router.get("", response_model=list[InstrumentSummaryOut])
def list_instruments(
    market_mode: Literal["LIVE", "OTC"] | None = Query(default=None),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[InstrumentSummaryOut]:
    """List instruments with provider mappings separated by LIVE/OTC mode."""
    return ProviderArchitectureService(db).list_instruments(
        market_mode=market_mode, category=category
    )


@instruments_router.get("/{asset_id}", response_model=InstrumentSummaryOut)
def get_instrument_detail(
    asset_id: int,
    db: Session = Depends(get_db),
) -> InstrumentSummaryOut:
    """Return instrument details and active provider mappings."""
    return ProviderArchitectureService(db).get_instrument_detail(asset_id)


@instruments_router.get("/{asset_id}/providers", response_model=list[InstrumentMappingOut])
def list_instrument_providers(
    asset_id: int,
    db: Session = Depends(get_db),
) -> list[InstrumentMappingOut]:
    """List provider mappings for a specific instrument."""
    return ProviderArchitectureService(db).get_instrument_detail(asset_id).mappings


@instruments_router.post(
    "/{asset_id}/providers",
    response_model=InstrumentMappingOut,
    status_code=status.HTTP_201_CREATED,
)
def add_instrument_mapping(
    asset_id: int,
    payload: CreateInstrumentMappingRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> InstrumentMappingOut:
    """Admin-only instrument mapping with strict LIVE/OTC separation."""
    return ProviderArchitectureService(db).add_instrument_mapping(
        admin_user, asset_id, payload
    )


@live_router.get("/quotes/{asset_id}", response_model=QuoteOut)
async def get_live_quote(
    asset_id: int,
    db: Session = Depends(get_db),
) -> QuoteOut:
    """Retrieve normalized LIVE-only quote for an instrument."""
    return await MarketDataService(db).get_latest_quote(asset_id, market_type="LIVE")


@live_router.get("/candles/{asset_id}", response_model=CandleListResponse)
async def get_live_candles(
    asset_id: int,
    timeframe: str = Query(default="1m"),
    limit: int = Query(default=120, ge=1, le=500),
    db: Session = Depends(get_db),
) -> CandleListResponse:
    """Retrieve normalized LIVE-only OHLCV candles for an instrument."""
    return await MarketDataService(db).get_candles(
        asset_id, timeframe=timeframe, limit=limit, market_type="LIVE"
    )


@paper_router.post(
    "/orders",
    response_model=PaperOrderOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_paper_order(
    payload: PaperOrderCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaperOrderOut:
    """Route a non-monetary paper/sandbox order (production blocked)."""
    return await OrderRoutingService(db).route_paper_order(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@paper_router.get("/orders", response_model=PaperOrderListOut)
def list_paper_orders(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaperOrderListOut:
    """List paper/sandbox order requests belonging to the authenticated user."""
    return OrderRoutingService(db).list_paper_orders(current_user, limit=limit)


@paper_router.get("/orders/{order_id}", response_model=PaperOrderOut)
def get_paper_order_detail(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaperOrderOut:
    """Retrieve a specific paper order owned by the authenticated user."""
    return OrderRoutingService(db).get_paper_order(current_user, order_id)


@paper_router.post("/orders/{order_id}/cancel", response_model=PaperOrderOut)
async def cancel_paper_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaperOrderOut:
    """Cancel a paper/sandbox order in the sandbox adapter."""
    return await OrderRoutingService(db).cancel_paper_order(current_user, order_id)


@execution_router.get("/authorization", response_model=AuthorizationSafeguardsOut)
def get_execution_authorization(
    current_user: User = Depends(get_current_user),
) -> AuthorizationSafeguardsOut:
    """Return backend-enforced authorization safeguard flags."""
    return ProviderArchitectureService.get_authorization_safeguards()


@execution_router.post("/production/activate", response_model=AuthorizationSafeguardsOut)
def attempt_production_activation(
    _admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
) -> AuthorizationSafeguardsOut:
    """Enforce backend authorization safeguards (always blocks unapproved production)."""
    OrderRoutingService.assert_production_blocked()
    return ProviderArchitectureService.get_authorization_safeguards()


@execution_router.get("/{order_id}/status", response_model=PaperOrderOut)
def get_execution_order_status(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaperOrderOut:
    """Return normalized paper execution status and event timeline."""
    return OrderRoutingService(db).get_paper_order(current_user, order_id)
