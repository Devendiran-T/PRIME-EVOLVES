"""Core withdrawal services: payout catalog, encrypted destinations, and lifecycle."""

import secrets
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models.kyc import KycSubmission
from app.models.system import AuditLog
from app.models.user import User
from app.modules.deposits.models import PaymentProvider, SandboxFundingWallet
from app.modules.deposits.service import ensure_sandbox_catalog, get_or_create_sandbox_wallet
from app.modules.payouts.provider_factory import get_payout_provider
from app.modules.withdrawals.crypto import (
    decrypt_destination_payload,
    encrypt_destination_payload,
)
from app.modules.withdrawals.models import (
    PayoutDestination,
    PayoutMethod,
    Withdrawal,
    WithdrawalStatusHistory,
)
from app.modules.withdrawals.reservation_service import (
    release_reserved_withdrawal,
    reserve_withdrawal_funds,
)
from app.modules.withdrawals.schemas import (
    CalculateWithdrawalRequest,
    CalculateWithdrawalResponse,
    CreatePayoutDestinationRequest,
    CreateWithdrawalRequest,
    PayoutDestinationResponse,
    PayoutMethodResponse,
    WithdrawalDetailResponse,
    WithdrawalOverviewResponse,
    WithdrawalResponse,
    WithdrawalStatusHistoryItem,
)
from app.modules.withdrawals.status_manager import notify_user, transition_withdrawal_status
from app.modules.withdrawals.validators import (
    compute_withdrawal_fee,
    get_withdrawal_usage,
    validate_withdrawal_request,
)


def ensure_sandbox_payout_catalog(db: Session) -> PaymentProvider:
    """Idempotently seed SANDBOX_PAY payout methods."""
    provider = ensure_sandbox_catalog(db)
    adapter = get_payout_provider("SANDBOX_PAY")
    existing = set(
        db.scalars(
            select(PayoutMethod.method_code).where(
                PayoutMethod.provider_id == provider.id
            )
        ).all()
    )
    added = False
    for spec in adapter.get_supported_methods():
        if spec["method_code"] not in existing:
            db.add(
                PayoutMethod(
                    provider_id=provider.id,
                    method_name=spec["method_name"],
                    method_code=spec["method_code"],
                    category=spec["category"],
                    supported_currencies=spec["supported_currencies"],
                    minimum_amount=spec["minimum_amount"],
                    maximum_amount=spec["maximum_amount"],
                    fee_configuration=spec["fee_configuration"],
                    processing_time=spec["processing_time"],
                    verification_required=spec["verification_required"],
                    is_enabled=True,
                    sort_order=spec["sort_order"],
                )
            )
            added = True
    if added:
        db.commit()
    return provider


def list_payout_methods(db: Session) -> list[PayoutMethodResponse]:
    """Return enabled payout methods scoped to sandbox unless production enabled."""
    ensure_sandbox_payout_catalog(db)
    settings = get_settings()
    stmt = (
        select(PayoutMethod)
        .join(PaymentProvider)
        .options(selectinload(PayoutMethod.provider))
        .where(PayoutMethod.is_enabled.is_(True), PaymentProvider.is_enabled.is_(True))
        .order_by(PayoutMethod.sort_order.asc(), PayoutMethod.id.asc())
    )
    if not settings.production_withdrawals_enabled:
        stmt = stmt.where(PaymentProvider.environment == "SANDBOX")

    methods = db.scalars(stmt).all()
    return [
        PayoutMethodResponse(
            id=m.id,
            method_code=m.method_code,
            method_name=m.method_name,
            category=m.category,
            provider_code=m.provider.provider_code,
            environment=m.provider.environment,
            supported_currencies=list(m.supported_currencies or []),
            minimum_amount=Decimal(m.minimum_amount),
            maximum_amount=Decimal(m.maximum_amount),
            fee_configuration=dict(m.fee_configuration or {}),
            processing_time=m.processing_time,
            verification_required=m.verification_required,
            is_enabled=m.is_enabled,
        )
        for m in methods
    ]


def get_withdrawal_overview(db: Session, user: User) -> WithdrawalOverviewResponse:
    """Return eligible sandbox balance, reserved pending amount, and limits."""
    ensure_sandbox_payout_catalog(db)
    settings = get_settings()
    wallet = get_or_create_sandbox_wallet(db, user.id, "USD")
    day_used, _, month_used = get_withdrawal_usage(db, user.id)
    kyc = db.scalar(
        select(KycSubmission)
        .where(KycSubmission.user_id == user.id)
        .order_by(KycSubmission.id.desc())
    )
    kyc_status = kyc.verification_status if kyc else "INCOMPLETE"
    available = Decimal(wallet.available_balance)
    pending = Decimal(wallet.pending_balance)

    return WithdrawalOverviewResponse(
        environment="SANDBOX" if not settings.production_withdrawals_enabled else "PRODUCTION",
        production_withdrawals_enabled=settings.production_withdrawals_enabled,
        sandbox_payout_enabled=settings.sandbox_payout_enabled,
        wallet_reference=wallet.wallet_reference,
        currency=wallet.currency,
        available_balance=available,
        eligible_balance=available,
        pending_withdrawal_amount=pending,
        demo_balance_isolated=True,
        kyc_status=kyc_status,
        daily_limit=settings.withdrawal_daily_limit,
        daily_used=day_used,
        daily_remaining=max(Decimal("0.00"), settings.withdrawal_daily_limit - day_used),
        monthly_limit=settings.withdrawal_monthly_limit,
        monthly_used=month_used,
        monthly_remaining=max(Decimal("0.00"), settings.withdrawal_monthly_limit - month_used),
    )


def _to_destination_response(dest: PayoutDestination) -> PayoutDestinationResponse:
    return PayoutDestinationResponse(
        id=dest.id,
        method_id=dest.method_id,
        method_code=dest.method.method_code,
        method_name=dest.method.method_name,
        destination_type=dest.destination_type,
        account_holder_name=dest.account_holder_name,
        masked_destination=dest.masked_destination,
        currency=dest.currency,
        country=dest.country,
        verification_status=dest.verification_status,
        verification_reference=dest.verification_reference,
        verified_at=dest.verified_at,
        is_default=dest.is_default,
        is_active=dest.is_active,
        created_at=dest.created_at,
    )


def list_destinations(db: Session, user_id: int) -> list[PayoutDestinationResponse]:
    """List authenticated user's active payout destinations (masked)."""
    rows = db.scalars(
        select(PayoutDestination)
        .options(selectinload(PayoutDestination.method))
        .where(PayoutDestination.user_id == user_id, PayoutDestination.is_active.is_(True))
        .order_by(PayoutDestination.is_default.desc(), PayoutDestination.id.desc())
    ).all()
    return [_to_destination_response(r) for r in rows]


def add_destination(
    db: Session, user: User, payload: CreatePayoutDestinationRequest
) -> PayoutDestinationResponse:
    """Validate, encrypt at rest, mask, and store a payout destination."""
    ensure_sandbox_payout_catalog(db)
    method = db.scalar(
        select(PayoutMethod)
        .options(selectinload(PayoutMethod.provider))
        .where(PaymentProvider.is_enabled.is_(True))
        .join(PaymentProvider)
        .where(PayoutMethod.method_code == payload.method_code.strip().upper())
    )
    if not method or not method.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout method not found or disabled.",
        )

    norm_currency = payload.currency.strip().upper()
    if norm_currency not in [c.upper() for c in (method.supported_currencies or [])]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Currency {norm_currency} is not supported by {method.method_name}.",
        )

    adapter = get_payout_provider(method.provider.provider_code)
    try:
        dest_type, masked = adapter.validate_destination(
            category=method.category,
            details=payload.details,
            currency=norm_currency,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if payload.set_as_default:
        db.execute(
            update(PayoutDestination)
            .where(PayoutDestination.user_id == user.id)
            .values(is_default=False)
        )

    encrypted = encrypt_destination_payload(
        {
            "account_holder_name": payload.account_holder_name.strip(),
            "country": payload.country.strip(),
            "currency": norm_currency,
            "details": payload.details,
        }
    )

    dest = PayoutDestination(
        user_id=user.id,
        method_id=method.id,
        destination_type=dest_type,
        account_holder_name=payload.account_holder_name.strip(),
        encrypted_destination_data=encrypted,
        masked_destination=masked,
        currency=norm_currency,
        country=payload.country.strip().upper(),
        verification_status="UNVERIFIED",
        is_default=payload.set_as_default,
        is_active=True,
    )
    db.add(dest)
    db.flush()

    notify_user(
        db=db,
        user_id=user.id,
        title="New Payout Destination Added",
        message=f"Added {masked}. Complete sandbox verification before requesting payouts.",
        tone="gold",
    )
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="PAYOUT_DESTINATION_ADDED",
            resource_type="payout_destination",
            resource_id=str(dest.id),
            details={"masked": masked, "method": method.method_code},
        )
    )
    db.commit()
    db.refresh(dest)
    return _to_destination_response(dest)


def verify_destination(
    db: Session, user: User, destination_id: int, simulate_fail: bool = False
) -> PayoutDestinationResponse:
    """Run sandbox provider ownership verification on a user's destination."""
    dest = db.scalar(
        select(PayoutDestination)
        .options(selectinload(PayoutDestination.method).selectinload(PayoutMethod.provider))
        .where(
            PayoutDestination.id == destination_id,
            PayoutDestination.user_id == user.id,
            PayoutDestination.is_active.is_(True),
        )
    )
    if not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout destination not found.",
        )

    adapter = get_payout_provider(dest.method.provider.provider_code)
    decrypted = decrypt_destination_payload(dest.encrypted_destination_data)
    if simulate_fail:
        decrypted["simulate_fail"] = "true"

    result = adapter.verify_destination(
        destination_id=dest.id,
        masked_destination=dest.masked_destination,
        details=decrypted,
    )
    dest.verification_status = result.status
    dest.verification_reference = result.verification_reference
    if result.verified:
        dest.verified_at = datetime.now(timezone.utc)
        notify_user(
            db=db,
            user_id=user.id,
            title="Payout Destination Verified",
            message=f"{dest.masked_destination} is now verified for sandbox withdrawals.",
            tone="emerald",
        )
    else:
        notify_user(
            db=db,
            user_id=user.id,
            title="Payout Destination Verification Failed",
            message=result.reason or "Unable to verify destination.",
            tone="rose",
        )
    db.commit()
    db.refresh(dest)
    return _to_destination_response(dest)


def set_default_destination(
    db: Session, user_id: int, destination_id: int
) -> PayoutDestinationResponse:
    """Mark one owned active destination as default."""
    dest = db.scalar(
        select(PayoutDestination)
        .options(selectinload(PayoutDestination.method))
        .where(
            PayoutDestination.id == destination_id,
            PayoutDestination.user_id == user_id,
            PayoutDestination.is_active.is_(True),
        )
    )
    if not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout destination not found.",
        )
    db.execute(
        update(PayoutDestination)
        .where(PayoutDestination.user_id == user_id)
        .values(is_default=False)
    )
    dest.is_default = True
    db.commit()
    db.refresh(dest)
    return _to_destination_response(dest)


def delete_destination(db: Session, user_id: int, destination_id: int) -> None:
    """Soft-delete destination unless referenced by an active non-terminal withdrawal."""
    dest = db.scalar(
        select(PayoutDestination).where(
            PayoutDestination.id == destination_id,
            PayoutDestination.user_id == user_id,
            PayoutDestination.is_active.is_(True),
        )
    )
    if not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout destination not found.",
        )

    active_dep = db.scalar(
        select(Withdrawal.id).where(
            Withdrawal.payout_destination_id == dest.id,
            Withdrawal.status.in_(
                ["REQUESTED", "PENDING_VERIFICATION", "UNDER_REVIEW", "APPROVED", "PROCESSING", "ON_HOLD"]
            ),
        )
    )
    if active_dep:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove a payout destination with an active withdrawal.",
        )

    dest.is_active = False
    dest.is_default = False
    db.commit()


def calculate_withdrawal_preview(
    db: Session, payload: CalculateWithdrawalRequest
) -> CalculateWithdrawalResponse:
    """Compute fee, final payout, and limit check without creating a withdrawal."""
    ensure_sandbox_payout_catalog(db)
    method = db.scalar(
        select(PayoutMethod).where(
            PayoutMethod.method_code == payload.method_code.strip().upper()
        )
    )
    if not method or not method.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout method not found.",
        )

    fee, final_payout = compute_withdrawal_fee(amount=payload.amount, method=method)
    within = (
        Decimal(method.minimum_amount) <= payload.amount <= Decimal(method.maximum_amount)
    )
    msg = None
    if not within:
        msg = f"Amount must be between {method.minimum_amount} and {method.maximum_amount} {payload.currency.upper()}."

    return CalculateWithdrawalResponse(
        requested_amount=payload.amount.quantize(Decimal("0.01")),
        currency=payload.currency.strip().upper(),
        method_code=method.method_code,
        method_name=method.method_name,
        fee_amount=fee,
        final_payout_amount=final_payout,
        processing_time=method.processing_time,
        within_limits=within,
        validation_message=msg,
    )


def _to_withdrawal_response(w: Withdrawal) -> WithdrawalResponse:
    return WithdrawalResponse(
        id=w.id,
        withdrawal_reference=w.withdrawal_reference,
        method_code=w.method.method_code,
        method_name=w.method.method_name,
        provider_code=w.provider.provider_code,
        environment=w.environment,
        payout_destination_id=w.payout_destination_id,
        masked_destination=w.destination.masked_destination,
        requested_amount=Decimal(w.requested_amount),
        currency=w.currency,
        fee_amount=Decimal(w.fee_amount),
        final_payout_amount=Decimal(w.final_payout_amount),
        status=w.status,
        reservation_state=w.reservation_state,
        provider_payout_reference=w.provider_payout_reference,
        review_reason=w.review_reason,
        failure_reason=w.failure_reason,
        requested_at=w.requested_at,
        approved_at=w.approved_at,
        completed_at=w.completed_at,
        created_at=w.created_at,
    )


def create_withdrawal(
    db: Session, user: User, payload: CreateWithdrawalRequest
) -> WithdrawalResponse:
    """Validate, atomically reserve SandboxFundingWallet funds, and submit sandbox payout."""
    ensure_sandbox_payout_catalog(db)

    if payload.idempotency_key:
        existing = db.scalar(
            select(Withdrawal)
            .options(
                selectinload(Withdrawal.method),
                selectinload(Withdrawal.provider),
                selectinload(Withdrawal.destination),
            )
            .where(
                Withdrawal.user_id == user.id,
                Withdrawal.idempotency_key == payload.idempotency_key,
            )
        )
        if existing:
            return _to_withdrawal_response(existing)

    method = db.scalar(
        select(PayoutMethod)
        .options(selectinload(PayoutMethod.provider))
        .where(PayoutMethod.method_code == payload.method_code.strip().upper())
    )
    if not method:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout method not found.",
        )

    dest = db.scalar(
        select(PayoutDestination).where(
            PayoutDestination.id == payload.payout_destination_id,
            PayoutDestination.user_id == user.id,
            PayoutDestination.is_active.is_(True),
        )
    )
    if not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout destination not found.",
        )

    norm_currency = payload.currency.strip().upper()
    wallet = get_or_create_sandbox_wallet(db, user.id, "USD")

    validate_withdrawal_request(
        db=db,
        user_id=user.id,
        wallet=wallet,
        method=method,
        destination=dest,
        amount=payload.amount,
        currency=norm_currency,
    )

    fee_amount, final_payout = compute_withdrawal_fee(
        amount=payload.amount, method=method
    )
    now = datetime.now(timezone.utc)
    wdr_ref = f"WDR-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"

    withdrawal = Withdrawal(
        user_id=user.id,
        wallet_id=wallet.id,
        withdrawal_reference=wdr_ref,
        idempotency_key=payload.idempotency_key,
        payout_destination_id=dest.id,
        method_id=method.id,
        provider_id=method.provider.id,
        requested_amount=payload.amount.quantize(Decimal("0.01")),
        currency=norm_currency,
        fee_amount=fee_amount,
        final_payout_amount=final_payout,
        status="REQUESTED",
        environment=method.provider.environment,
        reservation_state="RESERVED",
        requested_at=now,
    )
    db.add(withdrawal)
    db.flush()

    db.add(
        WithdrawalStatusHistory(
            withdrawal_id=withdrawal.id,
            previous_status=None,
            new_status="REQUESTED",
            reason=f"Requested via {method.method_code}",
            changed_by=f"USER:{user.id}",
            created_at=now,
        )
    )

    # Atomic wallet reservation + double-entry reserve ledger
    reserve_withdrawal_funds(db=db, wallet=wallet, withdrawal=withdrawal)

    # Transition into UNDER_REVIEW -> APPROVED -> PROCESSING via sandbox provider
    adapter = get_payout_provider(method.provider.provider_code)
    transition_withdrawal_status(
        db=db,
        withdrawal=withdrawal,
        new_status="UNDER_REVIEW",
        changed_by="SYSTEM_RISK_ENGINE",
        reason="Sandbox automated eligibility and limit checks passed",
    )
    transition_withdrawal_status(
        db=db,
        withdrawal=withdrawal,
        new_status="APPROVED",
        changed_by="SANDBOX_AUTO_APPROVER",
        reason="Sandbox payout approved for gateway submission",
    )
    payout_res = adapter.create_payout(
        withdrawal_reference=wdr_ref,
        amount=final_payout,
        currency=norm_currency,
        masked_destination=dest.masked_destination,
    )
    withdrawal.provider_payout_reference = payout_res.provider_payout_reference
    transition_withdrawal_status(
        db=db,
        withdrawal=withdrawal,
        new_status="PROCESSING",
        changed_by=method.provider.provider_code,
        reason=f"Submitted payout {payout_res.provider_payout_reference}",
    )

    notify_user(
        db=db,
        user_id=user.id,
        title="Withdrawal Request Submitted",
        message=f"{wdr_ref} for {withdrawal.requested_amount} {norm_currency} is processing in Sandbox.",
        tone="gold",
    )
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="WITHDRAWAL_REQUEST_CREATED",
            resource_type="withdrawal",
            resource_id=wdr_ref,
            details={
                "amount": str(withdrawal.requested_amount),
                "fee": str(fee_amount),
                "final_payout": str(final_payout),
                "environment": withdrawal.environment,
            },
        )
    )
    db.commit()
    db.refresh(withdrawal)
    return _to_withdrawal_response(withdrawal)


def list_user_withdrawals(
    db: Session,
    user_id: int,
    status_filter: str | None = None,
    currency_filter: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[WithdrawalResponse], int]:
    """Return paginated withdrawal history for owner."""
    base = select(Withdrawal).where(Withdrawal.user_id == user_id)
    if status_filter:
        base = base.where(Withdrawal.status == status_filter.strip().upper())
    if currency_filter:
        base = base.where(Withdrawal.currency == currency_filter.strip().upper())

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.options(
            selectinload(Withdrawal.method),
            selectinload(Withdrawal.provider),
            selectinload(Withdrawal.destination),
        )
        .order_by(desc(Withdrawal.created_at), desc(Withdrawal.id))
        .limit(limit)
        .offset(offset)
    ).all()
    return [_to_withdrawal_response(r) for r in rows], int(total)


def get_withdrawal_detail(
    db: Session, user_id: int, withdrawal_reference: str
) -> WithdrawalDetailResponse:
    """Return single withdrawal details and immutable timeline for owner."""
    w = db.scalar(
        select(Withdrawal)
        .options(
            selectinload(Withdrawal.method),
            selectinload(Withdrawal.provider),
            selectinload(Withdrawal.destination),
            selectinload(Withdrawal.status_history),
        )
        .where(
            Withdrawal.user_id == user_id,
            Withdrawal.withdrawal_reference == withdrawal_reference,
        )
    )
    if not w:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Withdrawal not found.",
        )
    base = _to_withdrawal_response(w)
    history = [
        WithdrawalStatusHistoryItem(
            previous_status=h.previous_status,
            new_status=h.new_status,
            reason=h.reason,
            changed_by=h.changed_by,
            created_at=h.created_at,
        )
        for h in sorted(w.status_history, key=lambda item: item.id)
    ]
    return WithdrawalDetailResponse(**base.model_dump(), status_history=history)


def cancel_withdrawal(
    db: Session, user_id: int, withdrawal_reference: str
) -> WithdrawalResponse:
    """Cancel an eligible non-finalized withdrawal and release reserved funds."""
    w = db.scalar(
        select(Withdrawal)
        .options(
            selectinload(Withdrawal.method),
            selectinload(Withdrawal.provider),
            selectinload(Withdrawal.destination),
        )
        .where(
            Withdrawal.user_id == user_id,
            Withdrawal.withdrawal_reference == withdrawal_reference,
        )
    )
    if not w:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Withdrawal not found.",
        )
    if w.status not in {"REQUESTED", "PENDING_VERIFICATION", "UNDER_REVIEW", "APPROVED", "ON_HOLD"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel withdrawal in status {w.status}.",
        )

    wallet = db.scalar(
        select(SandboxFundingWallet).where(SandboxFundingWallet.id == w.wallet_id)
    )
    assert wallet is not None
    w.failure_reason = "Cancelled by user"
    transition_withdrawal_status(
        db=db,
        withdrawal=w,
        new_status="CANCELLED",
        changed_by=f"USER:{user_id}",
        reason="Cancelled by user before payout completion",
    )
    release_reserved_withdrawal(
        db=db,
        wallet=wallet,
        withdrawal=w,
        reason=f"Released reservation on cancel of {w.withdrawal_reference}",
    )
    notify_user(
        db=db,
        user_id=user_id,
        title="Withdrawal Cancelled",
        message=f"{w.withdrawal_reference} was cancelled and reserved funds were restored.",
        tone="amber",
    )
    db.commit()
    db.refresh(w)
    return _to_withdrawal_response(w)
