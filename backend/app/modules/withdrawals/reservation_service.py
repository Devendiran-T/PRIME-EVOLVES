"""Atomic wallet fund reservation, finalization, and compensating release ledger."""

import secrets
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.modules.deposits.models import SandboxFundingWallet
from app.modules.withdrawals.models import Withdrawal, WithdrawalLedgerEntry


def reserve_withdrawal_funds(
    *,
    db: Session,
    wallet: SandboxFundingWallet,
    withdrawal: Withdrawal,
) -> None:
    """Atomically reserve requested_amount on SandboxFundingWallet and write ledger."""
    amount = Decimal(withdrawal.requested_amount).quantize(Decimal("0.01"))
    stmt = (
        update(SandboxFundingWallet)
        .where(
            SandboxFundingWallet.id == wallet.id,
            SandboxFundingWallet.available_balance >= amount,
        )
        .values(
            available_balance=SandboxFundingWallet.available_balance - amount,
            pending_balance=SandboxFundingWallet.pending_balance + amount,
        )
    )
    res = db.execute(stmt)
    if res.rowcount != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient eligible wallet balance for concurrent withdrawal.",
        )

    db.refresh(wallet)
    now = datetime.now(timezone.utc)
    journal_ref = f"WDRJ-{secrets.token_hex(5).upper()}"
    db.add_all(
        [
            WithdrawalLedgerEntry(
                journal_reference=journal_ref,
                withdrawal_id=withdrawal.id,
                wallet_id=wallet.id,
                entry_type="RESERVE",
                account_code=f"USER_{withdrawal.user_id}_SANDBOX_AVAILABLE",
                entry_side="DEBIT",
                amount=amount,
                currency=withdrawal.currency,
                notes=f"Reserved for {withdrawal.withdrawal_reference}",
                created_at=now,
            ),
            WithdrawalLedgerEntry(
                journal_reference=journal_ref,
                withdrawal_id=withdrawal.id,
                wallet_id=wallet.id,
                entry_type="RESERVE",
                account_code=f"USER_{withdrawal.user_id}_SANDBOX_RESERVED",
                entry_side="CREDIT",
                amount=amount,
                currency=withdrawal.currency,
                notes=f"Reserved for {withdrawal.withdrawal_reference}",
                created_at=now,
            ),
        ]
    )


def finalize_reserved_withdrawal(
    *,
    db: Session,
    wallet: SandboxFundingWallet,
    withdrawal: Withdrawal,
) -> bool:
    """Finalize reserved funds once payout is authoritatively confirmed."""
    claim = (
        update(Withdrawal)
        .where(
            Withdrawal.id == withdrawal.id,
            Withdrawal.reservation_state == "RESERVED",
        )
        .values(reservation_state="FINALIZED")
    )
    if db.execute(claim).rowcount != 1:
        return False

    amount = Decimal(withdrawal.requested_amount).quantize(Decimal("0.01"))
    db.execute(
        update(SandboxFundingWallet)
        .where(
            SandboxFundingWallet.id == wallet.id,
            SandboxFundingWallet.pending_balance >= amount,
        )
        .values(pending_balance=SandboxFundingWallet.pending_balance - amount)
    )
    db.refresh(wallet)
    db.refresh(withdrawal)

    now = datetime.now(timezone.utc)
    journal_ref = f"WDRF-{secrets.token_hex(5).upper()}"
    db.add_all(
        [
            WithdrawalLedgerEntry(
                journal_reference=journal_ref,
                withdrawal_id=withdrawal.id,
                wallet_id=wallet.id,
                entry_type="FINALIZE",
                account_code=f"USER_{withdrawal.user_id}_SANDBOX_RESERVED",
                entry_side="DEBIT",
                amount=amount,
                currency=withdrawal.currency,
                notes=f"Payout finalized {withdrawal.withdrawal_reference}",
                created_at=now,
            ),
            WithdrawalLedgerEntry(
                journal_reference=journal_ref,
                withdrawal_id=withdrawal.id,
                wallet_id=wallet.id,
                entry_type="FINALIZE",
                account_code="SANDBOX_PAYOUT_CLEARING",
                entry_side="CREDIT",
                amount=amount,
                currency=withdrawal.currency,
                notes=f"Payout finalized {withdrawal.withdrawal_reference}",
                created_at=now,
            ),
        ]
    )
    return True


def release_reserved_withdrawal(
    *,
    db: Session,
    wallet: SandboxFundingWallet,
    withdrawal: Withdrawal,
    reason: str,
) -> bool:
    """Release reserved funds via compensating ledger entries (idempotent single-release)."""
    claim = (
        update(Withdrawal)
        .where(
            Withdrawal.id == withdrawal.id,
            Withdrawal.reservation_state == "RESERVED",
        )
        .values(reservation_state="RELEASED")
    )
    if db.execute(claim).rowcount != 1:
        return False

    amount = Decimal(withdrawal.requested_amount).quantize(Decimal("0.01"))
    db.execute(
        update(SandboxFundingWallet)
        .where(
            SandboxFundingWallet.id == wallet.id,
            SandboxFundingWallet.pending_balance >= amount,
        )
        .values(
            pending_balance=SandboxFundingWallet.pending_balance - amount,
            available_balance=SandboxFundingWallet.available_balance + amount,
        )
    )
    db.refresh(wallet)
    db.refresh(withdrawal)

    now = datetime.now(timezone.utc)
    journal_ref = f"WDRR-{secrets.token_hex(5).upper()}"
    db.add_all(
        [
            WithdrawalLedgerEntry(
                journal_reference=journal_ref,
                withdrawal_id=withdrawal.id,
                wallet_id=wallet.id,
                entry_type="COMPENSATING_RELEASE",
                account_code=f"USER_{withdrawal.user_id}_SANDBOX_RESERVED",
                entry_side="DEBIT",
                amount=amount,
                currency=withdrawal.currency,
                notes=reason[:250],
                created_at=now,
            ),
            WithdrawalLedgerEntry(
                journal_reference=journal_ref,
                withdrawal_id=withdrawal.id,
                wallet_id=wallet.id,
                entry_type="COMPENSATING_RELEASE",
                account_code=f"USER_{withdrawal.user_id}_SANDBOX_AVAILABLE",
                entry_side="CREDIT",
                amount=amount,
                currency=withdrawal.currency,
                notes=reason[:250],
                created_at=now,
            ),
        ]
    )
    return True
