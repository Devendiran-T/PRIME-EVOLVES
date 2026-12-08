"""Decimal fee calculation and withdrawal eligibility/limit validators."""

from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.deposits.models import SandboxFundingWallet
from app.modules.withdrawals.models import PayoutDestination, PayoutMethod, Withdrawal


def compute_withdrawal_fee(
    *, amount: Decimal, method: PayoutMethod
) -> tuple[Decimal, Decimal]:
    """Compute fee_amount and final_payout_amount using strict Decimal arithmetic."""
    quant = Decimal("0.01")
    req = amount.quantize(quant, rounding=ROUND_HALF_UP)
    cfg = method.fee_configuration or {}
    fee_type = str(cfg.get("type") or "FLAT").upper()
    fee_val = Decimal(str(cfg.get("value") or "0"))

    if fee_type == "PERCENT":
        fee = (req * fee_val / Decimal("100")).quantize(quant, rounding=ROUND_HALF_UP)
    else:
        fee = fee_val.quantize(quant, rounding=ROUND_HALF_UP)

    final_payout = (req - fee).quantize(quant, rounding=ROUND_HALF_UP)
    if final_payout <= Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Withdrawal amount must exceed applicable processing fees.",
        )
    return fee, final_payout


def get_withdrawal_usage(
    db: Session, user_id: int
) -> tuple[Decimal, int, Decimal]:
    """Return (24h_amount, 24h_count, 30d_amount) excluding failed/rejected/cancelled/expired."""
    now = datetime.now(timezone.utc)
    day_since = now - timedelta(hours=24)
    month_since = now - timedelta(days=30)
    excluded = ["FAILED", "REJECTED", "CANCELLED", "EXPIRED"]

    day_amount, day_count = db.execute(
        select(
            func.coalesce(func.sum(Withdrawal.requested_amount), 0),
            func.count(Withdrawal.id),
        ).where(
            Withdrawal.user_id == user_id,
            Withdrawal.requested_at >= day_since,
            Withdrawal.status.notin_(excluded),
        )
    ).one()

    month_amount = db.scalar(
        select(func.coalesce(func.sum(Withdrawal.requested_amount), 0)).where(
            Withdrawal.user_id == user_id,
            Withdrawal.requested_at >= month_since,
            Withdrawal.status.notin_(excluded),
        )
    )

    return (
        Decimal(str(day_amount or 0)).quantize(Decimal("0.01")),
        int(day_count or 0),
        Decimal(str(month_amount or 0)).quantize(Decimal("0.01")),
    )


def validate_withdrawal_request(
    *,
    db: Session,
    user_id: int,
    wallet: SandboxFundingWallet,
    method: PayoutMethod,
    destination: PayoutDestination,
    amount: Decimal,
    currency: str,
) -> None:
    """Enforce method, destination verification, balance, currency, and velocity caps."""
    settings = get_settings()
    if (
        method.provider.environment != "SANDBOX"
        and not settings.production_withdrawals_enabled
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Production withdrawals are disabled. Sandbox mode only.",
        )

    if not method.is_enabled or not method.provider.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected payout method is currently disabled.",
        )

    norm_currency = currency.strip().upper()
    if norm_currency not in [c.upper() for c in (method.supported_currencies or [])]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Currency {norm_currency} is not supported by {method.method_name}.",
        )

    if not destination.is_active or destination.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout destination not found.",
        )

    if destination.method_id != method.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected destination does not match the chosen payout method.",
        )

    if method.verification_required and destination.verification_status != "VERIFIED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payout destination must be verified before requesting a withdrawal.",
        )

    if amount < Decimal(method.minimum_amount):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Minimum withdrawal for {method.method_name} is {method.minimum_amount} {norm_currency}.",
        )

    if amount > Decimal(method.maximum_amount):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum withdrawal for {method.method_name} is {method.maximum_amount} {norm_currency}.",
        )

    if Decimal(wallet.available_balance) < amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient eligible wallet balance.",
        )

    day_used, day_count, month_used = get_withdrawal_usage(db, user_id)
    if day_count >= settings.withdrawal_daily_count_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily withdrawal frequency limit reached.",
        )
    if day_used + amount > settings.withdrawal_daily_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Withdrawal exceeds 24-hour limit ({settings.withdrawal_daily_limit} USD).",
        )
    if month_used + amount > settings.withdrawal_monthly_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Withdrawal exceeds 30-day limit ({settings.withdrawal_monthly_limit} USD).",
        )
