"""RBAC-protected administrative endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.models.account import Account
from app.models.market import Asset
from app.models.trading import SettlementJob, Trade
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.kyc_repository import KycRepository
from app.repositories.user_repository import UserRepository
from app.schemas.kyc import KycAdminReviewRequest, KycSubmissionOut
from app.schemas.trading import ReconciliationReportOut
from app.schemas.user import UserOut
from app.services.kyc.kyc_service import KycService
from app.services.trading.latency_tracker import execution_latency_tracker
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


@router.get("/trading/latency")
def admin_trading_latency(
    limit: int = 25,
    _admin: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
) -> dict:
    """Return bounded trade-entry execution stage latency metrics and recent traces."""
    return execution_latency_tracker.summary(limit=max(1, min(limit, 100)))


@router.get("/trading/settlement-health")
def admin_settlement_health(
    _admin: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> dict:
    """Operational visibility into open, settling, result-pending, and stuck trades."""
    now = datetime.now(timezone.utc)
    counts = dict(
        db.execute(select(Trade.status, func.count(Trade.id)).group_by(Trade.status)).all()
    )
    overdue_unsettled = db.scalar(
        select(func.count(Trade.id)).where(
            Trade.status.in_(["OPEN", "EXPIRING", "SETTLING", "RESULT_PENDING"]),
            Trade.expiry_timestamp < now,
        )
    ) or 0
    stuck_jobs = db.scalars(
        select(SettlementJob)
        .where(
            SettlementJob.status.in_(["PENDING", "SETTLEMENT_REVIEW"]),
            SettlementJob.attempts > 0,
        )
        .order_by(desc(SettlementJob.updated_at))
        .limit(20)
    ).all()

    return {
        "open_trades": counts.get("OPEN", 0),
        "expiring_trades": counts.get("EXPIRING", 0),
        "settling_trades": counts.get("SETTLING", 0),
        "result_pending_trades": counts.get("RESULT_PENDING", 0),
        "reconciliation_pending_trades": counts.get("RECONCILIATION_PENDING", 0)
        + counts.get("SETTLEMENT_REVIEW", 0),
        "overdue_unsettled_trades": overdue_unsettled,
        "stuck_jobs": [
            {
                "trade_id": j.trade_id,
                "status": j.status,
                "attempts": j.attempts,
                "last_error": j.last_error,
                "scheduled_at": j.scheduled_at.isoformat() if j.scheduled_at else None,
            }
            for j in stuck_jobs
        ],
    }
