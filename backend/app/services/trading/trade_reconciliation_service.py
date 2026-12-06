"""Demo account balance and ledger reconciliation service."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.models.account import Account
from app.models.trading import DemoLedger, Trade
from app.schemas.trading import ReconciliationReportOut


class TradeReconciliationService:
    """Detects inconsistencies between account balances, ledger entries, and overdue trades."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def reconcile_account(self, account_id: int) -> ReconciliationReportOut:
        account = self.db.get(Account, account_id)
        if account is None:
            raise NotFoundException("Account not found.")

        ledger_sum = self.db.scalar(
            select(func.coalesce(func.sum(DemoLedger.amount), Decimal("0.00000000"))).where(
                DemoLedger.account_id == account_id
            )
        ) or Decimal("0.00000000")

        # Initial balance before first ledger entry (if no INITIAL_DEPOSIT row was written at creation)
        first_entry = self.db.scalar(
            select(DemoLedger)
            .where(DemoLedger.account_id == account_id)
            .order_by(DemoLedger.id.asc())
            .limit(1)
        )
        initial_base = (
            first_entry.balance_before
            if first_entry is not None
            else account.balance
        )
        calculated_balance = initial_base + Decimal(ledger_sum)

        now = datetime.now(timezone.utc)
        overdue_count = (
            self.db.scalar(
                select(func.count(Trade.id)).where(
                    Trade.account_id == account_id,
                    Trade.status.in_(["OPEN", "EXPIRING", "SETTLING"]),
                    Trade.expiry_timestamp <= now,
                )
            )
            or 0
        )

        return ReconciliationReportOut(
            account_id=account.id,
            account_type=account.account_type,
            recorded_balance=account.balance,
            ledger_calculated_balance=calculated_balance,
            is_balanced=(account.balance == calculated_balance),
            overdue_open_trades=int(overdue_count),
        )
