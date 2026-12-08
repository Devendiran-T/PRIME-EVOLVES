"""Webhook signature validation, idempotent deduplication, and deposit settlement."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.modules.deposits.models import Deposit, PaymentProvider, PaymentWebhookEvent
from app.modules.deposits.schemas import WebhookAckResponse
from app.modules.deposits.service import credit_confirmed_deposit
from app.modules.deposits.status_manager import TERMINAL_STATUSES, transition_deposit_status
from app.modules.payments.provider_factory import get_payment_provider


def process_provider_webhook(
    *,
    db: Session,
    provider_code: str,
    raw_body: bytes,
    signature_header: str | None,
    payload: dict[str, Any],
) -> WebhookAckResponse:
    """Verify cryptographic signature, enforce idempotency, and update deposit state."""
    adapter = get_payment_provider(provider_code)
    provider = db.scalar(
        select(PaymentProvider).where(
            PaymentProvider.provider_code == adapter.provider_code
        )
    )
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment provider is not registered.",
        )

    signature_ok = adapter.verify_webhook_signature(
        raw_body=raw_body, signature_header=signature_header
    )
    if not signature_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid payment webhook signature.",
        )

    try:
        parsed = adapter.parse_webhook_event(payload)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed webhook payload: {exc}",
        ) from exc

    now = datetime.now(timezone.utc)
    event_row = PaymentWebhookEvent(
        provider_id=provider.id,
        provider_event_id=parsed.provider_event_id,
        event_type=parsed.event_type,
        deposit_reference=parsed.deposit_reference,
        signature_valid=True,
        payload_json=parsed.raw_payload,
        processed=False,
        received_at=now,
    )
    db.add(event_row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return WebhookAckResponse(
            received=True,
            duplicate=True,
            deposit_reference=parsed.deposit_reference,
            message="Duplicate webhook event ignored idempotently.",
        )

    deposit = db.scalar(
        select(Deposit)
        .options(selectinload(Deposit.provider), selectinload(Deposit.payment_method))
        .where(Deposit.deposit_reference == parsed.deposit_reference)
    )
    if not deposit:
        event_row.processed = True
        event_row.processing_result = "DEPOSIT_NOT_FOUND"
        event_row.processed_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referenced deposit does not exist.",
        )

    if (
        parsed.amount.quantize(Decimal("0.01")) != Decimal(deposit.requested_amount)
        or parsed.currency != deposit.requested_currency
    ):
        event_row.processed = True
        event_row.processing_result = "AMOUNT_OR_CURRENCY_MISMATCH"
        event_row.error_message = "Webhook amount/currency mismatch with deposit"
        event_row.processed_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook amount or currency does not match deposit record.",
        )

    if deposit.status in TERMINAL_STATUSES:
        event_row.processed = True
        event_row.processing_result = f"ALREADY_{deposit.status}"
        event_row.processed_at = now
        db.commit()
        return WebhookAckResponse(
            received=True,
            duplicate=True,
            deposit_reference=deposit.deposit_reference,
            status=deposit.status,
            message="Deposit already finalized.",
        )

    if parsed.status in {"SUCCEEDED", "CONFIRMED", "COMPLETED"}:
        credited = credit_confirmed_deposit(
            db=db,
            deposit=deposit,
            source="WEBHOOK_VERIFIED",
            provider_transaction_id=parsed.provider_transaction_id,
        )
        event_row.processed = True
        event_row.processing_result = "CREDITED" if credited else "ALREADY_CREDITED"
        event_row.processed_at = datetime.now(timezone.utc)
        db.commit()
        return WebhookAckResponse(
            received=True,
            duplicate=not credited,
            deposit_reference=deposit.deposit_reference,
            status=deposit.status,
            message="Deposit verified and credited to sandbox wallet." if credited else "Already credited.",
        )

    target_status = (
        parsed.status if parsed.status in {"FAILED", "EXPIRED", "CANCELLED"} else "FAILED"
    )
    deposit.provider_transaction_id = parsed.provider_transaction_id or deposit.provider_transaction_id
    deposit.failure_reason = parsed.failure_reason or f"Gateway reported {target_status}"
    transition_deposit_status(
        db=db,
        deposit=deposit,
        new_status=target_status,
        source="WEBHOOK_VERIFIED",
        notes=deposit.failure_reason,
    )
    event_row.processed = True
    event_row.processing_result = target_status
    event_row.processed_at = datetime.now(timezone.utc)
    db.commit()
    return WebhookAckResponse(
        received=True,
        duplicate=False,
        deposit_reference=deposit.deposit_reference,
        status=deposit.status,
        message=f"Deposit marked {deposit.status}; zero funds credited.",
    )
