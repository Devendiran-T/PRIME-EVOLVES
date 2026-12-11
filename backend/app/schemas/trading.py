"""Pydantic schemas for trade execution, configuration, balances, and reconciliation."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.account import AccountOut


class CreateTradeRequest(BaseModel):
    """Fixed-expiry DEMO trade submission payload."""

    account_id: int = Field(gt=0)
    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"]
    direction: Literal["CALL", "PUT"]
    amount: Decimal = Field(gt=Decimal("0"))
    expiry_seconds: int = Field(gt=0)
    expiry_mode: Literal["DURATION", "CLOCK"] = "DURATION"
    client_request_timestamp: datetime | None = None
    idempotency_key: str = Field(min_length=8, max_length=128)


class TradeOut(BaseModel):
    """Standardized trade record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    public_trade_id: str
    user_id: int
    account_id: int
    asset_id: int
    asset_symbol: str | None = None
    asset_name: str | None = None
    asset_category: str | None = None
    provider_id: int
    account_type: str
    market_type: Literal["LIVE", "OTC"]
    direction: Literal["CALL", "PUT"]
    amount: Decimal
    currency: str
    payout_percentage: Decimal
    capital_percentage: Decimal | None = None
    potential_profit: Decimal | None = None
    expected_return: Decimal | None = None
    entry_price: Decimal
    entry_timestamp: datetime
    expiry_duration: int
    expiry_timestamp: datetime
    settlement_price: Decimal | None = None
    settlement_timestamp: datetime | None = None
    profit_loss: Decimal | None = None
    total_return: Decimal | None = None
    status: str
    result: str | None = None
    server_time: datetime | None = None
    created_at: datetime
    updated_at: datetime


class TradeListResponse(BaseModel):
    items: list[TradeOut]
    total: int
    limit: int | None = None
    offset: int | None = None


class DemoAccountDetailOut(BaseModel):
    account_id: int
    account_number: str
    account_type: Literal["DEMO"]
    currency: str
    status: str
    available_balance: Decimal
    reserved_balance: Decimal
    total_balance: Decimal
    open_trade_count: int
    completed_trade_count: int
    real_trading_enabled: bool = False
    created_at: datetime


class DemoLedgerEntryOut(BaseModel):
    id: int
    user_id: int
    account_id: int
    trade_id: int | None = None
    transaction_type: str
    display_type: str
    amount: Decimal
    balance_before: Decimal
    balance_after: Decimal
    reference_id: str
    description: str
    created_at: datetime


class DemoLedgerListOut(BaseModel):
    items: list[DemoLedgerEntryOut]
    total: int
    limit: int
    offset: int


class TradeSnapshotOut(BaseModel):
    id: int
    snapshot_type: str
    market_type: str
    price: Decimal
    provider_timestamp: datetime
    received_at: datetime


class TradeEventOut(BaseModel):
    id: int
    event_type: str
    previous_status: str | None = None
    new_status: str
    event_payload: dict[str, Any] | None = None
    created_at: datetime


class TradeDetailOut(TradeOut):
    provider_name: str | None = None
    snapshots: list[TradeSnapshotOut] = []
    events: list[TradeEventOut] = []
    ledger_entries: list[DemoLedgerEntryOut] = []


class TradeStatusOut(BaseModel):
    trade_id: int
    public_trade_id: str
    status: str
    result: str | None = None
    entry_price: Decimal
    settlement_price: Decimal | None = None
    entry_timestamp: datetime
    expiry_timestamp: datetime
    server_time: datetime
    remaining_seconds: int
    profit_loss: Decimal | None = None
    total_return: Decimal | None = None


class TradeTimelineOut(BaseModel):
    trade_id: int
    public_trade_id: str
    status: str
    events: list[TradeEventOut]
    snapshots: list[TradeSnapshotOut]


class AccountBalanceOut(BaseModel):
    account_id: int
    account_number: str
    account_type: Literal["DEMO", "REAL"]
    currency: str
    balance: Decimal
    real_trading_enabled: bool


class TradingConfigOut(BaseModel):
    demo_trading_enabled: bool
    real_trading_enabled: bool
    supported_expiries: list[int]
    suggested_amounts: list[int] = [100, 250, 500, 1000]
    quick_amounts: list[int] = [10, 25, 50, 100, 250, 500, 1000]
    default_amount: Decimal = Decimal("10.00")
    amount_precision: int = 2
    max_quote_age_seconds: int = 60
    draw_policy: str
    settlement_retry_limit: int
    payout_disclaimer: str = (
        "Potential profits and returns are illustrative estimates based on configured payout rates and are not guaranteed."
    )


class AssetTradeConfigOut(BaseModel):
    asset_id: int
    symbol: str
    display_name: str = ""
    category_code: str | None = None
    market_type: Literal["LIVE", "OTC"]
    is_tradable: bool
    status: str = "ACTIVE"
    supported_expiries: list[int]
    payout_percentage: Decimal | None = None
    payout_available: bool = False
    minimum_amount: Decimal
    maximum_amount: Decimal
    amount_precision: int = 2
    suggested_amounts: list[int] = [100, 250, 500, 1000]
    draw_policy: str
    payout_note: str = "Potential profit is calculated from configured payout and is not guaranteed."


class AssetPayoutOut(BaseModel):
    asset_id: int
    symbol: str
    market_mode: Literal["LIVE", "OTC"]
    account_type: Literal["DEMO", "REAL"]
    expiry_seconds: int | None = None
    payout_available: bool
    payout_percentage: Decimal | None = None
    draw_policy: str = "REFUND_STAKE"
    message: str
    disclaimer: str = (
        "Potential profits and returns depend on the configured contract payout and are not guaranteed."
    )


class TradingAccountOut(BaseModel):
    has_active_account: bool
    active_account: AccountOut | None = None
    demo_account: AccountOut | None = None
    real_account_enabled: bool
    real_trading_blocked_reason: str
    accounts: list[AccountOut]


class OrderPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    account_id: int | None = Field(default=None, gt=0)
    asset_id: int = Field(gt=0)
    market_mode: Literal["LIVE", "OTC"]
    direction: Literal["CALL", "PUT"]
    amount: Decimal
    expiry_seconds: int = Field(gt=0)
    expiry_mode: Literal["DURATION", "CLOCK"] = "DURATION"


class TradingClockOut(BaseModel):
    server_time: datetime
    window: Literal["WINDOW_A", "WINDOW_B"]
    expiry_timestamp: datetime
    seconds_remaining_in_window: int
    next_window_at: datetime


class OrderPreviewOut(BaseModel):
    valid: bool
    can_execute_demo: bool
    blocking_reason: str | None = None
    validation_errors: list[str]
    asset_id: int
    asset_symbol: str
    asset_name: str
    category_code: str | None = None
    market_mode: Literal["LIVE", "OTC"]
    account_id: int | None = None
    account_type: Literal["DEMO", "REAL"]
    currency: str
    available_balance: Decimal | None = None
    direction: Literal["CALL", "PUT"]
    amount: Decimal
    expiry_seconds: int
    reference_price: Decimal | None = None
    market_data_timestamp: datetime | None = None
    quote_status: str
    is_quote_fresh: bool
    payout_available: bool
    payout_percentage: Decimal | None = None
    potential_profit: Decimal | None = None
    potential_return: Decimal | None = None
    disclaimer: str


class DemoOrderHandoffOut(BaseModel):
    order_request_id: int
    idempotency_key: str
    status: str
    message: str
    trade: TradeOut


class ReconciliationReportOut(BaseModel):
    account_id: int
    account_type: str
    recorded_balance: Decimal
    ledger_calculated_balance: Decimal
    is_balanced: bool
    overdue_open_trades: int
