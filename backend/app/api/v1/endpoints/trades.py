"""Trade execution, open trades, trade history, and trading configuration endpoints."""

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.models.user import User
from app.repositories.market_repository import MarketRepository
from app.schemas.trading import (
    AssetTradeConfigOut,
    CreateTradeRequest,
    TradeListResponse,
    TradeOut,
    TradingConfigOut,
)
from app.services.trading.payout_service import PayoutService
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
        supported_expiries=[60, 120, 300],
        draw_policy="REFUND_STAKE",
        settlement_retry_limit=MAX_SETTLEMENT_ATTEMPTS,
    )


@trading_router.get("/assets/{asset_id}/config", response_model=AssetTradeConfigOut)
def get_asset_trade_config(
    asset_id: int,
    db: Session = Depends(get_db),
) -> AssetTradeConfigOut:
    """Return contract configuration and payout rules for a specific asset."""
    asset = MarketRepository(db).get_asset_by_id(asset_id)
    if asset is None:
        raise NotFoundException(f"Asset {asset_id} not found.")
    expiries = asset.supported_expiry_options or [60, 120, 300]
    payout_service = PayoutService(db)
    try:
        payout, min_amt, max_amt, draw_policy = payout_service.get_contract_rules(
            asset,
            market_type=asset.market_type,
            account_type="DEMO",
            expiry_duration=expiries[0],
        )
    except Exception:  # noqa: BLE001
        payout, min_amt, max_amt, draw_policy = (
            asset.payout_percentage,
            asset.min_trade_amount,
            asset.max_trade_amount,
            "REFUND_STAKE",
        )
    return AssetTradeConfigOut(
        asset_id=asset.id,
        symbol=asset.symbol,
        market_type="OTC" if asset.market_type == "OTC" else "LIVE",
        is_tradable=asset.is_tradable,
        supported_expiries=expiries,
        payout_percentage=payout,
        minimum_amount=min_amt,
        maximum_amount=max_amt,
        draw_policy=draw_policy,
    )
