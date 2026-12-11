"""Trade execution, open trades, trade history, and trading configuration endpoints."""

from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.trading import (
    AssetPayoutOut,
    AssetTradeConfigOut,
    CreateTradeRequest,
    DemoOrderHandoffOut,
    OrderPreviewOut,
    OrderPreviewRequest,
    TradeListResponse,
    TradeOut,
    TradingAccountOut,
    TradingClockOut,
    TradingConfigOut,
)
from app.services.trading.expiry_service import ExpiryService
from app.services.trading.order_config_service import OrderConfigurationService
from app.services.trading.settlement_service import MAX_SETTLEMENT_ATTEMPTS
from app.services.trading.trade_service import TradeService

router = APIRouter(prefix="/trades", tags=["Trades"])
trading_router = APIRouter(prefix="/trading", tags=["Trading Config"])


@router.post("", response_model=TradeOut, status_code=status.HTTP_201_CREATED)
async def create_trade(
    payload: CreateTradeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeOut:
    """Submit a fixed-expiry DEMO CALL or PUT trade."""
    return await TradeService(db).place_trade(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.post("/execute", response_model=TradeOut, status_code=status.HTTP_201_CREATED)
async def execute_trade(
    payload: CreateTradeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeOut:
    """Execute a validated trade request and return confirmed execution record."""
    return await TradeService(db).place_trade(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.get("", response_model=TradeListResponse)
def list_trades(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeListResponse:
    """List trades belonging to the authenticated user."""
    return TradeService(db).list_trades(current_user, limit=limit)


@router.get("/open", response_model=TradeListResponse)
def list_open_trades(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeListResponse:
    """List active/open trades for the authenticated user."""
    return TradeService(db).list_trades(
        current_user,
        statuses=["PENDING", "VALIDATING", "ACCEPTED", "OPEN", "EXPIRING", "SETTLING"],
        limit=limit,
    )


@router.get("/history", response_model=TradeListResponse)
def list_trade_history(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeListResponse:
    """List settled/terminal trades for the authenticated user."""
    return TradeService(db).list_trades(
        current_user,
        statuses=["WON", "LOST", "DRAW", "SETTLEMENT_REVIEW", "REJECTED", "CANCELLED"],
        limit=limit,
    )


@router.get("/{trade_id}", response_model=TradeOut)
def get_trade_detail(
    trade_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradeOut:
    """Retrieve details for a specific trade owned by the authenticated user."""
    return TradeService(db).get_trade_detail(current_user, trade_id)


@trading_router.get("/config", response_model=TradingConfigOut)
def get_trading_config() -> TradingConfigOut:
    """Return global trading mode and contract policy configuration."""
    settings = get_settings()
    return TradingConfigOut(
        demo_trading_enabled=True,
        real_trading_enabled=settings.real_trading_enabled,
        supported_expiries=[30, 60, 120, 180, 300, 600, 900, 1800],
        draw_policy="REFUND_STAKE",
        settlement_retry_limit=MAX_SETTLEMENT_ATTEMPTS,
    )


@trading_router.get("/account", response_model=TradingAccountOut)
def get_trading_account_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TradingAccountOut:
    """Return authenticated user's DEMO/REAL trading account status for the terminal."""
    return OrderConfigurationService(db).get_trading_account_summary(current_user)


@trading_router.get("/clock", response_model=TradingClockOut)
def get_trading_clock() -> TradingClockOut:
    """Return authoritative server UTC clock and active 1m clock-mode entry window."""
    now = datetime.now(timezone.utc)
    expiry_ts, window, _effective = ExpiryService.compute_clock_expiry(now)
    minute_start = now.replace(second=0, microsecond=0)
    next_window_at = (
        minute_start + timedelta(seconds=30)
        if window == "WINDOW_A"
        else minute_start + timedelta(minutes=1)
    )
    seconds_remaining = max(1, int((next_window_at - now).total_seconds()))
    return TradingClockOut(
        server_time=now,
        window="WINDOW_A" if window == "WINDOW_A" else "WINDOW_B",
        expiry_timestamp=expiry_ts,
        seconds_remaining_in_window=seconds_remaining,
        next_window_at=next_window_at,
    )


@trading_router.get("/assets/{asset_id}/config", response_model=AssetTradeConfigOut)
def get_asset_trade_config(
    asset_id: int,
    db: Session = Depends(get_db),
) -> AssetTradeConfigOut:
    """Return contract configuration and payout rules for a specific asset."""
    return OrderConfigurationService(db).get_asset_configuration(asset_id)


@trading_router.get("/assets/{asset_id}/configuration", response_model=AssetTradeConfigOut)
def get_asset_configuration(
    asset_id: int,
    db: Session = Depends(get_db),
) -> AssetTradeConfigOut:
    """PRD 08 alias for per-asset trading panel configuration."""
    return OrderConfigurationService(db).get_asset_configuration(asset_id)


@trading_router.get("/assets/{asset_id}/payout", response_model=AssetPayoutOut)
def get_asset_payout(
    asset_id: int,
    account_type: Literal["DEMO", "REAL"] = Query(default="DEMO"),
    expiry_seconds: int | None = Query(default=None, gt=0),
    market_mode: Literal["LIVE", "OTC"] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AssetPayoutOut:
    """Return authoritative payout configuration for an asset, market mode, and expiry."""
    return OrderConfigurationService(db).get_asset_payout(
        asset_id,
        account_type=account_type,
        expiry_seconds=expiry_seconds,
        market_mode=market_mode,
    )


@trading_router.post("/orders/preview", response_model=OrderPreviewOut)
async def preview_order(
    payload: OrderPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderPreviewOut:
    """Validate order parameters server-side and return an authoritative order preview."""
    return await OrderConfigurationService(db).preview_order(current_user, payload)


@trading_router.post(
    "/demo/orders",
    response_model=DemoOrderHandoffOut,
    status_code=status.HTTP_201_CREATED,
)
async def submit_demo_order(
    payload: CreateTradeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemoOrderHandoffOut:
    """Validate and hand off a configured DEMO order to the demo execution engine (PRD 09)."""
    return await OrderConfigurationService(db).handoff_demo_order(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )
