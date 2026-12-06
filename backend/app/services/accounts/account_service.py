"""Account type, demo account creation, and isolated mode switching service."""

import secrets

from app.core.config import get_settings
from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from app.models.user import User
from app.repositories.account_repository import AccountRepository
from app.repositories.audit_repository import AuditRepository
from app.services.wallet.wallet_service import WalletService
from app.schemas.account import (
    AccountOut,
    AccountTypeOut,
    CreateDemoAccountRequest,
    SwitchAccountRequest,
)


class AccountService:
    """Provides account architecture metadata and isolated user account management."""

    def __init__(
        self,
        account_repo: AccountRepository | None = None,
        audit_repo: AuditRepository | None = None,
    ) -> None:
        self.account_repo = account_repo
        self.audit_repo = audit_repo

    @staticmethod
    def list_account_types() -> list[AccountTypeOut]:
        settings = get_settings()
        return [
            AccountTypeOut(
                account_type="DEMO",
                display_name="Demo Account",
                enabled=True,
                description="Virtual balance with simulated transaction ledger. No real-money deposits or withdrawals.",
                requires_legal_authorization=False,
            ),
            AccountTypeOut(
                account_type="REAL",
                display_name="Real Account",
                enabled=settings.real_trading_enabled,
                description=(
                    "Live-money trading account boundary. Disabled by default until "
                    "jurisdiction-specific legal review and regulatory authorization."
                ),
                requires_legal_authorization=True,
            ),
        ]

    def list_user_accounts(self, user: User) -> list[AccountOut]:
        assert self.account_repo is not None
        accounts = self.account_repo.list_user_accounts(user.id)
        return [AccountOut.model_validate(a) for a in accounts]

    def get_active_account(self, user: User) -> AccountOut:
        assert self.account_repo is not None
        account = self.account_repo.get_active_account(user.id)
        if account is None:
            raise NotFoundException("No active trading account found. Create a demo account first.")
        return AccountOut.model_validate(account)

    def get_account_by_id(self, user: User, account_id: int) -> AccountOut:
        assert self.account_repo is not None
        account = self.account_repo.get_by_id(account_id)
        if account is None:
            raise NotFoundException("Account not found.")
        if account.user_id != user.id:
            raise ForbiddenException("You are not authorized to access this account.")
        return AccountOut.model_validate(account)

    def create_demo_account(
        self,
        user: User,
        payload: CreateDemoAccountRequest,
        *,
        ip_address: str | None = None,
    ) -> AccountOut:
        assert self.account_repo is not None
        assert self.audit_repo is not None

        existing = self.account_repo.get_user_account_by_type(user.id, "DEMO")
        if existing is not None:
            raise ConflictException("A demo account already exists for this user.")

        initial_balance = self.account_repo.get_demo_initial_balance()
        account_number = f"DEMO-{user.id}-{secrets.token_hex(4).upper()}"
        account = self.account_repo.create_account(
            user_id=user.id,
            account_number=account_number,
            account_type="DEMO",
            currency=payload.currency,
            balance=initial_balance,
            is_default=True,
            is_active=True,
            status="ACTIVE",
            real_trading_enabled=False,
        )
        self.account_repo.db.flush()
        WalletService(self.account_repo.db).ensure_demo_wallet(
            user_id=user.id,
            account_id=account.id,
            initial_balance=initial_balance,
        )
        self.audit_repo.log(
            actor_user_id=user.id,
            action="DEMO_ACCOUNT_CREATED",
            resource_type="account",
            resource_id=str(account.id),
            ip_address=ip_address,
            details={"currency": account.currency, "balance": str(initial_balance)},
        )
        self.account_repo.db.commit()
        return AccountOut.model_validate(account)

    def switch_account_mode(
        self,
        user: User,
        payload: SwitchAccountRequest,
        *,
        ip_address: str | None = None,
    ) -> AccountOut:
        assert self.account_repo is not None
        assert self.audit_repo is not None
        settings = get_settings()

        if payload.account_mode == "REAL" and not settings.real_trading_enabled:
            raise ForbiddenException(
                "Real-money accounts are disabled pending regulatory authorization."
            )

        accounts = self.account_repo.list_user_accounts(user.id)
        target = None
        for acc in accounts:
            if payload.account_id is not None and acc.id == payload.account_id:
                target = acc
                break
            if payload.account_id is None and acc.account_type == payload.account_mode:
                target = acc
                break

        if target is None:
            raise NotFoundException(f"No {payload.account_mode} account found for this user.")

        if target.account_type != payload.account_mode:
            raise ForbiddenException("Account ID does not match requested account mode.")

        if target.account_type == "REAL" and not target.real_trading_enabled:
            raise ForbiddenException("Real trading is not enabled on this account.")

        for acc in accounts:
            acc.is_active = acc.id == target.id

        self.audit_repo.log(
            actor_user_id=user.id,
            action="ACCOUNT_MODE_SWITCHED",
            resource_type="account",
            resource_id=str(target.id),
            ip_address=ip_address,
            details={"account_type": target.account_type},
        )
        self.account_repo.db.commit()
        return AccountOut.model_validate(target)
