"""PRD 11 Wallet, Transactions, Double-Entry Ledger, Reconciliation & Currencies endpoints."""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.account import Account
from app.models.user import User
from app.models.wallet import (
    DemoWallet,
    DemoWalletTransaction,
    LedgerEntry,
    LedgerJournal,
    WalletAccount,
)
from app.schemas.ledger import (
    CurrencyConfigOut,
    LedgerEntryDetailOut,
    LedgerJournalListOut,
    LedgerJournalOut,
    ReverseJournalRequest,
    TransactionLedgerOut,
    WalletOverviewItemOut,
    WalletReconciliationReportOut,
    WalletsOverviewOut,
)
from app.schemas.wallet import (
    DemoWalletOut,
    WalletBalanceOut,
    WalletFilterScope,
    WalletSummaryOut,
    WalletTransactionListResponse,
    WalletTransactionOut,
)
from app.services.wallet.ledger_service import LedgerService
from app.services.wallet.wallet_reconciliation_service import WalletReconciliationService
from app.services.wallet.wallet_service import WalletService

router = APIRouter(tags=["Wallets & Ledger (PRD 11)"])


def _get_owned_wallet(db: Session, user: User, wallet_id: int) -> DemoWallet:
    wallet = db.get(DemoWallet, wallet_id)
    if wallet is None:
        raise NotFoundException("Wallet not found.")
    if wallet.user_id != user.id:
        raise ForbiddenException("You are not authorized to access this wallet.")
    return wallet


def _to_journal_out(db: Session, journal: LedgerJournal) -> LedgerJournalOut:
    entries = list(
        db.scalars(
            select(LedgerEntry)
            .where(LedgerEntry.journal_id == journal.id)
            .order_by(LedgerEntry.id.asc())
        ).all()
    )
    acct_map = {
        a.id: a
        for a in db.scalars(
            select(WalletAccount).where(WalletAccount.wallet_id == journal.wallet_id)
        ).all()
    }
    entry_outs = [
        LedgerEntryDetailOut(
            id=e.id,
            wallet_account_id=e.wallet_account_id,
            account_code=acct_map[e.wallet_account_id].account_code
            if e.wallet_account_id in acct_map
            else str(e.wallet_account_id),
            account_name=acct_map[e.wallet_account_id].account_name
            if e.wallet_account_id in acct_map
            else "Account",
            debit_amount=e.debit_amount,
            credit_amount=e.credit_amount,
            currency_code=e.currency_code,
            created_at=e.created_at,
        )
        for e in entries
    ]
    return LedgerJournalOut(
        id=journal.id,
        journal_reference=journal.journal_reference,
        transaction_reference=journal.transaction_reference,
        transaction_type=journal.transaction_type,
        wallet_id=journal.wallet_id,
        user_id=journal.user_id,
        description=journal.description,
        status=journal.status,
        created_at=journal.created_at,
        posted_at=journal.posted_at,
        entries=entry_outs,
    )


@router.get("/wallets", response_model=WalletsOverviewOut)
def list_wallets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletsOverviewOut:
    """List isolated DEMO wallet and inactive LIVE wallet structure."""
    settings = get_settings()
    ws = WalletService(db)
    demo_acc = db.scalar(
        select(Account).where(
            Account.user_id == current_user.id, Account.account_type == "DEMO"
        )
    )
    items: list[WalletOverviewItemOut] = []
    if demo_acc is not None:
        dw = ws.ensure_demo_wallet(user_id=current_user.id, account_id=demo_acc.id)
        db.commit()
        db.refresh(dw)
        items.append(
            WalletOverviewItemOut(
                wallet_id=dw.id,
                account_id=dw.account_id,
                account_type="DEMO",
                currency=dw.currency,
                status=dw.status,
                available_balance=dw.available_balance,
                reserved_balance=dw.reserved_balance,
                total_balance=dw.current_balance,
                real_money_enabled=False,
                label="DEMO FUNDS — VIRTUAL BALANCE",
                notice="Virtual trading funds only. Cannot be withdrawn or transferred to live wallets.",
            )
        )

    items.append(
        WalletOverviewItemOut(
            wallet_id=None,
            account_id=None,
            account_type="LIVE",
            currency="USD",
            status="INACTIVE",
            available_balance=Decimal("0.00000000"),
            reserved_balance=Decimal("0.00000000"),
            total_balance=Decimal("0.00000000"),
            real_money_enabled=settings.real_trading_enabled,
            label="LIVE WALLET (INACTIVE)",
            notice="Live real-money wallet, deposits, and withdrawals are disabled pending regulatory authorization.",
        )
    )
    return WalletsOverviewOut(
        items=items,
        live_wallet_enabled=False,
        live_wallet_notice="Live wallet operations remain disabled until legal, compliance, and regulated-provider approvals are active.",
    )


@router.post("/wallets/live/activate", response_model=WalletsOverviewOut)
def attempt_live_wallet_activation(
    _current_user: User = Depends(get_current_user),
) -> WalletsOverviewOut:
    """Block unauthorized live wallet activation."""
    raise ForbiddenException(
        "Live wallet activation is disabled pending legal authorization and compliance controls."
    )


@router.get("/wallets/{wallet_id}", response_model=DemoWalletOut)
def get_wallet_by_id(
    wallet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemoWalletOut:
    wallet = _get_owned_wallet(db, current_user, wallet_id)
    return WalletService(db).get_wallet(current_user, wallet.account_id)


@router.get("/wallets/{wallet_id}/balance", response_model=WalletBalanceOut)
def get_wallet_balance_by_id(
    wallet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletBalanceOut:
    wallet = _get_owned_wallet(db, current_user, wallet_id)
    return WalletService(db).get_balance(current_user, wallet.account_id)


@router.get("/wallets/{wallet_id}/summary", response_model=WalletSummaryOut)
def get_wallet_summary_by_id(
    wallet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletSummaryOut:
    wallet = _get_owned_wallet(db, current_user, wallet_id)
    return WalletService(db).get_summary(current_user, wallet.account_id)


@router.get("/wallets/{wallet_id}/transactions", response_model=WalletTransactionListResponse)
def list_wallet_transactions_by_id(
    wallet_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    scope: WalletFilterScope = Query(default="ALL"),
    tx_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletTransactionListResponse:
    wallet = _get_owned_wallet(db, current_user, wallet_id)
    return WalletService(db).list_transactions(
        current_user,
        account_id=wallet.account_id,
        page=page,
        page_size=page_size,
        scope=scope,
        tx_type=tx_type,
        status=status,
        search=search,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/wallets/{wallet_id}/reconciliation", response_model=WalletReconciliationReportOut)
def reconcile_wallet_by_id(
    wallet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletReconciliationReportOut:
    wallet = _get_owned_wallet(db, current_user, wallet_id)
    report = WalletReconciliationService(db).generate_detailed_report(
        wallet, actor_user_id=current_user.id
    )
    return WalletReconciliationReportOut(**report)


@router.get("/transactions/{transaction_id}", response_model=WalletTransactionOut)
def get_transaction_by_id(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletTransactionOut:
    return WalletService(db).get_transaction_detail(current_user, transaction_id)


@router.get("/transactions/{transaction_id}/ledger", response_model=TransactionLedgerOut)
def get_transaction_ledger_entries(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionLedgerOut:
    tx = db.get(DemoWalletTransaction, transaction_id)
    if tx is None:
        raise NotFoundException("Transaction not found.")
    _get_owned_wallet(db, current_user, tx.wallet_id)

    journal = db.scalar(
        select(LedgerJournal).where(
            LedgerJournal.transaction_reference == tx.transaction_reference
        )
    )
    if journal is None:
        return TransactionLedgerOut(
            transaction_id=tx.id,
            transaction_reference=tx.transaction_reference,
            journal=None,
            debit_entries=[],
            credit_entries=[],
        )
    j_out = _to_journal_out(db, journal)
    debits = [e for e in j_out.entries if e.debit_amount > Decimal("0")]
    credits = [e for e in j_out.entries if e.credit_amount > Decimal("0")]
    return TransactionLedgerOut(
        transaction_id=tx.id,
        transaction_reference=tx.transaction_reference,
        journal=j_out,
        debit_entries=debits,
        credit_entries=credits,
    )


@router.get("/ledger", response_model=LedgerJournalListOut)
def list_ledger_journals(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LedgerJournalListOut:
    journals, total = LedgerService(db).list_user_journals(
        current_user.id, page=page, page_size=page_size
    )
    return LedgerJournalListOut(
        items=[_to_journal_out(db, j) for j in journals],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/ledger/{journal_id}", response_model=LedgerJournalOut)
def get_ledger_journal_detail(
    journal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LedgerJournalOut:
    journal = db.get(LedgerJournal, journal_id)
    if journal is None:
        raise NotFoundException("Ledger journal not found.")
    if journal.user_id != current_user.id:
        raise ForbiddenException("You are not authorized to access this ledger journal.")
    return _to_journal_out(db, journal)


@router.post("/ledger/{journal_id}/reverse", response_model=LedgerJournalOut)
def reverse_ledger_journal(
    journal_id: int,
    payload: ReverseJournalRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> LedgerJournalOut:
    rev = LedgerService(db).reverse_journal(
        journal_id=journal_id, admin_user=admin_user, reason=payload.reason
    )
    return _to_journal_out(db, rev)


@router.get("/currencies", response_model=list[CurrencyConfigOut])
def list_supported_currencies(
    db: Session = Depends(get_db),
) -> list[CurrencyConfigOut]:
    currencies = LedgerService(db).ensure_default_currencies()
    db.commit()
    return [CurrencyConfigOut.model_validate(c) for c in currencies]
