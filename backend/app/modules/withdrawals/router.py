"""FastAPI routes for PRD 13 Withdrawals & Payout Management (Sandbox Mode)."""

import json
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.modules.payouts.sandbox_provider import SandboxPayoutProvider
from app.modules.payouts.webhook_handler import process_payout_webhook
from app.modules.withdrawals.models import Withdrawal
from app.modules.withdrawals.schemas import (
    CalculateWithdrawalRequest,
    CalculateWithdrawalResponse,
    CreatePayoutDestinationRequest,
    CreateWithdrawalRequest,
    PayoutDestinationResponse,
    PayoutMethodResponse,
    PayoutWebhookAckResponse,
    SandboxPayoutSimulateRequest,
    VerifyDestinationRequest,
    WithdrawalDetailResponse,
    WithdrawalHistoryResponse,
    WithdrawalOverviewResponse,
    WithdrawalResponse,
)
from app.modules.withdrawals.service import (
    add_destination,
    calculate_withdrawal_preview,
    cancel_withdrawal,
    create_withdrawal,
    delete_destination,
    get_withdrawal_detail,
    get_withdrawal_overview,
    list_destinations,
    list_payout_methods,
    list_user_withdrawals,
    set_default_destination,
    verify_destination,
)

withdrawals_router = APIRouter(prefix="/withdrawals", tags=["Withdrawals"])
payouts_router = APIRouter(prefix="/payouts", tags=["Payouts"])


@withdrawals_router.get("/overview", response_model=WithdrawalOverviewResponse)
def get_overview_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WithdrawalOverviewResponse:
    """Return eligible sandbox balance, pending amount, and configured limits."""
    return get_withdrawal_overview(db, current_user)


@withdrawals_router.get("/methods", response_model=list[PayoutMethodResponse])
def get_methods_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PayoutMethodResponse]:
    """List enabled sandbox payout methods."""
    _ = current_user
    return list_payout_methods(db)


@withdrawals_router.get("/destinations", response_model=list[PayoutDestinationResponse])
def get_destinations_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PayoutDestinationResponse]:
    """List authenticated user's saved masked payout destinations."""
    return list_destinations(db, current_user.id)


@withdrawals_router.post(
    "/destinations",
    response_model=PayoutDestinationResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_destination_route(
    payload: CreatePayoutDestinationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PayoutDestinationResponse:
    """Add an encrypted and masked payout destination."""
    return add_destination(db, current_user, payload)


@withdrawals_router.post(
    "/destinations/{destination_id}/verify",
    response_model=PayoutDestinationResponse,
)
def verify_destination_route(
    destination_id: int,
    payload: VerifyDestinationRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PayoutDestinationResponse:
    """Verify payout destination ownership in sandbox mode."""
    return verify_destination(
        db,
        current_user,
        destination_id,
        simulate_fail=bool(payload.simulate_fail) if payload else False,
    )


@withdrawals_router.patch(
    "/destinations/{destination_id}/default",
    response_model=PayoutDestinationResponse,
)
def set_default_destination_route(
    destination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PayoutDestinationResponse:
    """Set default payout destination."""
    return set_default_destination(db, current_user.id, destination_id)


@withdrawals_router.delete(
    "/destinations/{destination_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_destination_route(
    destination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an unused payout destination."""
    delete_destination(db, current_user.id, destination_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@withdrawals_router.post("/calculate", response_model=CalculateWithdrawalResponse)
def calculate_withdrawal_route(
    payload: CalculateWithdrawalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalculateWithdrawalResponse:
    """Calculate fees and final payout amount."""
    _ = current_user
    return calculate_withdrawal_preview(db, payload)


@withdrawals_router.post(
    "/create",
    response_model=WithdrawalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_withdrawal_route(
    payload: CreateWithdrawalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WithdrawalResponse:
    """Create a withdrawal request and reserve sandbox funds atomically."""
    return create_withdrawal(db, current_user, payload)


@withdrawals_router.get("/history", response_model=WithdrawalHistoryResponse)
def get_withdrawal_history_route(
    status_filter: str | None = Query(default=None, alias="status"),
    currency: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WithdrawalHistoryResponse:
    """List paginated withdrawal history for authenticated user."""
    items, total = list_user_withdrawals(
        db,
        current_user.id,
        status_filter=status_filter,
        currency_filter=currency,
        limit=limit,
        offset=offset,
    )
    return WithdrawalHistoryResponse(items=items, total=total)


@withdrawals_router.get(
    "/{withdrawal_reference}",
    response_model=WithdrawalDetailResponse,
)
def get_withdrawal_detail_route(
    withdrawal_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WithdrawalDetailResponse:
    """Fetch withdrawal receipt details and status timeline."""
    return get_withdrawal_detail(db, current_user.id, withdrawal_reference)


@withdrawals_router.post(
    "/{withdrawal_reference}/cancel",
    response_model=WithdrawalResponse,
)
def cancel_withdrawal_route(
    withdrawal_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WithdrawalResponse:
    """Cancel an eligible unfinalized withdrawal and release reservation."""
    return cancel_withdrawal(db, current_user.id, withdrawal_reference)


@payouts_router.post("/webhooks/{provider_code}", response_model=PayoutWebhookAckResponse)
async def receive_payout_webhook(
    provider_code: str,
    request: Request,
    x_sandbox_signature: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> PayoutWebhookAckResponse:
    """Receive and cryptographically verify payout provider webhooks."""
    raw_body = await request.body()
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payout webhook body.",
        ) from exc

    return process_payout_webhook(
        db=db,
        provider_code=provider_code,
        raw_body=raw_body,
        signature_header=x_sandbox_signature,
        payload=payload,
    )


@payouts_router.post("/sandbox/simulate", response_model=PayoutWebhookAckResponse)
def simulate_sandbox_payout_outcome(
    payload: SandboxPayoutSimulateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PayoutWebhookAckResponse:
    """Simulate signed sandbox payout provider callback without leaking secrets."""
    settings = get_settings()
    if not settings.sandbox_payout_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sandbox payout simulation is disabled.",
        )

    w = db.scalar(
        select(Withdrawal).where(
            Withdrawal.user_id == current_user.id,
            Withdrawal.withdrawal_reference == payload.withdrawal_reference,
        )
    )
    if not w:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Withdrawal not found.",
        )

    adapter = SandboxPayoutProvider()
    event_payload = {
        "event_id": f"evt_po_{secrets.token_hex(8)}",
        "event_type": f"PAYOUT_{payload.outcome}",
        "withdrawal_reference": w.withdrawal_reference,
        "provider_payout_reference": w.provider_payout_reference or f"sbx_po_{secrets.token_hex(6)}",
        "status": payload.outcome,
        "amount": str(w.final_payout_amount),
        "currency": w.currency,
        "failure_reason": (
            None
            if payload.outcome == "COMPLETED"
            else f"Sandbox payout simulated {payload.outcome}"
        ),
    }
    raw_body = json.dumps(event_payload, separators=(",", ":")).encode("utf-8")
    signature = adapter.sign_payload(raw_body)
    return process_payout_webhook(
        db=db,
        provider_code="SANDBOX_PAY",
        raw_body=raw_body,
        signature_header=signature,
        payload=event_payload,
    )
