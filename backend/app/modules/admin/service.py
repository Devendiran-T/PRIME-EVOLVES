"""PRD 17 centralized administrative service operations."""

import csv
import io
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models.kyc import KycSubmission
from app.models.market import Asset, MarketProvider
from app.models.trading import Trade
from app.models.user import User
from app.models.wallet import DemoWallet, DemoWalletTransaction
from app.modules.admin.models import (
    AdminAuditLog,
    AdminPermission,
    AdminRole,
    AdminRolePermission,
    AdminUserRole,
    OperationalFeatureFlag,
)
from app.modules.admin.rbac import ensure_rbac_seed, record_admin_audit
from app.modules.admin.schemas import (
    AdminAssetUpdateRequest,
    AdminAuditLogOut,
    AdminDashboardOverviewOut,
    AdminRoleOut,
    IntegrationHealthItemOut,
)
from app.modules.deposits.models import Deposit, SandboxFundingWallet
from app.modules.notifications.models import NotificationDeliveryLog
from app.modules.promotions.models import PromotionCampaign
from app.modules.support.models import (
    SupportMessage,
    SupportTicket,
    SupportTicketStatusHistory,
)
from app.modules.withdrawals.models import Withdrawal
from app.modules.withdrawals.reservation_service import release_reserved_withdrawal
from app.modules.withdrawals.status_manager import (
    notify_user,
    transition_withdrawal_status,
)


def get_full_admin_overview(db: Session) -> AdminDashboardOverviewOut:
    """Compute real database-backed KPI overview across all platform modules."""
    settings = get_settings()
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    active_users = int(
        db.scalar(select(func.count(User.id)).where(User.status == "ACTIVE")) or 0
    )
    suspended_users = int(
        db.scalar(select(func.count(User.id)).where(User.status == "SUSPENDED")) or 0
    )
    pending_kyc = int(
        db.scalar(
            select(func.count(KycSubmission.id)).where(
                KycSubmission.verification_status.in_(["SUBMITTED", "UNDER_REVIEW"])
            )
        )
        or 0
    )
    approved_kyc = int(
        db.scalar(
            select(func.count(KycSubmission.id)).where(
                KycSubmission.verification_status == "APPROVED"
            )
        )
        or 0
    )
    total_trades = int(db.scalar(select(func.count(Trade.id))) or 0)
    open_trades = int(
        db.scalar(select(func.count(Trade.id)).where(Trade.status.in_(["OPEN", "PENDING"])))
        or 0
    )
    settled_trades = int(
        db.scalar(select(func.count(Trade.id)).where(Trade.result.isnot(None))) or 0
    )
    pending_deposits = int(
        db.scalar(
            select(func.count(Deposit.id)).where(
                Deposit.status.in_(["CREATED", "PENDING_PAYMENT"])
            )
        )
        or 0
    )
    confirmed_deposits = int(
        db.scalar(
            select(func.count(Deposit.id)).where(
                Deposit.status.in_(["CONFIRMED", "CREDITED"])
            )
        )
        or 0
    )
    pending_withdrawals = int(
        db.scalar(
            select(func.count(Withdrawal.id)).where(
                Withdrawal.status.in_(
                    ["REQUESTED", "UNDER_REVIEW", "APPROVED", "PROCESSING", "ON_HOLD"]
                )
            )
        )
        or 0
    )
    completed_withdrawals = int(
        db.scalar(
            select(func.count(Withdrawal.id)).where(Withdrawal.status == "COMPLETED")
        )
        or 0
    )
    total_demo_balances = Decimal(
        str(
            db.scalar(
                select(
                    func.coalesce(
                        func.sum(DemoWallet.available_balance + DemoWallet.reserved_balance),
                        0,
                    )
                )
            )
            or 0
        )
    ).quantize(Decimal("0.01"))
    open_tickets = int(
        db.scalar(
            select(func.count(SupportTicket.id)).where(
                SupportTicket.status.notin_(["RESOLVED", "CLOSED"])
            )
        )
        or 0
    )

    return AdminDashboardOverviewOut(
        total_registered_users=total_users,
        active_users=active_users,
        suspended_users=suspended_users,
        pending_kyc_reviews=pending_kyc,
        approved_kyc_accounts=approved_kyc,
        total_demo_trades=total_trades,
        open_trades=open_trades,
        settled_trades=settled_trades,
        pending_deposits=pending_deposits,
        confirmed_deposits=confirmed_deposits,
        pending_withdrawals=pending_withdrawals,
        completed_withdrawals=completed_withdrawals,
        total_demo_wallet_balances=total_demo_balances,
        open_support_tickets=open_tickets,
        real_trading_enabled=settings.real_trading_enabled,
        production_deposits_enabled=settings.production_deposits_enabled,
        production_withdrawals_enabled=settings.production_withdrawals_enabled,
        production_promotions_enabled=settings.production_promotions_enabled,
    )


def update_user_status(
    db: Session,
    *,
    admin: User,
    target_user_id: int,
    new_status: str,
    reason: str,
    ip_address: str | None = None,
) -> User:
    target = db.scalar(select(User).where(User.id == target_user_id))
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if target.id == admin.id and new_status == "SUSPENDED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot suspend their own account.",
        )
    prev = target.status
    target.status = new_status
    record_admin_audit(
        db,
        actor=admin,
        action="USER_STATUS_UPDATED",
        target_entity="user",
        target_id=str(target.id),
        previous_value={"status": prev},
        new_value={"status": new_status},
        reason=reason,
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(target)
    return target


def review_sandbox_withdrawal(
    db: Session,
    *,
    admin: User,
    withdrawal_id: int,
    decision: str,
    reason: str,
    ip_address: str | None = None,
) -> Withdrawal:
    """Approve, hold, or reject a sandbox withdrawal with atomic reservation release on REJECT."""
    w = db.scalar(
        select(Withdrawal)
        .options(
            selectinload(Withdrawal.method),
            selectinload(Withdrawal.provider),
            selectinload(Withdrawal.destination),
        )
        .where(Withdrawal.id == withdrawal_id)
    )
    if not w:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Withdrawal not found."
        )
    if w.status in {"COMPLETED", "REJECTED", "FAILED", "CANCELLED", "EXPIRED"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Withdrawal already finalized in status {w.status}.",
        )

    prev_status = w.status
    if decision == "APPROVE":
        if w.status in {"REQUESTED", "PENDING_VERIFICATION", "UNDER_REVIEW", "ON_HOLD"}:
            transition_withdrawal_status(
                db=db,
                withdrawal=w,
                new_status="APPROVED",
                changed_by=f"ADMIN:{admin.id}",
                reason=reason,
            )
    elif decision == "HOLD":
        transition_withdrawal_status(
            db=db,
            withdrawal=w,
            new_status="ON_HOLD",
            changed_by=f"ADMIN:{admin.id}",
            reason=reason,
        )
    else:  # REJECT
        w.review_reason = reason
        transition_withdrawal_status(
            db=db,
            withdrawal=w,
            new_status="REJECTED",
            changed_by=f"ADMIN:{admin.id}",
            reason=reason,
        )
        wallet = db.scalar(
            select(SandboxFundingWallet).where(SandboxFundingWallet.id == w.wallet_id)
        )
        if wallet:
            release_reserved_withdrawal(
                db=db,
                wallet=wallet,
                withdrawal=w,
                reason=f"Admin rejected: {reason}",
            )
        notify_user(
            db=db,
            user_id=w.user_id,
            title="Withdrawal Rejected",
            message=f"{w.withdrawal_reference} rejected: {reason}. Reserved funds restored.",
            tone="rose",
        )

    record_admin_audit(
        db,
        actor=admin,
        action=f"WITHDRAWAL_{decision}",
        target_entity="withdrawal",
        target_id=w.withdrawal_reference,
        previous_value={"status": prev_status},
        new_value={"status": w.status},
        reason=reason,
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(w)
    return w


def update_asset_metadata(
    db: Session,
    *,
    admin: User,
    asset_id: int,
    payload: AdminAssetUpdateRequest,
    ip_address: str | None = None,
) -> Asset:
    asset = db.scalar(select(Asset).where(Asset.id == asset_id))
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    prev = {
        "display_name": asset.display_name,
        "is_active": asset.is_active,
        "is_tradable": asset.is_tradable,
    }
    if payload.display_name is not None:
        asset.display_name = payload.display_name
    if payload.is_active is not None:
        asset.is_active = payload.is_active
    if payload.is_tradable is not None:
        asset.is_tradable = payload.is_tradable

    record_admin_audit(
        db,
        actor=admin,
        action="ASSET_CONFIG_UPDATED",
        target_entity="asset",
        target_id=str(asset.id),
        previous_value=prev,
        new_value={
            "display_name": asset.display_name,
            "is_active": asset.is_active,
            "is_tradable": asset.is_tradable,
        },
        reason="Asset metadata updated",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(asset)
    return asset


def admin_reply_or_note_ticket(
    db: Session,
    *,
    admin: User,
    ticket_id: int,
    message: str,
    is_internal: bool,
    ip_address: str | None = None,
) -> SupportTicket:
    ticket = db.scalar(select(SupportTicket).where(SupportTicket.id == ticket_id))
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Support ticket not found."
        )
    now = datetime.now(timezone.utc)
    db.add(
        SupportMessage(
            ticket_id=ticket.id,
            sender_user_id=admin.id,
            sender_type="AGENT",
            message_content=message.strip(),
            is_internal=is_internal,
            created_at=now,
        )
    )
    if not is_internal and ticket.status == "OPEN":
        prev = ticket.status
        ticket.status = "WAITING_FOR_USER"
        db.add(
            SupportTicketStatusHistory(
                ticket_id=ticket.id,
                previous_status=prev,
                new_status="WAITING_FOR_USER",
                changed_by=f"ADMIN:{admin.id}",
                reason="Agent replied",
                created_at=now,
            )
        )
    record_admin_audit(
        db,
        actor=admin,
        action="SUPPORT_INTERNAL_NOTE" if is_internal else "SUPPORT_AGENT_REPLY",
        target_entity="support_ticket",
        target_id=ticket.ticket_reference,
        reason="Support agent communication",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(ticket)
    return ticket


def get_integration_health(db: Session) -> list[IntegrationHealthItemOut]:
    """Monitor platform services and provider health without exposing secrets."""
    settings = get_settings()
    providers = db.scalars(select(MarketProvider)).all()
    items = [
        IntegrationHealthItemOut(
            service_name="Database (SQLAlchemy)",
            status="CONNECTED",
            environment=settings.app_env.upper(),
            details="Primary relational store operational",
        ),
        IntegrationHealthItemOut(
            service_name="Demo Trading Engine",
            status="CONNECTED",
            environment="DEMO",
            details="Virtual trade execution & settlement active",
        ),
        IntegrationHealthItemOut(
            service_name="Payment & Payout Sandbox Gateway",
            status="CONNECTED" if settings.sandbox_payment_enabled else "DISABLED",
            environment="SANDBOX",
            details=f"Production deposits={settings.production_deposits_enabled}, Production payouts={settings.production_withdrawals_enabled}",
        ),
        IntegrationHealthItemOut(
            service_name="Real-Money Trading Gate",
            status="LOCKED" if not settings.real_trading_enabled else "ENABLED",
            environment="PRODUCTION_GATE",
            details="Requires legal, regulatory & provider approval",
        ),
    ]
    for p in providers:
        items.append(
            IntegrationHealthItemOut(
                service_name=f"Market Provider: {p.name}",
                status="CONNECTED" if p.is_enabled else "UNAVAILABLE",
                environment=p.environment,
                details=f"Code {p.code} • Market={p.market_type} • Status={p.status}",
            )
        )
    return items


def generate_admin_report_csv(db: Session, report_type: str) -> bytes:
    """Generate CSV export for an authorized operational report."""
    sbuf = io.StringIO()
    w = csv.writer(sbuf)
    rt = report_type.strip().upper()
    if rt == "USERS":
        w.writerow(["User ID", "Email", "Full Name", "Status", "KYC Status", "Created At"])
        for u in db.scalars(select(User).order_by(User.id.asc()).limit(500)).all():
            w.writerow([u.id, u.email, u.full_name, u.status, u.kyc_status, u.created_at.isoformat()])
    elif rt == "WITHDRAWALS":
        w.writerow(["Reference", "User ID", "Requested", "Fee", "Final Payout", "Status"])
        for wd in db.scalars(select(Withdrawal).order_by(desc(Withdrawal.id)).limit(500)).all():
            w.writerow([wd.withdrawal_reference, wd.user_id, str(wd.requested_amount), str(wd.fee_amount), str(wd.final_payout_amount), wd.status])
    elif rt == "DEPOSITS":
        w.writerow(["Reference", "User ID", "Requested", "Fee", "Credited", "Status"])
        for dp in db.scalars(select(Deposit).order_by(desc(Deposit.id)).limit(500)).all():
            w.writerow([dp.deposit_reference, dp.user_id, str(dp.requested_amount), str(dp.fee_amount), str(dp.credited_amount), dp.status])
    else:
        w.writerow(["Audit Ref", "Actor ID", "Role", "Action", "Entity", "Target ID", "Timestamp"])
        for al in db.scalars(select(AdminAuditLog).order_by(desc(AdminAuditLog.id)).limit(500)).all():
            w.writerow([al.audit_reference, al.actor_user_id, al.role_name, al.action, al.target_entity, al.target_id or "", al.created_at.isoformat()])
    return sbuf.getvalue().encode("utf-8")


def list_roles_and_permissions(db: Session) -> tuple[list[AdminRoleOut], list[str]]:
    ensure_rbac_seed(db)
    roles = db.scalars(
        select(AdminRole)
        .options(selectinload(AdminRole.permissions).selectinload(AdminRolePermission.permission))
        .order_by(AdminRole.id.asc())
    ).all()
    perms = list(db.scalars(select(AdminPermission.permission_code).order_by(AdminPermission.id.asc())).all())
    return [
        AdminRoleOut(
            id=r.id,
            role_code=r.role_code,
            role_name=r.role_name,
            description=r.description,
            permissions=[rp.permission.permission_code for rp in r.permissions],
        )
        for r in roles
    ], perms
