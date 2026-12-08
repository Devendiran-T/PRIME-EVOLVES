"""Pydantic schemas for PRD 12 Deposit System and Payment Gateway."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


class PaymentMethodResponse(BaseModel):
    """Public metadata for an enabled payment method."""

    id: int
    method_code: str
    display_name: str
    method_type: str
    provider_code: str
    environment: str
    supported_currencies: list[str]
    min_amount: Decimal
    max_amount: Decimal
    fee_type: str
    fee_value: Decimal
    processing_time_label: str
    is_enabled: bool


class DepositLimitsResponse(BaseModel):
    """User deposit limits, compliance status, and environment mode flags."""

    environment: str
    production_deposits_enabled: bool
    sandbox_payment_enabled: bool
    kyc_status: str
    daily_limit: Decimal
    daily_used: Decimal
    daily_remaining: Decimal
    daily_count_limit: int
    daily_count_used: int
    supported_settlement_currencies: list[str]


class SandboxFundingWalletResponse(BaseModel):
    """Isolated sandbox funding wallet summary (strictly separate from DemoWallet)."""

    wallet_reference: str
    environment: str
    is_production: bool
    currency: str
    available_balance: Decimal
    pending_balance: Decimal
    total_deposited: Decimal


class CreateDepositRequest(BaseModel):
    """Request payload to create a deposit intent and provider session."""

    payment_method_code: str = Field(min_length=2, max_length=48)
    amount: Decimal = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=16)
    idempotency_key: str | None = Field(default=None, max_length=64)
    return_url: str | None = Field(default=None, max_length=300)


class DepositStatusHistoryItem(BaseModel):
    """Single immutable status transition entry."""

    previous_status: str | None
    new_status: str
    source: str
    notes: str | None
    created_at: datetime


class DepositResponse(BaseModel):
    """Deposit summary & detail response."""

    id: int
    deposit_reference: str
    payment_method_code: str
    payment_method_name: str
    provider_code: str
    environment: str
    requested_amount: Decimal
    fee_amount: Decimal
    net_amount: Decimal
    requested_currency: str
    settlement_currency: str
    exchange_rate: Decimal
    credited_amount: Decimal
    status: str
    is_credited: bool
    provider_session_id: str | None
    provider_transaction_id: str | None
    checkout_url: str | None
    failure_reason: str | None
    expires_at: datetime | None
    confirmed_at: datetime | None
    credited_at: datetime | None
    created_at: datetime


class DepositDetailResponse(DepositResponse):
    """Extended deposit details including audit status timeline."""

    status_history: list[DepositStatusHistoryItem] = []


class DepositStatusResponse(BaseModel):
    """Lightweight polling response for checkout status."""

    deposit_reference: str
    status: str
    is_credited: bool
    credited_amount: Decimal
    settlement_currency: str
    provider_transaction_id: str | None
    failure_reason: str | None
    updated_at: datetime


class DepositHistoryResponse(BaseModel):
    """Paginated deposit history list."""

    items: list[DepositResponse]
    total: int


class SandboxCompleteRequest(BaseModel):
    """Trigger sandbox gateway simulation for a pending deposit."""

    deposit_reference: str = Field(min_length=4, max_length=48)
    outcome: Literal["SUCCEEDED", "FAILED", "EXPIRED", "CANCELLED"] = "SUCCEEDED"


class WebhookAckResponse(BaseModel):
    """Webhook processing result."""

    received: bool
    duplicate: bool = False
    deposit_reference: str | None = None
    status: str | None = None
    message: str
    details: dict[str, Any] | None = None
