"""RBAC-protected administrative endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.trading import ReconciliationReportOut
from app.schemas.user import UserOut
from app.services.trading.trade_reconciliation_service import (
    TradeReconciliationService,
)
from app.services.users.user_service import to_user_out

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserOut])
def admin_list_users(
    _admin: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    """List platform users (requires ADMIN or SUPER_ADMIN role)."""
    users = UserRepository(db).list_users()
    return [to_user_out(u) for u in users]


@router.post("/trading/reconcile/{account_id}", response_model=ReconciliationReportOut)
def admin_reconcile_account(
    account_id: int,
    _admin: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> ReconciliationReportOut:
    """Reconcile demo account balance against immutable demo_ledger entries."""
    return TradeReconciliationService(db).reconcile_account(account_id)
