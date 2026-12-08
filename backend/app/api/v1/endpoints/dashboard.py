"""Consolidated and module-specific authenticated Dashboard endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.dashboard import (
    AnalyticsPeriod,
    DashboardAnalyticsOut,
    DashboardBalanceOut,
    DashboardMarketItemOut,
    DashboardMarketOverviewOut,
    DashboardNotificationsSummaryOut,
    DashboardOverviewOut,
    DashboardTradeItemOut,
    DashboardTransactionItemOut,
    DashboardWatchlistReorderRequest,
)
from app.services.dashboard.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


@router.get("/overview", response_model=DashboardOverviewOut)
def get_dashboard_overview(
    period: AnalyticsPeriod = Query(default="30d"),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardOverviewOut:
    """Return consolidated authenticated dashboard overview."""
    return service.get_overview(current_user, period=period)


@router.get("/balance", response_model=DashboardBalanceOut)
def get_dashboard_balance(
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardBalanceOut:
    """Return authoritative account balance summary for current user."""
    return service.get_balance(current_user)


@router.get("/market-overview", response_model=DashboardMarketOverviewOut)
def get_dashboard_market_overview(
    limit: int = Query(default=12, ge=1, le=50),
    _current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardMarketOverviewOut:
    """Return categorized market overview with LIVE/OTC isolation."""
    return service.get_market_overview(limit=limit)


@router.get("/watchlist", response_model=list[DashboardMarketItemOut])
def get_dashboard_watchlist(
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> list[DashboardMarketItemOut]:
    """Return current user's ordered favorite instruments."""
    return service.get_watchlist(current_user)


@router.put("/watchlist/reorder", response_model=list[DashboardMarketItemOut])
def reorder_dashboard_watchlist(
    payload: DashboardWatchlistReorderRequest,
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> list[DashboardMarketItemOut]:
    """Persist new display order for the user's favorite assets."""
    return service.reorder_watchlist(current_user, payload.asset_ids)


@router.get("/recent-trades", response_model=list[DashboardTradeItemOut])
def get_dashboard_recent_trades(
    limit: int = Query(default=8, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> list[DashboardTradeItemOut]:
    """Return current user's recent demo trades."""
    return service.get_recent_trades(current_user, limit=limit)


@router.get("/transactions", response_model=list[DashboardTransactionItemOut])
def get_dashboard_transactions(
    limit: int = Query(default=8, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> list[DashboardTransactionItemOut]:
    """Return current user's recent wallet ledger transactions."""
    return service.get_recent_transactions(current_user, limit=limit)


@router.get("/notifications", response_model=DashboardNotificationsSummaryOut)
def get_dashboard_notifications(
    limit: int = Query(default=6, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardNotificationsSummaryOut:
    """Return current user's recent in-app notifications."""
    return service.get_notifications(current_user, limit=limit)


@router.get("/analytics", response_model=DashboardAnalyticsOut)
def get_dashboard_analytics(
    period: AnalyticsPeriod = Query(default="30d"),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardAnalyticsOut:
    """Return real trading statistics and P&L trend for the requested period."""
    return service.get_analytics(current_user, period=period)
