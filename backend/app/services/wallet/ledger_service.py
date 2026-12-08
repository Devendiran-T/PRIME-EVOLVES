"""Double-entry immutable ledger service for PRD 11 Wallet & Ledger Management."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictException,
    NotFoundException,
    ValidationException,
)
from app.models.user import User
from app.models.wallet import (
    CurrencyConfig,
    DemoWallet,
    LedgerEntry,
    LedgerJournal,
    WalletAccount,
    WalletAuditLog,
)

MONEY_QUANT = Decimal("0.00000001")

STANDARD_ACCOUNTS: tuple[tuple[str, str, str, str], ...] = (
    ("AVAILABLE_DEMO", "Available Virtual Demo Balance", "ASSET", "DEBIT"),
    ("RESERVED_DEMO", "Reserved Demo Trade Margin", "ASSET", "DEBIT"),
    ("SYSTEM_VIRTUAL_TREASURY", "Virtual Demo Funding Source", "EQUITY", "CREDIT"),
    ("DEMO_PNL_POOL", "Demo Settlement Pool", "REVENUE", "CREDIT"),
)


class LedgerService:
    """Posts immutable, balanced double-entry journals where total debits == total credits."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_default_currencies(self) -> list[CurrencyConfig]:
        defaults = [
            ("USD", "US Dollar (Virtual)", "$", 2),
            ("EUR", "Euro (Virtual)", "€", 2),
            ("GBP", "British Pound (Virtual)", "£", 2),
        ]
        for code, name, symbol, prec in defaults:
            existing = self.db.scalar(
                select(CurrencyConfig).where(CurrencyConfig.code == code)
            )
            if existing is None:
                self.db.add(
                    CurrencyConfig(
                        code=code,
                        name=name,
                        symbol=symbol,
                        decimal_precision=prec,
                        is_enabled=True,
                    )
                )
        self.db.flush()
        return list(
            self.db.scalars(
                select(CurrencyConfig).order_by(CurrencyConfig.code.asc())
            ).all()
        )

    def ensure_wallet_chart_of_accounts(
        self, wallet: DemoWallet
    ) -> dict[str, WalletAccount]:
        existing = {
            acc.account_code: acc
            for acc in self.db.scalars(
                select(WalletAccount).where(WalletAccount.wallet_id == wallet.id)
            ).all()
        }
        for code, name, acc_type, normal_bal in STANDARD_ACCOUNTS:
            if code not in existing:
                acc = WalletAccount(
                    wallet_id=wallet.id,
                    account_code=code,
                    account_name=name,
                    account_type=acc_type,
                    normal_balance=normal_bal,
                    currency_code=wallet.currency,
                    is_active=True,
                )
                self.db.add(acc)
                self.db.flush()
                existing[code] = acc
        return existing

    def post_balanced_journal(
        self,
        *,
        wallet: DemoWallet,
        user_id: int,
        transaction_reference: str,
        transaction_type: str,
        idempotency_key: str,
        description: str,
        lines: list[tuple[str, Decimal, Decimal]],
    ) -> LedgerJournal:
        """Create a balanced immutable journal; rejects unbalanced or zero-sum postings."""
        existing = self.db.scalar(
            select(LedgerJournal).where(
                LedgerJournal.idempotency_key == idempotency_key
            )
        )
        if existing is not None:
            return existing

        if not lines:
            raise ValidationException("Ledger journal must include at least two entries.")

        total_debits = Decimal("0.00000000")
        total_credits = Decimal("0.00000000")
        normalized_lines: list[tuple[str, Decimal, Decimal]] = []

        for acct_code, debit, credit in lines:
            d = Decimal(debit).quantize(MONEY_QUANT)
            c = Decimal(credit).quantize(MONEY_QUANT)
            if d < Decimal("0") or c < Decimal("0"):
                raise ValidationException("Ledger debit/credit amounts cannot be negative.")
            if d > Decimal("0") and c > Decimal("0"):
                raise ValidationException(
                    "A single ledger line cannot have both positive debit and credit."
                )
            total_debits += d
            total_credits += c
            normalized_lines.append((acct_code, d, c))

        if total_debits <= Decimal("0") or total_debits != total_credits:
            raise ValidationException(
                f"Unbalanced ledger journal rejected: debits ({total_debits}) != credits ({total_credits})."
            )

        accounts = self.ensure_wallet_chart_of_accounts(wallet)
        now = datetime.now(timezone.utc)
        journal = LedgerJournal(
            journal_reference=f"JRN-{uuid4().hex[:12].upper()}",
            transaction_reference=transaction_reference,
            transaction_type=transaction_type,
            wallet_id=wallet.id,
            user_id=user_id,
            description=description,
            status="POSTED",
            idempotency_key=idempotency_key,
            created_at=now,
            posted_at=now,
        )
        self.db.add(journal)
        self.db.flush()

        for acct_code, d, c in normalized_lines:
            acct = accounts.get(acct_code)
            if acct is None:
                raise ValidationException(f"Unknown wallet account code '{acct_code}'.")
            self.db.add(
                LedgerEntry(
                    journal_id=journal.id,
                    wallet_account_id=acct.id,
                    debit_amount=d,
                    credit_amount=c,
                    currency_code=wallet.currency,
                    created_at=now,
                )
            )
        self.db.flush()
        return journal

    def reverse_journal(
        self,
        *,
        journal_id: int,
        admin_user: User,
        reason: str,
    ) -> LedgerJournal:
        """Create an immutable compensating reversal journal (never mutates/deletes posted entries)."""
        orig = self.db.get(LedgerJournal, journal_id)
        if orig is None:
            raise NotFoundException("Ledger journal not found.")
        if orig.status == "REVERSED":
            raise ConflictException("Ledger journal has already been reversed.")

        wallet = self.db.get(DemoWallet, orig.wallet_id)
        if wallet is None:
            raise NotFoundException("Associated wallet not found.")

        orig_entries = list(
            self.db.scalars(
                select(LedgerEntry).where(LedgerEntry.journal_id == orig.id)
            ).all()
        )
        if not orig_entries:
            raise ValidationException("Original journal has no entries to reverse.")

        acct_map = {
            a.id: a.account_code
            for a in self.db.scalars(
                select(WalletAccount).where(WalletAccount.wallet_id == wallet.id)
            ).all()
        }
        reversed_lines = [
            (acct_map[e.wallet_account_id], e.credit_amount, e.debit_amount)
            for e in orig_entries
        ]
        rev_journal = self.post_balanced_journal(
            wallet=wallet,
            user_id=orig.user_id,
            transaction_reference=f"REV-{orig.transaction_reference}",
            transaction_type="JOURNAL_REVERSAL",
            idempotency_key=f"rev:{orig.id}",
            description=f"Reversal of {orig.journal_reference}: {reason}",
            lines=reversed_lines,
        )
        orig.status = "REVERSED"
        self.record_wallet_audit(
            wallet_id=wallet.id,
            user_id=orig.user_id,
            action="LEDGER_JOURNAL_REVERSED",
            old_value={"journal_id": orig.id, "status": "POSTED"},
            new_value={"reversal_journal_id": rev_journal.id, "reason": reason},
            performed_by=admin_user.id,
        )
        self.db.commit()
        self.db.refresh(rev_journal)
        return rev_journal

    def record_wallet_audit(
        self,
        *,
        wallet_id: int,
        user_id: int,
        action: str,
        old_value: dict | None,
        new_value: dict | None,
        performed_by: int,
    ) -> None:
        self.db.add(
            WalletAuditLog(
                wallet_id=wallet_id,
                user_id=user_id,
                action=action,
                old_value_json=old_value,
                new_value_json=new_value,
                performed_by=performed_by,
                created_at=datetime.now(timezone.utc),
            )
        )
        self.db.flush()

    def get_journal_sums(self, wallet_id: int) -> tuple[Decimal, Decimal, bool]:
        debits = Decimal(
            str(
                self.db.scalar(
                    select(func.coalesce(func.sum(LedgerEntry.debit_amount), 0))
                    .join(LedgerJournal, LedgerEntry.journal_id == LedgerJournal.id)
                    .where(LedgerJournal.wallet_id == wallet_id)
                )
                or 0
            )
        ).quantize(MONEY_QUANT)
        credits = Decimal(
            str(
                self.db.scalar(
                    select(func.coalesce(func.sum(LedgerEntry.credit_amount), 0))
                    .join(LedgerJournal, LedgerEntry.journal_id == LedgerJournal.id)
                    .where(LedgerJournal.wallet_id == wallet_id)
                )
                or 0
            )
        ).quantize(MONEY_QUANT)
        return debits, credits, debits == credits

    def list_user_journals(
        self, user_id: int, *, page: int = 1, page_size: int = 20
    ) -> tuple[list[LedgerJournal], int]:
        total = int(
            self.db.scalar(
                select(func.count(LedgerJournal.id)).where(
                    LedgerJournal.user_id == user_id
                )
            )
            or 0
        )
        rows = list(
            self.db.scalars(
                select(LedgerJournal)
                .where(LedgerJournal.user_id == user_id)
                .order_by(desc(LedgerJournal.created_at), desc(LedgerJournal.id))
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return rows, total
