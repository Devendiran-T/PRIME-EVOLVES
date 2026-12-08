"""PRD 11 schemas for double-entry ledger journals, currencies, and reconciliation."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CurrencyConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str
    symbol: str
    decimal_precision: int
    is_enabled: bool


class WalletOverviewItemOut(BaseModel):
    wallet_id: int | None = None
    account_id: int | None = None
    account_type: Literal["DEMO", "LIVE"]
    currency: str
    status: str
    available_balance: Decimal
    reserved_balance: Decimal
    total_balance: Decimal
    real_money_enabled: bool
    label: str
    notice: str


class WalletsOverviewOut(BaseModel):
    items: list[WalletOverviewItemOut]
    live_wallet_enabled: bool = False
    live_wallet_notice: str


class LedgerEntryDetailOut(BaseModel):
    id: int
    wallet_account_id: int
    account_code: str
    account_name: str
    debit_amount: Decimal
    credit_amount: Decimal
    currency_code: str
    created_at: datetime


class LedgerJournalOut(BaseModel):
    id: int
    journal_reference: str
    transaction_reference: str
    transaction_type: str
    wallet_id: int
    user_id: int
    description: str
    status: str
    created_at: datetime
    posted_at: datetime
    entries: list[LedgerEntryDetailOut] = []


class LedgerJournalListOut(BaseModel):
    items: list[LedgerJournalOut]
    total: int
    page: int
    page_size: int


class TransactionLedgerOut(BaseModel):
    transaction_id: int
    transaction_reference: str
    journal: LedgerJournalOut | None = None
    debit_entries: list[LedgerEntryDetailOut] = []
    credit_entries: list[LedgerEntryDetailOut] = []


class WalletReconciliationReportOut(BaseModel):
    wallet_id: int
    status: Literal["MATCHED", "MISMATCHED"]
    wallet_available: Decimal
    wallet_reserved: Decimal
    wallet_total: Decimal
    ledger_available: Decimal
    ledger_reserved: Decimal
    ledger_total: Decimal
    journal_total_debits: Decimal
    journal_total_credits: Decimal
    journals_balanced: bool
    delta: Decimal
    checked_at: datetime


class ReverseJournalRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=255)
