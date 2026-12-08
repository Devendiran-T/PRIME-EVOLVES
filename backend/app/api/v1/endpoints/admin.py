"""RBAC-protected administrative endpoints."""

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.models.account import Account
from app.models.market import Asset
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.kyc_repository import KycRepository
from app.repositories.user_repository import UserRepository
from app.schemas.kyc import KycAdminReviewRequest, KycSubmissionOut
from app.schemas.trading import ReconciliationReportOut
from app.schemas.user import UserOut
from app.services.kyc.kyc_service import KycService
from app.services.trading.trade_reconciliation_service import (
    TradeReconciliationService,
)
from app.services.users.user_service import to_user_out

router = APIRouter(prefix="/admin", tags=["Admin"])


class AdminOverviewOut(BaseModel):
    total_users: int
    active_accounts: int
    total_assets: int
    tradable_assets: int
    real_trading_enabled: bool


@router.get("/overview", response_model=AdminOverviewOut)
def admin_overview(
    _admin: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminOverviewOut:
    """Return high-level platform counts for RBAC-authorized admins."""
    settings = get_settings()
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_accounts = (
        db.scalar(select(func.count(Account.id)).where(Account.status == "ACTIVE")) or 0
    )
    total_assets = db.scalar(select(func.count(Asset.id))) or 0
    tradable_assets = (
        db.scalar(select(func.count(Asset.id)).where(Asset.is_tradable.is_(True))) or 0
    )
    return AdminOverviewOut(
        total_users=int(total_users),
        active_accounts=int(active_accounts),
        total_assets=int(total_assets),
        tradable_assets=int(tradable_assets),
        real_trading_enabled=settings.real_trading_enabled,
    )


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


@router.post("/kyc/submissions/{submission_id}/review", response_model=KycSubmissionOut)
def admin_review_kyc_submission(
    submission_id: int,
    payload: KycAdminReviewRequest,
    request: Request,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> KycSubmissionOut:
    """RBAC-protected KYC review transition foundation (for PRD 03 & PRD 17)."""
    return KycService(
        KycRepository(db), UserRepository(db), AuditRepository(db)
    ).review_submission(
        admin_user,
        submission_id,
        payload,
        ip_address=request.client.host if request.client else None,
    )
