"""Pydantic schemas for virtual DEMO wallet, ledger transactions, analytics, and statements."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


WalletTxStatus = Literal["COMPLETED", "PENDING", "FAILED", "REVERSED"]
WalletFilterScope = Literal[
    "ALL",
    "CREDITS",
    "DEBITS",
    "TRADE_ACTIVITY",
    "PROFIT",
    "LOSS",
]
StatementFormat = Literal["CSV", "PDF"]
AnalyticsRange = Literal["7d", "30d", "90d", "all"]


class DemoWalletOut(BaseModel):
    id: int
    user_id: int
    account_id: int
    account_number: str
    account_type: str = "DEMO"
    currency: str
    initial_balance: Decimal
    current_balance: Decimal
    available_balance: Decimal
    reserved_balance: Decimal
    total_profit: Decimal
    total_loss: Decimal
    net_pnl: Decimal
    status: str
    real_funding_enabled: bool = False
    created_at: datetime
    updated_at: datetime


class WalletBalanceOut(BaseModel):
    wallet_id: int
    account_id: int
    account_type: str = "DEMO"
    currency: str
    total_balance: Decimal
    available_balance: Decimal
    reserved_balance: Decimal
    total_profit: Decimal
    total_loss: Decimal
    net_pnl: Decimal
    real_funding_enabled: bool = False
    updated_at: datetime


class WalletSummaryOut(BaseModel):
    wallet: DemoWalletOut
    total_credits: Decimal
    total_debits: Decimal
    total_reserved: Decimal
    total_released: Decimal
    total_profit: Decimal
    total_loss: Decimal
    net_pnl: Decimal
    open_trades_count: int
    reset_count: int
    can_reset: bool
    reset_block_reason: str | None = None
    reconciled: bool
    reconciliation_delta: Decimal


class DemoResetRequest(BaseModel):
    reason: str = Field(
        default="User requested virtual demo balance reset",
        min_length=3,
        max_length=255,
    )
    confirm: bool = Field(default=True)


class DemoResetResponse(BaseModel):
    wallet: DemoWalletOut
    previous_balance: Decimal
    reset_balance: Decimal
    transaction_reference: str
    reset_at: datetime


class WalletTransactionOut(BaseModel):
    id: int
    wallet_id: int
    transaction_reference: str
    transaction_type: str
    amount: Decimal
    previous_balance: Decimal
    new_balance: Decimal
    status: str
    related_trade_id: int | None = None
    description: str
    metadata_json: dict[str, Any] | None = None
    created_at: datetime


class WalletTransactionListResponse(BaseModel):
    items: list[WalletTransactionOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class BalanceHistoryPoint(BaseModel):
    timestamp: datetime
    balance: Decimal
    available_balance: Decimal
    reserved_balance: Decimal
    transaction_type: str
    transaction_reference: str


class WalletAnalyticsOut(BaseModel):
    range: AnalyticsRange
    currency: str
    current_balance: Decimal
    available_balance: Decimal
    reserved_balance: Decimal
    total_credits: Decimal
    total_reserved_volume: Decimal
    total_profits: Decimal
    total_losses: Decimal
    net_pnl: Decimal
    transaction_count: int
    history: list[BalanceHistoryPoint]


class StatementPreviewOut(BaseModel):
    brand: str = "PRIME EVOLVES"
    notice: str = "VIRTUAL DEMO ACCOUNT — NOT REAL MONEY"
    account_reference: str
    account_type: str = "DEMO"
    currency: str
    generated_at: datetime
    opening_balance: Decimal
    closing_balance: Decimal
    total_profit: Decimal
    total_loss: Decimal
    net_pnl: Decimal
    transaction_count: int
    transactions: list[WalletTransactionOut]


class StatementExportRequest(BaseModel):
    format: StatementFormat = "PDF"
    date_from: datetime | None = None
    date_to: datetime | None = None
    tx_type: str | None = None
