"""Account architecture and authenticated account management endpoints."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories.account_repository import AccountRepository
from app.repositories.audit_repository import AuditRepository
from app.schemas.account import (
    AccountOut,
    AccountTypeOut,
    CreateDemoAccountRequest,
    SwitchAccountRequest,
)
from app.schemas.trading import AccountBalanceOut
from app.services.accounts.account_service import AccountService

router = APIRouter(prefix="/accounts", tags=["Accounts"])


def get_account_service(db: Session = Depends(get_db)) -> AccountService:
    return AccountService(AccountRepository(db), AuditRepository(db))


@router.get("/types", response_model=list[AccountTypeOut])
def list_account_types() -> list[AccountTypeOut]:
    """Return supported account types and real-money activation status."""
    return AccountService.list_account_types()


@router.get("", response_model=list[AccountOut])
def list_my_accounts(
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> list[AccountOut]:
    """List trading accounts owned by the authenticated user."""
    return service.list_user_accounts(current_user)


@router.get("/active", response_model=AccountOut)
def get_active_account(
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> AccountOut:
    """Retrieve the authenticated user's currently active trading account."""
    return service.get_active_account(current_user)


@router.get("/{account_id}", response_model=AccountOut)
def get_account_detail(
    account_id: int,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> AccountOut:
    """Retrieve a specific account owned by the authenticated user."""
    return service.get_account_by_id(current_user, account_id)


@router.get("/{account_id}/balance", response_model=AccountBalanceOut)
def get_account_balance(
    account_id: int,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> AccountBalanceOut:
    """Retrieve authoritative account balance for an owned account."""
    acc = service.get_account_by_id(current_user, account_id)
    return AccountBalanceOut(
        account_id=acc.id,
        account_number=acc.account_number,
        account_type=acc.account_type,
        currency=acc.currency,
        balance=acc.balance,
        real_trading_enabled=acc.real_trading_enabled,
    )


@router.post("/demo", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_demo_account(
    payload: CreateDemoAccountRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> AccountOut:
    """Create a virtual demo account initialized from system_settings."""
    return service.create_demo_account(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.post("/switch", response_model=AccountOut)
def switch_account_mode(
    payload: SwitchAccountRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> AccountOut:
    """Switch active account mode (REAL mode is blocked until legally authorized)."""
    return service.switch_account_mode(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )
