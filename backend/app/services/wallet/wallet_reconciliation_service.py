"""Reconciliation verifier between demo_wallets, accounts, and immutable wallet ledger."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.wallet import DemoWallet, DemoWalletTransaction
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
