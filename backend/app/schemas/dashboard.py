"""Schemas for the consolidated PRD 04 Dashboard APIs."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.schemas.kyc import UserNotificationOut
from app.schemas.market import AssetCategoryOut
from app.schemas.user import UserOut

AnalyticsPeriod = Literal["today", "7d", "30d", "all"]


class DashboardBalanceOut(BaseModel):
    account_id: int | None = None
    account_number: str | None = None
    account_type: Literal["DEMO", "REAL"] = "DEMO"
    currency: str = "USD"
    total_balance: Decimal = Decimal("0.00000000")
    available_balance: Decimal = Decimal("0.00000000")
    reserved_balance: Decimal = Decimal("0.00000000")
    is_virtual_funds: bool = True
    real_trading_enabled: bool = False


class DashboardMarketItemOut(BaseModel):
    id: int
    symbol: str
    display_name: str
    category_code: str
    category_name: str
    market_type: str
    status: str
    is_tradable: bool
    payout_percentage: Decimal | None = None
    latest_price: Decimal | None = None
    movement_pct: Decimal | None = None
    provider_code: str | None = None
    quote_timestamp: datetime | None = None


class DashboardMarketOverviewOut(BaseModel):
    categories: list[AssetCategoryOut]
    items: list[DashboardMarketItemOut]


class DashboardWatchlistReorderRequest(BaseModel):
    asset_ids: list[int]


class DashboardTradeItemOut(BaseModel):
    id: int
    public_trade_id: str
    asset_symbol: str
    market_type: str
    direction: str
    amount: Decimal
    currency: str
    entry_price: Decimal
    settlement_price: Decimal | None = None
    expiry_timestamp: datetime
    status: str
    result: str | None = None
    profit_loss: Decimal | None = None
    created_at: datetime


class DashboardTransactionItemOut(BaseModel):
    id: int
    transaction_reference: str
    transaction_type: str
    amount: Decimal
    currency: str
    status: str
    description: str
    created_at: datetime


class DashboardAlertOut(BaseModel):
    code: str
    title: str
    message: str
    severity: Literal["info", "warning", "danger", "success"]
    action_label: str
    action_route: str


class DashboardTrendPointOut(BaseModel):
    label: str
    cumulative_pnl: Decimal
    trade_pnl: Decimal
    timestamp: datetime


class DashboardAnalyticsOut(BaseModel):
    period: AnalyticsPeriod
    total_trades: int
    winning_trades: int
    losing_trades: int
    draw_trades: int
    win_rate: Decimal
    net_pnl: Decimal
    currency: str = "USD"
    trend_points: list[DashboardTrendPointOut] = []


class DashboardNotificationsSummaryOut(BaseModel):
    unread_count: int
    items: list[UserNotificationOut]


class DashboardOverviewOut(BaseModel):
    user: UserOut
    first_name: str
    balance: DashboardBalanceOut
    verification_alerts: list[DashboardAlertOut]
    market_overview: DashboardMarketOverviewOut
    watchlist: list[DashboardMarketItemOut]
    recent_trades: list[DashboardTradeItemOut]
    recent_transactions: list[DashboardTransactionItemOut]
    notifications: DashboardNotificationsSummaryOut
    analytics: DashboardAnalyticsOut
