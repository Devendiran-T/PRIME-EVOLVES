"""Payout provider webhook verification, deduplication, and atomic ledger settlement."""

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.deposits.models import PaymentProvider, SandboxFundingWallet
from app.modules.payouts.provider_factory import get_payout_provider
from app.modules.withdrawals.models import PayoutProviderEvent, Withdrawal
from app.modules.withdrawals.reservation_service import (
    finalize_reserved_withdrawal,
    release_reserved_withdrawal,
)
from app.modules.withdrawals.schemas import PayoutWebhookAckResponse
from app.modules.withdrawals.status_manager import (
    TERMINAL_WITHDRAWAL_STATUSES,
    notify_user,
    transition_withdrawal_status,
)


def process_payout_webhook(
    *,
    db: Session,
    provider_code: str,
    raw_body: bytes,
    signature_header: str | None,
    payload: dict[str, Any],
) -> PayoutWebhookAckResponse:
    """Verify HMAC signature, prevent replay, and finalize or release withdrawal reservation."""
    adapter = get_payout_provider(provider_code)
    provider = db.scalar(
        select(PaymentProvider).where(
            PaymentProvider.provider_code == adapter.provider_code
        )
    )
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout provider is not registered.",
        )

    if not adapter.verify_webhook_signature(
        raw_body=raw_body, signature_header=signature_header
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid payout webhook signature.",
        )

    try:
        parsed = adapter.process_payout_event(payload)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed payout webhook payload: {exc}",
        ) from exc

    now = datetime.now(timezone.utc)
    withdrawal = db.scalar(
        select(Withdrawal)
        .options(selectinload(Withdrawal.provider))
        .where(Withdrawal.withdrawal_reference == parsed.withdrawal_reference)
    )

    event_row = PayoutProviderEvent(
        provider_id=provider.id,
        provider_event_id=parsed.provider_event_id,
        withdrawal_id=withdrawal.id if withdrawal else None,
        event_type=parsed.event_type,
        signature_verified=True,
        processing_status="RECEIVED",
        payload_json=parsed.raw_payload,
        received_at=now,
    )
    db.add(event_row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return PayoutWebhookAckResponse(
            received=True,
            duplicate=True,
            withdrawal_reference=parsed.withdrawal_reference,
            message="Duplicate payout webhook event ignored idempotently.",
        )

    if not withdrawal:
        event_row.processing_status = "WITHDRAWAL_NOT_FOUND"
        event_row.processed_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referenced withdrawal does not exist.",
        )

    if withdrawal.status in TERMINAL_WITHDRAWAL_STATUSES:
        event_row.processing_status = f"ALREADY_{withdrawal.status}"
        event_row.processed_at = now
        db.commit()
        return PayoutWebhookAckResponse(
            received=True,
            duplicate=True,
            withdrawal_reference=withdrawal.withdrawal_reference,
            status=withdrawal.status,
            message="Withdrawal already finalized.",
        )

    wallet = db.scalar(
        select(SandboxFundingWallet).where(
            SandboxFundingWallet.id == withdrawal.wallet_id
        )
    )
    assert wallet is not None

    if parsed.status in {"COMPLETED", "SUCCEEDED"}:
        withdrawal.provider_payout_reference = (
            parsed.provider_payout_reference or withdrawal.provider_payout_reference
        )
        transition_withdrawal_status(
            db=db,
            withdrawal=withdrawal,
            new_status="COMPLETED",
            changed_by=provider.provider_code,
            reason="Sandbox payout verified and completed",
        )
        finalized = finalize_reserved_withdrawal(
            db=db, wallet=wallet, withdrawal=withdrawal
        )
        notify_user(
            db=db,
            user_id=withdrawal.user_id,
            title="Sandbox Withdrawal Completed",
            message=f"{withdrawal.withdrawal_reference} completed ({withdrawal.final_payout_amount} {withdrawal.currency}).",
            tone="emerald",
        )
        event_row.processing_status = "COMPLETED" if finalized else "ALREADY_FINALIZED"
        event_row.processed_at = datetime.now(timezone.utc)
        db.commit()
        return PayoutWebhookAckResponse(
            received=True,
            duplicate=not finalized,
            withdrawal_reference=withdrawal.withdrawal_reference,
            status=withdrawal.status,
            message="Sandbox payout completed and reservation finalized.",
        )

    target_status = "REJECTED" if parsed.status == "REJECTED" else "FAILED"
    reason = parsed.failure_reason or f"Sandbox payout {target_status.lower()}"
    if target_status == "REJECTED":
        withdrawal.review_reason = reason
    else:
        withdrawal.failure_reason = reason

    transition_withdrawal_status(
        db=db,
        withdrawal=withdrawal,
        new_status=target_status,
        changed_by=provider.provider_code,
        reason=reason,
    )
    released = release_reserved_withdrawal(
        db=db,
        wallet=wallet,
        withdrawal=withdrawal,
        reason=f"Compensating release: {reason}",
    )
    notify_user(
        db=db,
        user_id=withdrawal.user_id,
        title=f"Withdrawal {target_status.title()}",
        message=f"{withdrawal.withdrawal_reference} {target_status.lower()}: reserved funds restored.",
        tone="rose",
    )
    event_row.processing_status = target_status if released else "ALREADY_RELEASED"
    event_row.processed_at = datetime.now(timezone.utc)
    db.commit()
    return PayoutWebhookAckResponse(
        received=True,
        duplicate=False,
        withdrawal_reference=withdrawal.withdrawal_reference,
        status=withdrawal.status,
        message=f"Withdrawal marked {target_status}; reserved funds restored.",
    )
