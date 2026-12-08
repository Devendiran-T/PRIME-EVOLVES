"""FastAPI routes for PRD 12 Deposits & Payment Gateway (Sandbox Mode)."""

import json
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.modules.deposits.models import Deposit
from app.modules.deposits.schemas import (
    CreateDepositRequest,
    DepositDetailResponse,
    DepositHistoryResponse,
    DepositLimitsResponse,
    DepositResponse,
    DepositStatusResponse,
    PaymentMethodResponse,
    SandboxCompleteRequest,
    SandboxFundingWalletResponse,
    WebhookAckResponse,
)
from app.modules.deposits.service import (
    cancel_deposit,
    create_deposit,
    get_deposit_detail,
    get_deposit_limits,
    get_sandbox_wallet_summary,
    list_payment_methods,
    list_user_deposits,
)
from app.modules.payments.sandbox_provider import SandboxPaymentProvider
from app.modules.payments.webhook_handler import process_provider_webhook

deposits_router = APIRouter(prefix="/deposits", tags=["Deposits"])
payments_router = APIRouter(prefix="/payments", tags=["Payments"])


@deposits_router.get("/payment-methods", response_model=list[PaymentMethodResponse])
def get_deposit_payment_methods(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PaymentMethodResponse]:
    """List enabled deposit payment channels."""
    _ = current_user
    return list_payment_methods(db)


@deposits_router.get("/limits", response_model=DepositLimitsResponse)
def get_user_deposit_limits(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositLimitsResponse:
    """Return user's daily deposit caps, usage, and sandbox mode status."""
    return get_deposit_limits(db, current_user)


@deposits_router.get("/sandbox-wallet", response_model=SandboxFundingWalletResponse)
def get_user_sandbox_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SandboxFundingWalletResponse:
    """Return user's isolated Sandbox Funding Wallet balance (separate from DemoWallet)."""
    return get_sandbox_wallet_summary(db, current_user.id)


@deposits_router.post(
    "/create",
    response_model=DepositResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_deposit_session(
    payload: CreateDepositRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositResponse:
    """Create a deposit record and initiate a sandbox payment session."""
    return create_deposit(db, current_user, payload)


@deposits_router.get("/history", response_model=DepositHistoryResponse)
def get_deposit_history(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositHistoryResponse:
    """Return paginated deposit history for the authenticated user."""
    items, total = list_user_deposits(
        db, current_user.id, status_filter=status_filter, limit=limit, offset=offset
    )
    return DepositHistoryResponse(items=items, total=total)


@deposits_router.get("/{deposit_reference}", response_model=DepositDetailResponse)
def get_single_deposit(
    deposit_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositDetailResponse:
    """Return full details and status audit timeline for a deposit."""
    return get_deposit_detail(db, current_user.id, deposit_reference)


@deposits_router.get("/{deposit_reference}/status", response_model=DepositStatusResponse)
def poll_deposit_status(
    deposit_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositStatusResponse:
    """Poll current verification & credit status for a deposit."""
    detail = get_deposit_detail(db, current_user.id, deposit_reference)
    return DepositStatusResponse(
        deposit_reference=detail.deposit_reference,
        status=detail.status,
        is_credited=detail.is_credited,
        credited_amount=detail.credited_amount,
        settlement_currency=detail.settlement_currency,
        provider_transaction_id=detail.provider_transaction_id,
        failure_reason=detail.failure_reason,
        updated_at=detail.status_history[-1].created_at
        if detail.status_history
        else detail.created_at,
    )


@deposits_router.post("/{deposit_reference}/cancel", response_model=DepositResponse)
def cancel_pending_deposit_route(
    deposit_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepositResponse:
    """Cancel a pending sandbox deposit before payment completion."""
    return cancel_deposit(db, current_user.id, deposit_reference)


@payments_router.post("/webhooks/{provider_code}", response_model=WebhookAckResponse)
async def receive_payment_webhook(
    provider_code: str,
    request: Request,
    x_sandbox_signature: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> WebhookAckResponse:
    """Receive and cryptographically verify provider webhook callbacks."""
    raw_body = await request.body()
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON webhook body.",
        ) from exc

    return process_provider_webhook(
        db=db,
        provider_code=provider_code,
        raw_body=raw_body,
        signature_header=x_sandbox_signature,
        payload=payload,
    )


@payments_router.post("/sandbox/complete", response_model=WebhookAckResponse)
def trigger_sandbox_checkout_outcome(
    payload: SandboxCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WebhookAckResponse:
    """Simulate a sandbox provider callback internally via signed webhook verification."""
    settings = get_settings()
    if not settings.sandbox_payment_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sandbox simulation is disabled.",
        )

    dep = db.scalar(
        select(Deposit).where(
            Deposit.user_id == current_user.id,
            Deposit.deposit_reference == payload.deposit_reference,
        )
    )
    if not dep:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deposit not found.",
        )

    adapter = SandboxPaymentProvider()
    event_payload = {
        "event_id": f"evt_sbx_{secrets.token_hex(8)}",
        "event_type": f"PAYMENT_{payload.outcome}",
        "deposit_reference": dep.deposit_reference,
        "provider_transaction_id": f"sbx_tx_{secrets.token_hex(6)}",
        "status": payload.outcome,
        "amount": str(dep.requested_amount),
        "currency": dep.requested_currency,
        "failure_reason": (
            None
            if payload.outcome == "SUCCEEDED"
            else f"Sandbox checkout simulated {payload.outcome}"
        ),
    }
    raw_body = json.dumps(event_payload, separators=(",", ":")).encode("utf-8")
    signature = adapter.sign_payload(raw_body)
    return process_provider_webhook(
        db=db,
        provider_code="SANDBOX_PAY",
        raw_body=raw_body,
        signature_header=signature,
        payload=event_payload,
    )
