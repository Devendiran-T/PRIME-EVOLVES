"""FastAPI routes for PRD 15 History Center, Analytics, Search & Exports."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.modules.deposits.schemas import DepositHistoryResponse
from app.modules.deposits.service import list_user_deposits
from app.modules.history.export_service import (
    _to_export_response,
    create_export_job,
    get_export_job,
    render_export_bytes,
)
from app.modules.history.schemas import (
    CreateExportRequest,
    ExportJobResponse,
    GlobalSearchResponse,
    HistoryOverviewResponse,
    PaginatedActivityResponse,
    PaginatedTradesResponse,
    PaginatedWalletTxResponse,
    TradeDetailResponse,
    TradeHistoryItem,
    TradingPerformanceResponse,
)
from app.modules.history.service import (
    get_history_overview,
    get_trade_detail,
    get_trading_performance,
    global_history_search,
    list_account_activity,
    list_trade_history,
    list_wallet_transactions,
)
from app.modules.promotions.schemas import RewardHistoryResponse
from app.modules.promotions.service import list_user_rewards
from app.modules.withdrawals.schemas import WithdrawalHistoryResponse
from app.modules.withdrawals.service import list_user_withdrawals

history_router = APIRouter(prefix="/history", tags=["History"])


@history_router.get("/overview", response_model=HistoryOverviewResponse)
def get_overview_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HistoryOverviewResponse:
    """Return accurate summary metrics across trading, deposits, withdrawals, and rewards."""
    return get_history_overview(db, current_user.id)


@history_router.get("/activity", response_model=PaginatedActivityResponse)
def get_activity_route(
    activity_type: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedActivityResponse:
    """Return unified chronological activity feed for authenticated user."""
    items, total = list_account_activity(
        db, user_id=current_user.id, activity_type=activity_type, limit=limit, offset=offset
    )
    return PaginatedActivityResponse(items=items, total=total)


@history_router.get("/trades", response_model=PaginatedTradesResponse)
def get_trades_history_route(
    account_type: str | None = Query(default=None),
    market_type: str | None = Query(default=None),
    direction: str | None = Query(default=None),
    asset_class: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    outcome: str | None = Query(default=None),
    search: str | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedTradesResponse:
    """List user's trade history with LIVE/OTC, asset-class, direction, and date filters."""
    items, total = list_trade_history(
        db,
        user_id=current_user.id,
        account_type=account_type,
        market_type=market_type,
        direction=direction,
        asset_class=asset_class,
        status_filter=status_filter,
        outcome=outcome,
        search=search,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return PaginatedTradesResponse(items=items, total=total)


@history_router.get("/trades/open", response_model=list[TradeHistoryItem])
def get_open_trades_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TradeHistoryItem]:
    """List currently open/pending trades with server-computed remaining time."""
    items, _ = list_trade_history(
        db, user_id=current_user.id, open_only=True, limit=100, offset=0
    )
    return items


@history_router.get("/trades/{trade_id}", response_model=TradeDetailResponse)
def get_trade_detail_route(
    trade_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeDetailResponse:
    """Return full details and stored execution timeline for an owned trade."""
    return get_trade_detail(db, user_id=current_user.id, trade_identifier=trade_id)


@history_router.get("/performance", response_model=TradingPerformanceResponse)
def get_performance_route(
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradingPerformanceResponse:
    """Compute settled-trade analytics and LIVE vs OTC breakdown."""
    return get_trading_performance(
        db, user_id=current_user.id, date_from=date_from, date_to=date_to
    )


@history_router.get("/deposits", response_model=DepositHistoryResponse)
def get_deposits_history_route(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositHistoryResponse:
    """Read deposit history from PRD 12 service."""
    items, total = list_user_deposits(
        db, current_user.id, status_filter=status_filter, limit=limit, offset=offset
    )
    return DepositHistoryResponse(items=items, total=total)


@history_router.get("/withdrawals", response_model=WithdrawalHistoryResponse)
def get_withdrawals_history_route(
    status_filter: str | None = Query(default=None, alias="status"),
    currency: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WithdrawalHistoryResponse:
    """Read withdrawal history from PRD 13 service."""
    items, total = list_user_withdrawals(
        db,
        current_user.id,
        status_filter=status_filter,
        currency_filter=currency,
        limit=limit,
        offset=offset,
    )
    return WithdrawalHistoryResponse(items=items, total=total)


@history_router.get("/wallet-transactions", response_model=PaginatedWalletTxResponse)
def get_wallet_tx_route(
    tx_type: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedWalletTxResponse:
    """Read immutable wallet transaction records from PRD 11."""
    items, total = list_wallet_transactions(
        db, user_id=current_user.id, tx_type=tx_type, limit=limit, offset=offset
    )
    return PaginatedWalletTxResponse(items=items, total=total)


@history_router.get("/rewards", response_model=RewardHistoryResponse)
def get_rewards_history_route(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RewardHistoryResponse:
    """Read promotional rewards from PRD 14."""
    items, total = list_user_rewards(
        db, current_user.id, status_filter=status_filter, limit=limit, offset=offset
    )
    return RewardHistoryResponse(items=items, total=total)


@history_router.get("/search", response_model=GlobalSearchResponse)
def global_search_route(
    q: str = Query(min_length=1, max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GlobalSearchResponse:
    """Search across user's trades, deposits, withdrawals, wallet tx, and rewards."""
    hits = global_history_search(db, user_id=current_user.id, query=q, limit=limit)
    return GlobalSearchResponse(query=q, items=hits, total=len(hits))


@history_router.post(
    "/exports",
    response_model=ExportJobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_export_route(
    payload: CreateExportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExportJobResponse:
    """Create a server-side CSV/PDF export job for authenticated user."""
    return create_export_job(db, current_user, payload)


@history_router.get("/exports/{export_id}", response_model=ExportJobResponse)
def get_export_status_route(
    export_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExportJobResponse:
    """Check export job metadata and ownership."""
    job = get_export_job(db, current_user.id, export_id)
    return _to_export_response(job)


@history_router.get("/exports/{export_id}/download")
def download_export_route(
    export_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Stream generated CSV or branded PDF export for owner."""
    job = get_export_job(db, current_user.id, export_id)
    content, media_type, filename = render_export_bytes(db, current_user, job)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
