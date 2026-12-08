"""PRD 09 Demo Execution Engine endpoints: demo account, ledger, trades, status, timeline, and history."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.trading import (
    CreateTradeRequest,
    DemoAccountDetailOut,
    DemoLedgerListOut,
    TradeDetailOut,
    TradeListResponse,
    TradeOut,
    TradeStatusOut,
    TradeTimelineOut,
)
from app.services.trading.demo_execution_service import DemoExecutionService
from app.services.trading.trade_service import TradeService

router = APIRouter(prefix="/demo", tags=["Demo Execution Engine"])


class DemoAccountInitRequest(BaseModel):
    currency: str = Field(default="USD", min_length=3, max_length=8)


@router.get("/account", response_model=DemoAccountDetailOut)
def get_demo_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemoAccountDetailOut:
    """Return authenticated user's virtual demo account summary and balances."""
    return DemoExecutionService(db).get_demo_account_detail(current_user)


@router.post(
    "/account/initialize",
    response_model=DemoAccountDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def initialize_demo_account(
    request: Request,
    payload: DemoAccountInitRequest = DemoAccountInitRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemoAccountDetailOut:
    """Idempotently initialize or return the user's virtual DEMO account."""
    return DemoExecutionService(db).initialize_demo_account(
        current_user,
        currency=payload.currency,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/account/ledger", response_model=DemoLedgerListOut)
def get_demo_account_ledger(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemoLedgerListOut:
    """Return paginated immutable demo ledger records for the authenticated user."""
    return DemoExecutionService(db).list_demo_ledger(
        current_user, limit=limit, offset=offset
    )


@router.post("/trades", response_model=TradeOut, status_code=status.HTTP_201_CREATED)
async def execute_demo_trade(
    payload: CreateTradeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeOut:
    """Execute a validated simulated CALL or PUT trade on the user's DEMO account."""
    return await TradeService(db).place_trade(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/trades/open", response_model=TradeListResponse)
def list_demo_open_trades(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeListResponse:
    """List open/in-progress demo trades for the authenticated user."""
    return DemoExecutionService(db).query_demo_history(
        current_user, open_only=True, limit=limit, offset=offset
    )


@router.get("/trades/history", response_model=TradeListResponse)
@router.get("/history", response_model=TradeListResponse)
def list_demo_trade_history(
    status_filter: str | None = Query(default=None, alias="status"),
    market_mode: str | None = Query(default=None),
    category: str | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    search: str | None = Query(default=None, max_length=64),
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeListResponse:
    """List filterable, sortable, and paginated demo trade history."""
    return DemoExecutionService(db).query_demo_history(
        current_user,
        status_filter=status_filter,
        market_mode=market_mode,
        category_code=category,
        date_from=date_from,
        date_to=date_to,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )


@router.get("/trades/{trade_id}", response_model=TradeDetailOut)
@router.get("/history/{trade_id}", response_model=TradeDetailOut)
def get_demo_trade_detail(
    trade_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeDetailOut:
    """Return full execution details, snapshots, timeline events, and ledger references."""
    return DemoExecutionService(db).get_trade_detail_full(current_user, trade_id)


@router.get("/trades/{trade_id}/status", response_model=TradeStatusOut)
def get_demo_trade_status(
    trade_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeStatusOut:
    """Return authoritative server status and remaining expiry countdown seconds."""
    return DemoExecutionService(db).get_trade_status(current_user, trade_id)


@router.get("/trades/{trade_id}/timeline", response_model=TradeTimelineOut)
def get_demo_trade_timeline(
    trade_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeTimelineOut:
    """Return ordered execution state transitions and captured price snapshots."""
    return DemoExecutionService(db).get_trade_timeline(current_user, trade_id)
