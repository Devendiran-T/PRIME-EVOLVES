"""Validation, fee calculation, FX conversion, and daily limit checks for deposits."""

from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.deposits.models import Deposit, PaymentMethod

SUPPORTED_FX_RATES: dict[str, Decimal] = {
    "USD": Decimal("1.000000"),
    "USDT": Decimal("1.000000"),
    "EUR": Decimal("1.080000"),
    "GBP": Decimal("1.260000"),
}


def compute_fee_and_credit(
    *,
    requested_amount: Decimal,
    currency: str,
    method: PaymentMethod,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Compute fee_amount, net_amount, exchange_rate, and settlement USD amount."""
    quant = Decimal("0.01")
    amount = requested_amount.quantize(quant, rounding=ROUND_HALF_UP)

    if method.fee_type == "FLAT":
        fee = Decimal(method.fee_value).quantize(quant, rounding=ROUND_HALF_UP)
    elif method.fee_type == "PERCENT":
        fee = (amount * Decimal(method.fee_value) / Decimal("100")).quantize(
            quant, rounding=ROUND_HALF_UP
        )
    else:
        fee = Decimal("0.00")

    net_amount = (amount - fee).quantize(quant, rounding=ROUND_HALF_UP)
    if net_amount <= Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deposit amount must exceed applicable processing fees.",
        )

    rate = SUPPORTED_FX_RATES.get(currency.upper(), Decimal("1.000000"))
    settlement_amount = (net_amount * rate).quantize(quant, rounding=ROUND_HALF_UP)
    return fee, net_amount, rate, settlement_amount


def get_daily_deposit_usage(db: Session, user_id: int) -> tuple[Decimal, int]:
    """Return user's 24-hour non-cancelled/non-failed deposit total and count."""
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    stmt = select(
        func.coalesce(func.sum(Deposit.requested_amount), 0),
        func.count(Deposit.id),
    ).where(
        Deposit.user_id == user_id,
        Deposit.created_at >= since,
        Deposit.status.notin_(["FAILED", "CANCELLED", "EXPIRED"]),
    )
    total_amount, total_count = db.execute(stmt).one()
    return Decimal(str(total_amount or 0)).quantize(Decimal("0.01")), int(total_count or 0)


def validate_deposit_request(
    *,
    db: Session,
    user_id: int,
    method: PaymentMethod,
    amount: Decimal,
    currency: str,
) -> None:
    """Validate method availability, currency, amount bounds, and velocity caps."""
    settings = get_settings()
    if method.provider.environment != "SANDBOX" and not settings.production_deposits_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Production deposits are disabled. Only Sandbox mode is permitted.",
        )

    if not method.is_enabled or not method.provider.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected payment method is currently unavailable.",
        )

    norm_currency = currency.strip().upper()
    supported = [c.upper() for c in (method.supported_currencies or [])]
    if norm_currency not in supported:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Currency {norm_currency} is not supported by {method.display_name}.",
        )

    if amount < Decimal(method.min_amount):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Minimum deposit for {method.display_name} is {method.min_amount} {norm_currency}.",
        )

    if amount > Decimal(method.max_amount):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum deposit for {method.display_name} is {method.max_amount} {norm_currency}.",
        )

    daily_used, daily_count = get_daily_deposit_usage(db, user_id)
    if daily_count >= settings.deposit_daily_count_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily deposit frequency limit reached.",
        )
    if daily_used + amount > settings.deposit_daily_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Deposit exceeds 24-hour cumulative limit ({settings.deposit_daily_limit} USD).",
        )
