"""Pydantic schemas for PRD 15 History Center, Analytics, Search & Exports."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


class HistoryOverviewResponse(BaseModel):
    """Aggregate summary cards sourced from stored trade, deposit, and withdrawal tables."""

    total_trades: int
    open_trades: int
    completed_trades: int
    winning_trades: int
    losing_trades: int
    net_trading_result: Decimal
    total_deposits: Decimal
    total_withdrawals: Decimal
    total_rewards: Decimal
    currency: str = "USD"


class TradeHistoryItem(BaseModel):
    """Trade row enriched with asset class, symbol, and provider code."""

    id: int
    public_trade_id: str
    account_type: str
    asset_id: int
    asset_symbol: str
    asset_name: str
    asset_class: str
    market_type: str
    provider_code: str
    direction: str
    amount: Decimal
    currency: str
    payout_percentage: Decimal
    entry_price: Decimal
    exit_price: Decimal | None
    expiry_duration: int
    entry_timestamp: datetime
    expiry_timestamp: datetime
    settlement_timestamp: datetime | None
    remaining_seconds: int = 0
    profit_loss: Decimal | None
    total_return: Decimal | None
    status: str
    result: str | None
    created_at: datetime


class TradeEventTimelineItem(BaseModel):
    """Stored execution event on a trade."""

    event_type: str
    event_data: dict[str, Any] | None = None
    created_at: datetime


class TradeDetailResponse(TradeHistoryItem):
    """Full trade detail + execution timeline."""

    events: list[TradeEventTimelineItem] = []


class PaginatedTradesResponse(BaseModel):
    items: list[TradeHistoryItem]
    total: int


class DailyPerformancePoint(BaseModel):
    date: str
    trade_count: int
    winning_trades: int
    losing_trades: int
    net_pnl: Decimal


class GroupPerformanceItem(BaseModel):
    group: str
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: Decimal
    net_pnl: Decimal


class TradingPerformanceResponse(BaseModel):
    """Settled-trade performance analytics (excludes open/pending trades)."""

    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: Decimal
    total_invested: Decimal
    total_gross_payout: Decimal
    total_profit: Decimal
    total_loss: Decimal
    net_result: Decimal
    average_trade_amount: Decimal
    average_payout_rate: Decimal
    daily_activity: list[DailyPerformancePoint] = []
    by_asset_class: list[GroupPerformanceItem] = []
    live_vs_otc: list[GroupPerformanceItem] = []


class WalletTxHistoryItem(BaseModel):
    id: int
    transaction_reference: str
    transaction_type: str
    direction: str
    debit: Decimal
    credit: Decimal
    currency: str
    balance_after: Decimal
    description: str | None
    related_trade_id: int | None
    status: str
    created_at: datetime


class PaginatedWalletTxResponse(BaseModel):
    items: list[WalletTxHistoryItem]
    total: int


class ActivityTimelineItem(BaseModel):
    id: str
    module: str
    activity_type: str
    title: str
    description: str
    reference_id: str | None
    status: str
    timestamp: datetime


class PaginatedActivityResponse(BaseModel):
    items: list[ActivityTimelineItem]
    total: int


class GlobalSearchHit(BaseModel):
    module: str
    reference_id: str
    title: str
    subtitle: str
    status: str
    amount: Decimal | None = None
    currency: str | None = None
    timestamp: datetime


class GlobalSearchResponse(BaseModel):
    query: str
    items: list[GlobalSearchHit]
    total: int


class CreateExportRequest(BaseModel):
    export_type: Literal[
        "TRADES",
        "DEPOSITS",
        "WITHDRAWALS",
        "WALLET_TRANSACTIONS",
        "REWARDS",
        "ACTIVITY",
    ]
    file_format: Literal["CSV", "PDF"]
    date_from: datetime | None = None
    date_to: datetime | None = None
    status: str | None = None
    market_type: str | None = None
    account_type: str | None = None


class ExportJobResponse(BaseModel):
    job_reference: str
    export_type: str
    file_format: str
    job_status: str
    download_url: str
    expires_at: datetime
    created_at: datetime
