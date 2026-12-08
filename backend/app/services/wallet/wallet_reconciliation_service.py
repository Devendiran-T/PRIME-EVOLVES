"""Reconciliation verifier between demo_wallets, accounts, and immutable wallet ledger."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.wallet import DemoWallet, DemoWalletTransaction, LedgerEntry, LedgerJournal, WalletAuditLog
from app.services.wallet.wallet_constants import (
    TX_ADMIN_DEMO_ADJUSTMENT,
    TX_DEMO_BALANCE_RESET,
    TX_DEMO_TRADE_LOSS,
    TX_DEMO_TRADE_PROFIT,
    TX_DEMO_TRADE_RELEASE,
    TX_DEMO_TRADE_RESERVATION,
    TX_INITIAL_DEMO_CREDIT,
    TX_STATUS_COMPLETED,
)


class WalletReconciliationService:
    """Verifies that wallet balances reconcile with immutable ledger entries."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def reconcile_wallet(self, wallet: DemoWallet) -> tuple[bool, Decimal]:
        """Compute expected available and total balances from completed ledger entries."""
        entries = list(
            self.db.scalars(
                select(DemoWalletTransaction)
                .where(
                    DemoWalletTransaction.wallet_id == wallet.id,
                    DemoWalletTransaction.status == TX_STATUS_COMPLETED,
                )
                .order_by(DemoWalletTransaction.id.asc())
            )
        )

        expected_available = Decimal("0.00000000")
        expected_reserved = Decimal("0.00000000")

        for tx in entries:
            if tx.transaction_type == TX_INITIAL_DEMO_CREDIT:
                expected_available += tx.amount
            elif tx.transaction_type == TX_DEMO_TRADE_RESERVATION:
                stake = abs(tx.amount)
                expected_available -= stake
                expected_reserved += stake
            elif tx.transaction_type == TX_DEMO_TRADE_RELEASE:
                stake = abs(tx.amount)
                expected_available += stake
                expected_reserved = max(Decimal("0.00000000"), expected_reserved - stake)
            elif tx.transaction_type == TX_DEMO_TRADE_PROFIT:
                expected_available += tx.amount
            elif tx.transaction_type == TX_DEMO_TRADE_LOSS:
                stake = abs(tx.amount)
                expected_reserved = max(Decimal("0.00000000"), expected_reserved - stake)
            elif tx.transaction_type == TX_DEMO_BALANCE_RESET:
                expected_available = tx.new_balance
                expected_reserved = Decimal("0.00000000")
            elif tx.transaction_type == TX_ADMIN_DEMO_ADJUSTMENT:
                expected_available += tx.amount

        expected_total = expected_available + expected_reserved
        actual_total = wallet.available_balance + wallet.reserved_balance

        account = self.db.get(Account, wallet.account_id)
        account_matches = (
            account is not None and account.balance == wallet.available_balance
        )
        total_matches = wallet.current_balance == actual_total
        delta = (wallet.current_balance - expected_total).quantize(Decimal("0.00000001"))

        reconciled = (
            delta == Decimal("0.00000000")
            and expected_reserved == wallet.reserved_balance
            and account_matches
            and total_matches
        )
        return reconciled, delta

    def generate_detailed_report(
        self, wallet: DemoWallet, *, actor_user_id: int | None = None
    ) -> dict:
        """Return full PRD 11 reconciliation report comparing wallet, tx ledger, and double-entry journals."""
        entries = list(
            self.db.scalars(
                select(DemoWalletTransaction)
                .where(
                    DemoWalletTransaction.wallet_id == wallet.id,
                    DemoWalletTransaction.status == TX_STATUS_COMPLETED,
                )
                .order_by(DemoWalletTransaction.id.asc())
            )
        )

        expected_available = Decimal("0.00000000")
        expected_reserved = Decimal("0.00000000")
        for tx in entries:
            if tx.transaction_type == TX_INITIAL_DEMO_CREDIT:
                expected_available += tx.amount
            elif tx.transaction_type == TX_DEMO_TRADE_RESERVATION:
                stake = abs(tx.amount)
                expected_available -= stake
                expected_reserved += stake
            elif tx.transaction_type == TX_DEMO_TRADE_RELEASE:
                stake = abs(tx.amount)
                expected_available += stake
                expected_reserved = max(Decimal("0.00000000"), expected_reserved - stake)
            elif tx.transaction_type == TX_DEMO_TRADE_PROFIT:
                expected_available += tx.amount
            elif tx.transaction_type == TX_DEMO_TRADE_LOSS:
                stake = abs(tx.amount)
                expected_reserved = max(Decimal("0.00000000"), expected_reserved - stake)
            elif tx.transaction_type == TX_DEMO_BALANCE_RESET:
                expected_available = tx.new_balance
                expected_reserved = Decimal("0.00000000")
            elif tx.transaction_type == TX_ADMIN_DEMO_ADJUSTMENT:
                expected_available += tx.amount

        expected_total = (expected_available + expected_reserved).quantize(
            Decimal("0.00000001")
        )
        delta = (wallet.current_balance - expected_total).quantize(
            Decimal("0.00000001")
        )

        j_debits = Decimal(
            str(
                self.db.scalar(
                    select(func.coalesce(func.sum(LedgerEntry.debit_amount), 0))
                    .join(LedgerJournal, LedgerEntry.journal_id == LedgerJournal.id)
                    .where(LedgerJournal.wallet_id == wallet.id)
                )
                or 0
            )
        ).quantize(Decimal("0.00000001"))
        j_credits = Decimal(
            str(
                self.db.scalar(
                    select(func.coalesce(func.sum(LedgerEntry.credit_amount), 0))
                    .join(LedgerJournal, LedgerEntry.journal_id == LedgerJournal.id)
                    .where(LedgerJournal.wallet_id == wallet.id)
                )
                or 0
            )
        ).quantize(Decimal("0.00000001"))
        journals_balanced = j_debits == j_credits

        account = self.db.get(Account, wallet.account_id)
        account_matches = (
            account is not None and account.balance == wallet.available_balance
        )
        matched = (
            delta == Decimal("0.00000000")
            and expected_reserved == wallet.reserved_balance
            and expected_available == wallet.available_balance
            and account_matches
            and journals_balanced
        )
        now = datetime.now(timezone.utc)

        if not matched:
            self.db.add(
                WalletAuditLog(
                    wallet_id=wallet.id,
                    user_id=wallet.user_id,
                    action="RECONCILIATION_MISMATCH",
                    old_value_json={
                        "wallet_available": str(wallet.available_balance),
                        "wallet_reserved": str(wallet.reserved_balance),
                        "wallet_total": str(wallet.current_balance),
                    },
                    new_value_json={
                        "ledger_available": str(expected_available),
                        "ledger_reserved": str(expected_reserved),
                        "ledger_total": str(expected_total),
                        "delta": str(delta),
                        "journals_balanced": journals_balanced,
                    },
                    performed_by=actor_user_id or wallet.user_id,
                    created_at=now,
                )
            )
            self.db.commit()

        return {
            "wallet_id": wallet.id,
            "status": "MATCHED" if matched else "MISMATCHED",
            "wallet_available": wallet.available_balance,
            "wallet_reserved": wallet.reserved_balance,
            "wallet_total": wallet.current_balance,
            "ledger_available": expected_available,
            "ledger_reserved": expected_reserved,
            "ledger_total": expected_total,
            "journal_total_debits": j_debits,
            "journal_total_credits": j_credits,
            "journals_balanced": journals_balanced,
            "delta": delta,
            "checked_at": now,
        }
