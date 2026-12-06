"""Data access repository for trading accounts and system balance settings."""

from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.account import Account, AccountSettings
from app.models.system import SystemSetting


class AccountRepository:
    """Queries and mutations for isolated DEMO and REAL accounts."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_user_accounts(self, user_id: int) -> list[Account]:
        stmt = (
            select(Account)
            .where(Account.user_id == user_id)
            .order_by(Account.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, account_id: int) -> Account | None:
        stmt = select(Account).where(Account.id == account_id)
        return self.db.scalar(stmt)

    def get_user_account_by_type(
        self, user_id: int, account_type: str
    ) -> Account | None:
        stmt = select(Account).where(
            Account.user_id == user_id,
            Account.account_type == account_type,
        )
        return self.db.scalar(stmt)

    def get_active_account(self, user_id: int) -> Account | None:
        stmt = (
            select(Account)
            .where(Account.user_id == user_id, Account.is_active.is_(True))
            .order_by(Account.is_default.desc(), Account.id.asc())
        )
        return self.db.scalar(stmt)

    def get_demo_initial_balance(self) -> Decimal:
        stmt = select(SystemSetting).where(
            SystemSetting.setting_key == "demo_initial_balance"
        )
        setting = self.db.scalar(stmt)
        if setting is not None:
            try:
                value = Decimal(setting.setting_value)
                if value > Decimal("0"):
                    return value
            except InvalidOperation:
                pass
        return Decimal("10000.00000000")

    def create_account(
        self,
        *,
        user_id: int,
        account_number: str,
        account_type: str,
        currency: str,
        balance: Decimal,
        is_default: bool,
        is_active: bool,
        status: str = "ACTIVE",
        real_trading_enabled: bool = False,
    ) -> Account:
        account = Account(
            user_id=user_id,
            account_number=account_number,
            account_type=account_type,
            currency=currency.upper(),
            balance=balance,
            status=status,
            is_default=is_default,
            is_active=is_active,
            real_trading_enabled=real_trading_enabled,
        )
        self.db.add(account)
        self.db.flush()

        settings = AccountSettings(account_id=account.id)
        self.db.add(settings)
        self.db.flush()
        return account
