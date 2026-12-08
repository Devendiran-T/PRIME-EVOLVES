"""Core deposit lifecycle, catalog seeding, and atomic sandbox wallet crediting."""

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
from app.modules.deposits.models import (
    Deposit,
    DepositLedgerEntry,
    DepositStatusHistory,
    PaymentMethod,
    PaymentProvider,
    SandboxFundingWallet,
)
from app.modules.deposits.schemas import (
    CreateDepositRequest,
    DepositDetailResponse,
    DepositLimitsResponse,
    DepositResponse,
    DepositStatusHistoryItem,
    PaymentMethodResponse,
    SandboxFundingWalletResponse,
)
from app.modules.deposits.status_manager import transition_deposit_status
from app.modules.deposits.validators import (
    SUPPORTED_FX_RATES,
    compute_fee_and_credit,
    get_daily_deposit_usage,
    validate_deposit_request,
)
from app.modules.payments.provider_factory import get_payment_provider

DEFAULT_SANDBOX_METHODS = [
    {
        "method_code": "SANDBOX_CARD",
        "display_name": "Sandbox Card Checkout (Visa / Mastercard Test)",
        "method_type": "CARD",
        "supported_currencies": ["USD", "EUR", "GBP"],
        "min_amount": Decimal("10.00"),
        "max_amount": Decimal("10000.00"),
        "fee_type": "PERCENT",
        "fee_value": Decimal("0.0000"),
        "processing_time_label": "Instant (Sandbox)",
        "sort_order": 1,
    },
    {
        "method_code": "SANDBOX_BANK",
        "display_name": "Sandbox Bank Transfer (SEPA / ACH Test)",
        "method_type": "BANK_TRANSFER",
        "supported_currencies": ["USD", "EUR", "GBP"],
        "min_amount": Decimal("25.00"),
        "max_amount": Decimal("25000.00"),
        "fee_type": "FLAT",
        "fee_value": Decimal("0.0000"),
        "processing_time_label": "1–2 mins (Sandbox)",
        "sort_order": 2,
    },
    {
        "method_code": "SANDBOX_CRYPTO_USDT",
        "display_name": "Sandbox Crypto Gateway (USDT TRC-20 Test)",
        "method_type": "CRYPTO",
        "supported_currencies": ["USDT", "USD"],
        "min_amount": Decimal("15.00"),
        "max_amount": Decimal("50000.00"),
        "fee_type": "PERCENT",
        "fee_value": Decimal("0.5000"),
        "processing_time_label": "Instant Confirmation (Sandbox)",
        "sort_order": 3,
    },
    {
        "method_code": "SANDBOX_EWALLET",
        "display_name": "Sandbox Digital E-Wallet",
        "method_type": "EWALLET",
        "supported_currencies": ["USD", "EUR"],
        "min_amount": Decimal("10.00"),
        "max_amount": Decimal("5000.00"),
        "fee_type": "PERCENT",
        "fee_value": Decimal("1.0000"),
        "processing_time_label": "Instant (Sandbox)",
        "sort_order": 4,
    },
]


def ensure_sandbox_catalog(db: Session) -> PaymentProvider:
    """Idempotently ensure sandbox payment provider and methods exist."""
    provider = db.scalar(
        select(PaymentProvider).where(PaymentProvider.provider_code == "SANDBOX_PAY")
    )
    if not provider:
        provider = PaymentProvider(
            provider_code="SANDBOX_PAY",
            provider_name="Prime Evolves Sandbox Gateway",
            environment="SANDBOX",
            is_enabled=True,
            supports_deposits=True,
            supports_withdrawals=False,
            webhook_enabled=True,
            config_json={"mode": "SANDBOX_ONLY"},
        )
        db.add(provider)
        db.flush()

    existing_codes = set(
        db.scalars(
            select(PaymentMethod.method_code).where(
                PaymentMethod.provider_id == provider.id
            )
        ).all()
    )
    added = False
    for spec in DEFAULT_SANDBOX_METHODS:
        if spec["method_code"] not in existing_codes:
            db.add(
                PaymentMethod(
                    provider_id=provider.id,
                    method_code=spec["method_code"],
                    display_name=spec["display_name"],
                    method_type=spec["method_type"],
                    supported_currencies=spec["supported_currencies"],
                    min_amount=spec["min_amount"],
                    max_amount=spec["max_amount"],
                    fee_type=spec["fee_type"],
                    fee_value=spec["fee_value"],
                    processing_time_label=spec["processing_time_label"],
                    is_enabled=True,
                    sort_order=spec["sort_order"],
                )
            )
            added = True
    if added:
        db.commit()
    return provider


def get_or_create_sandbox_wallet(
    db: Session, user_id: int, currency: str = "USD"
) -> SandboxFundingWallet:
    """Fetch or create user's isolated SANDBOX funding wallet (never DemoWallet)."""
    norm_currency = currency.strip().upper()
    wallet = db.scalar(
        select(SandboxFundingWallet).where(
            SandboxFundingWallet.user_id == user_id,
            SandboxFundingWallet.currency == norm_currency,
        )
    )
    if wallet:
        return wallet

    wallet = SandboxFundingWallet(
        user_id=user_id,
        wallet_reference=f"SBX-WLT-{user_id}-{secrets.token_hex(3).upper()}",
        environment="SANDBOX",
        is_production=False,
        currency=norm_currency,
        available_balance=Decimal("0.00"),
        pending_balance=Decimal("0.00"),
        total_deposited=Decimal("0.00"),
    )
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    return wallet


def list_payment_methods(db: Session) -> list[PaymentMethodResponse]:
    """Return enabled payment methods scoped to allowed environment."""
    ensure_sandbox_catalog(db)
    settings = get_settings()
    stmt = (
        select(PaymentMethod)
        .join(PaymentProvider)
        .options(selectinload(PaymentMethod.provider))
        .where(PaymentMethod.is_enabled.is_(True), PaymentProvider.is_enabled.is_(True))
        .order_by(PaymentMethod.sort_order.asc(), PaymentMethod.id.asc())
    )
    if not settings.production_deposits_enabled:
        stmt = stmt.where(PaymentProvider.environment == "SANDBOX")

    methods = db.scalars(stmt).all()
    return [
        PaymentMethodResponse(
            id=m.id,
            method_code=m.method_code,
            display_name=m.display_name,
            method_type=m.method_type,
            provider_code=m.provider.provider_code,
            environment=m.provider.environment,
            supported_currencies=list(m.supported_currencies or []),
            min_amount=Decimal(m.min_amount),
            max_amount=Decimal(m.max_amount),
            fee_type=m.fee_type,
            fee_value=Decimal(m.fee_value),
            processing_time_label=m.processing_time_label,
            is_enabled=m.is_enabled,
        )
        for m in methods
    ]


def get_deposit_limits(db: Session, user: User) -> DepositLimitsResponse:
    """Return user's daily deposit limits, usage, KYC state, and sandbox flags."""
    settings = get_settings()
    daily_used, daily_count = get_daily_deposit_usage(db, user.id)
    kyc = db.scalar(
        select(KycSubmission)
        .where(KycSubmission.user_id == user.id)
        .order_by(KycSubmission.id.desc())
    )
    kyc_status = kyc.verification_status if kyc else "INCOMPLETE"
    remaining = max(Decimal("0.00"), settings.deposit_daily_limit - daily_used)
    return DepositLimitsResponse(
        environment="SANDBOX" if not settings.production_deposits_enabled else "PRODUCTION",
        production_deposits_enabled=settings.production_deposits_enabled,
        sandbox_payment_enabled=settings.sandbox_payment_enabled,
        kyc_status=kyc_status,
        daily_limit=settings.deposit_daily_limit,
        daily_used=daily_used,
        daily_remaining=remaining,
        daily_count_limit=settings.deposit_daily_count_limit,
        daily_count_used=daily_count,
        supported_settlement_currencies=["USD"],
    )


def _to_deposit_response(dep: Deposit) -> DepositResponse:
    return DepositResponse(
        id=dep.id,
        deposit_reference=dep.deposit_reference,
        payment_method_code=dep.payment_method.method_code,
        payment_method_name=dep.payment_method.display_name,
        provider_code=dep.provider.provider_code,
        environment=dep.environment,
        requested_amount=Decimal(dep.requested_amount),
        fee_amount=Decimal(dep.fee_amount),
        net_amount=Decimal(dep.net_amount),
        requested_currency=dep.requested_currency,
        settlement_currency=dep.settlement_currency,
        exchange_rate=Decimal(dep.exchange_rate),
        credited_amount=Decimal(dep.credited_amount),
        status=dep.status,
        is_credited=dep.is_credited,
        provider_session_id=dep.provider_session_id,
        provider_transaction_id=dep.provider_transaction_id,
        checkout_url=dep.checkout_url,
        failure_reason=dep.failure_reason,
        expires_at=dep.expires_at,
        confirmed_at=dep.confirmed_at,
        credited_at=dep.credited_at,
        created_at=dep.created_at,
    )


def create_deposit(
    db: Session, user: User, payload: CreateDepositRequest
) -> DepositResponse:
    """Validate and initiate a new deposit + sandbox checkout session."""
    ensure_sandbox_catalog(db)

    if payload.idempotency_key:
        existing = db.scalar(
            select(Deposit)
            .options(selectinload(Deposit.provider), selectinload(Deposit.payment_method))
            .where(
                Deposit.user_id == user.id,
                Deposit.idempotency_key == payload.idempotency_key,
            )
        )
        if existing:
            return _to_deposit_response(existing)

    method = db.scalar(
        select(PaymentMethod)
        .options(selectinload(PaymentMethod.provider))
        .where(PaymentMethod.method_code == payload.payment_method_code.strip().upper())
    )
    if not method:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment method not found.",
        )

    norm_currency = payload.currency.strip().upper()
    validate_deposit_request(
        db=db,
        user_id=user.id,
        method=method,
        amount=payload.amount,
        currency=norm_currency,
    )

    fee_amount, net_amount, exchange_rate, settlement_amount = compute_fee_and_credit(
        requested_amount=payload.amount,
        currency=norm_currency,
        method=method,
    )
    sandbox_wallet = get_or_create_sandbox_wallet(db, user.id, "USD")

    deposit_ref = f"DEP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
    deposit = Deposit(
        user_id=user.id,
        sandbox_wallet_id=sandbox_wallet.id,
        provider_id=method.provider.id,
        payment_method_id=method.id,
        deposit_reference=deposit_ref,
        idempotency_key=payload.idempotency_key,
        requested_amount=payload.amount.quantize(Decimal("0.01")),
        fee_amount=fee_amount,
        net_amount=net_amount,
        requested_currency=norm_currency,
        settlement_currency="USD",
        exchange_rate=exchange_rate,
        credited_amount=Decimal("0.00"),
        status="CREATED",
        environment=method.provider.environment,
        is_credited=False,
        metadata_json={"expected_settlement_amount": str(settlement_amount)},
    )
    db.add(deposit)
    db.flush()
    db.add(
        DepositStatusHistory(
            deposit_id=deposit.id,
            previous_status=None,
            new_status="CREATED",
            source="API_CREATE",
            notes=f"Created via {method.method_code}",
            created_at=datetime.now(timezone.utc),
        )
    )

    adapter = get_payment_provider(method.provider.provider_code)
    session_res = adapter.create_payment_session(
        deposit_reference=deposit_ref,
        amount=deposit.requested_amount,
        currency=norm_currency,
        method_code=method.method_code,
        return_url=payload.return_url,
    )
    deposit.provider_session_id = session_res.provider_session_id
    deposit.checkout_url = session_res.checkout_url
    deposit.expires_at = session_res.expires_at
    transition_deposit_status(
        db=db,
        deposit=deposit,
        new_status="PENDING_PAYMENT",
        source="GATEWAY_SESSION",
        notes=f"Session {session_res.provider_session_id} created",
    )

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="DEPOSIT_SESSION_CREATED",
            resource_type="deposit",
            resource_id=deposit_ref,
            details={
                "environment": deposit.environment,
                "amount": str(deposit.requested_amount),
                "currency": norm_currency,
                "method": method.method_code,
            },
        )
    )
    db.commit()
    db.refresh(deposit)
    return _to_deposit_response(deposit)


def credit_confirmed_deposit(
    *,
    db: Session,
    deposit: Deposit,
    source: str,
    provider_transaction_id: str | None,
) -> bool:
    """Atomically confirm and credit a deposit once into SandboxFundingWallet only."""
    if deposit.is_credited or deposit.status == "CREDITED":
        return False

    now = datetime.now(timezone.utc)
    if deposit.status == "PENDING_PAYMENT":
        deposit.provider_transaction_id = provider_transaction_id or deposit.provider_transaction_id
        deposit.confirmed_at = now
        transition_deposit_status(
            db=db,
            deposit=deposit,
            new_status="CONFIRMED",
            source=source,
            notes=f"Verified by {deposit.provider.provider_code}",
        )
        db.flush()

    if deposit.status != "CONFIRMED":
        return False

    # Atomic SQL guard prevents concurrent duplicate credits
    claim_stmt = (
        update(Deposit)
        .where(
            Deposit.id == deposit.id,
            Deposit.is_credited.is_(False),
            Deposit.status == "CONFIRMED",
        )
        .values(is_credited=True)
    )
    result = db.execute(claim_stmt)
    if result.rowcount != 1:
        db.rollback()
        return False

    wallet = get_or_create_sandbox_wallet(db, deposit.user_id, deposit.settlement_currency)
    settlement_amount = (
        Decimal(deposit.net_amount) * Decimal(deposit.exchange_rate)
    ).quantize(Decimal("0.01"))

    wallet.available_balance = (Decimal(wallet.available_balance) + settlement_amount).quantize(
        Decimal("0.01")
    )
    wallet.total_deposited = (Decimal(wallet.total_deposited) + settlement_amount).quantize(
        Decimal("0.01")
    )

    deposit.sandbox_wallet_id = wallet.id
    deposit.credited_amount = settlement_amount
    deposit.credited_at = now
    deposit.is_credited = True
    transition_deposit_status(
        db=db,
        deposit=deposit,
        new_status="CREDITED",
        source=source,
        notes=f"Credited {settlement_amount} {deposit.settlement_currency} to SandboxFundingWallet",
    )

    journal_ref = f"DEPJ-{secrets.token_hex(5).upper()}"
    db.add_all(
        [
            DepositLedgerEntry(
                journal_reference=journal_ref,
                deposit_id=deposit.id,
                sandbox_wallet_id=wallet.id,
                account_code="SANDBOX_GATEWAY_CLEARING",
                entry_side="DEBIT",
                amount=settlement_amount,
                currency=deposit.settlement_currency,
                created_at=now,
            ),
            DepositLedgerEntry(
                journal_reference=journal_ref,
                deposit_id=deposit.id,
                sandbox_wallet_id=wallet.id,
                account_code=f"USER_{deposit.user_id}_SANDBOX_FUNDING",
                entry_side="CREDIT",
                amount=settlement_amount,
                currency=deposit.settlement_currency,
                created_at=now,
            ),
        ]
    )
    db.add(
        AuditLog(
            actor_user_id=deposit.user_id,
            action="DEPOSIT_SANDBOX_CREDITED",
            resource_type="deposit",
            resource_id=deposit.deposit_reference,
            details={
                "credited_amount": str(settlement_amount),
                "currency": deposit.settlement_currency,
                "sandbox_wallet": wallet.wallet_reference,
                "journal_reference": journal_ref,
            },
        )
    )
    db.commit()
    return True


def list_user_deposits(
    db: Session,
    user_id: int,
    status_filter: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[DepositResponse], int]:
    """Return user's deposit history sorted newest first."""
    base = select(Deposit).where(Deposit.user_id == user_id)
    if status_filter:
        base = base.where(Deposit.status == status_filter.strip().upper())

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.options(
            selectinload(Deposit.provider),
            selectinload(Deposit.payment_method),
        )
        .order_by(desc(Deposit.created_at), desc(Deposit.id))
        .limit(limit)
        .offset(offset)
    ).all()
    return [_to_deposit_response(r) for r in rows], int(total)


def get_deposit_detail(
    db: Session, user_id: int, deposit_reference: str
) -> DepositDetailResponse:
    """Return single deposit details and immutable status timeline for owner."""
    dep = db.scalar(
        select(Deposit)
        .options(
            selectinload(Deposit.provider),
            selectinload(Deposit.payment_method),
            selectinload(Deposit.status_history),
        )
        .where(
            Deposit.user_id == user_id,
            Deposit.deposit_reference == deposit_reference,
        )
    )
    if not dep:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deposit not found.",
        )
    base = _to_deposit_response(dep)
    history = [
        DepositStatusHistoryItem(
            previous_status=h.previous_status,
            new_status=h.new_status,
            source=h.source,
            notes=h.notes,
            created_at=h.created_at,
        )
        for h in sorted(dep.status_history, key=lambda item: item.id)
    ]
    return DepositDetailResponse(**base.model_dump(), status_history=history)


def cancel_deposit(
    db: Session, user_id: int, deposit_reference: str
) -> DepositResponse:
    """Cancel an unpaid pending deposit safely."""
    dep = db.scalar(
        select(Deposit)
        .options(selectinload(Deposit.provider), selectinload(Deposit.payment_method))
        .where(
            Deposit.user_id == user_id,
            Deposit.deposit_reference == deposit_reference,
        )
    )
    if not dep:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deposit not found.",
        )
    if dep.status not in {"CREATED", "PENDING_PAYMENT"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel deposit in status {dep.status}.",
        )
    dep.failure_reason = "Cancelled by user"
    transition_deposit_status(
        db=db,
        deposit=dep,
        new_status="CANCELLED",
        source="USER_CANCEL",
        notes="User cancelled pending checkout session",
    )
    db.commit()
    db.refresh(dep)
    return _to_deposit_response(dep)


def get_sandbox_wallet_summary(db: Session, user_id: int) -> SandboxFundingWalletResponse:
    """Return user's isolated sandbox funding wallet summary."""
    wallet = get_or_create_sandbox_wallet(db, user_id, "USD")
    return SandboxFundingWalletResponse(
        wallet_reference=wallet.wallet_reference,
        environment=wallet.environment,
        is_production=wallet.is_production,
        currency=wallet.currency,
        available_balance=Decimal(wallet.available_balance),
        pending_balance=Decimal(wallet.pending_balance),
        total_deposited=Decimal(wallet.total_deposited),
    )
