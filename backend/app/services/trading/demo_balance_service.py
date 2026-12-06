"""Transaction-safe DEMO account ledger and atomic balance updates."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenException, ValidationException
from app.models.account import Account
from app.models.trading import DemoLedger


class DemoBalanceService:
    """Executes atomic, idempotent DEMO balance mutations backed by demo_ledger."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _lock_demo_account(self, account_id: int) -> Account:
        stmt = select(Account).where(Account.id == account_id).with_for_update()
        account = self.db.scalar(stmt)
        if account is None:
            raise ValidationException("Account not found.")
        if account.account_type != "DEMO":
            raise ForbiddenException("Ledger operations are restricted to DEMO accounts.")
        return account

    def debit_stake(
        self,
        *,
        account_id: int,
        trade_id: int,
        amount: Decimal,
        idempotency_key: str,
    ) -> DemoLedger:
        existing = self.db.scalar(
            select(DemoLedger).where(DemoLedger.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return existing

        account = self._lock_demo_account(account_id)
        if account.balance < amount:
            raise ValidationException("Insufficient demo account balance.")

        before = account.balance
        after = before - amount
        if after < Decimal("0"):
            raise ValidationException("Insufficient demo account balance.")

        account.balance = after
        entry = DemoLedger(
            account_id=account.id,
            trade_id=trade_id,
            transaction_type="TRADE_STAKE_DEBIT",
            amount=-amount,
            balance_before=before,
            balance_after=after,
            idempotency_key=idempotency_key,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def credit_settlement(
        self,
        *,
        account_id: int,
        trade_id: int,
        amount: Decimal,
        transaction_type: str,
        idempotency_key: str,
    ) -> DemoLedger | None:
        if amount <= Decimal("0"):
            return None

        existing = self.db.scalar(
            select(DemoLedger).where(DemoLedger.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return existing

        account = self._lock_demo_account(account_id)
        before = account.balance
        after = before + amount
        account.balance = after

        entry = DemoLedger(
            account_id=account.id,
            trade_id=trade_id,
            transaction_type=transaction_type,
            amount=amount,
            balance_before=before,
            balance_after=after,
            idempotency_key=idempotency_key,
        )
        self.db.add(entry)
        self.db.flush()
        return entry
