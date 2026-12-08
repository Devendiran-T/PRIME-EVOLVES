"""PRD 17 centralized Admin & Operations FastAPI router with granular RBAC."""

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.database import get_db
from app.models.kyc import KycSubmission
from app.models.market import Asset, MarketProvider
from app.models.trading import Trade
from app.models.user import User
from app.models.wallet import DemoWallet, DemoWalletTransaction
from app.modules.admin.models import (
    AdminAuditLog,
    AdminRole,
    AdminUserRole,
    OperationalFeatureFlag,
)
from app.modules.admin.rbac import (
    ensure_rbac_seed,
    record_admin_audit,
    require_admin_permission,
)
from app.modules.admin.schemas import (
    AdminAssetUpdateRequest,
    AdminAuditLogOut,
    AdminDashboardOverviewOut,
    AdminFeatureFlagPatchRequest,
    AdminPromotionPatchRequest,
    AdminRoleOut,
    AdminSupportReplyRequest,
    AdminSupportTicketPatchRequest,
    AdminUserStatusUpdateRequest,
    AdminWithdrawalReviewRequest,
    AssignAdminRoleRequest,
    IntegrationHealthItemOut,
)
from app.modules.admin.service import (
    admin_reply_or_note_ticket,
    generate_admin_report_csv,
    get_full_admin_overview,
    get_integration_health,
    list_roles_and_permissions,
    review_sandbox_withdrawal,
    update_asset_metadata,
    update_user_status,
)
from app.modules.deposits.models import Deposit
from app.modules.notifications.models import NotificationDeliveryLog
from app.modules.promotions.models import PromotionCampaign
from app.modules.support.models import SupportTicket, SupportTicketStatusHistory
from app.modules.withdrawals.models import Withdrawal

admin_ops_router = APIRouter(prefix="/admin", tags=["Admin Operations"])


@admin_ops_router.get("/dashboard/overview", response_model=AdminDashboardOverviewOut)
def admin_dashboard_overview_route(
    _admin: User = Depends(require_admin_permission("reports.read")),
    db: Session = Depends(get_db),
) -> AdminDashboardOverviewOut:
    return get_full_admin_overview(db)


@admin_ops_router.get("/dashboard/health", response_model=list[IntegrationHealthItemOut])
def admin_dashboard_health_route(
    _admin: User = Depends(require_admin_permission("providers.read")),
    db: Session = Depends(get_db),
) -> list[IntegrationHealthItemOut]:
    return get_integration_health(db)


@admin_ops_router.patch("/users/{user_id}/status")
def admin_update_user_status_route(
    user_id: int,
    payload: AdminUserStatusUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("users.suspend")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    updated = update_user_status(
        db,
        admin=admin,
        target_user_id=user_id,
        new_status=payload.status,
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )
    return {"user_id": str(updated.id), "status": updated.status}


@admin_ops_router.get("/kyc")
def admin_list_kyc_queue(
    _admin: User = Depends(require_admin_permission("kyc.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(KycSubmission).order_by(desc(KycSubmission.id)).limit(100)).all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "submission_reference": r.submission_reference,
            "verification_status": r.verification_status,
            "submitted_at": r.submitted_at,
        }
        for r in rows
    ]


@admin_ops_router.get("/assets")
def admin_list_assets_route(
    _admin: User = Depends(require_admin_permission("assets.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(Asset).order_by(Asset.id.asc()).limit(200)).all()
    return [
        {
            "id": a.id,
            "symbol": a.symbol,
            "display_name": a.display_name,
            "market_type": a.market_type,
            "is_active": a.is_active,
            "is_tradable": a.is_tradable,
            "status": a.status,
        }
        for a in rows
    ]


@admin_ops_router.patch("/assets/{asset_id}")
def admin_patch_asset_route(
    asset_id: int,
    payload: AdminAssetUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("assets.configure")),
    db: Session = Depends(get_db),
) -> dict:
    a = update_asset_metadata(
        db,
        admin=admin,
        asset_id=asset_id,
        payload=payload,
        ip_address=request.client.host if request.client else None,
    )
    return {"id": a.id, "symbol": a.symbol, "is_active": a.is_active, "is_tradable": a.is_tradable}


@admin_ops_router.get("/providers")
def admin_list_providers_route(
    _admin: User = Depends(require_admin_permission("providers.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(MarketProvider).order_by(MarketProvider.id.asc())).all()
    return [
        {
            "id": p.id,
            "provider_name": p.name,
            "provider_code": p.code,
            "provider_type": p.provider_type,
            "environment": p.environment,
            "is_enabled": p.is_enabled,
            "health_status": p.status,
        }
        for p in rows
    ]


@admin_ops_router.get("/trades")
def admin_list_trades_route(
    _admin: User = Depends(require_admin_permission("trades.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(Trade).order_by(desc(Trade.id)).limit(100)).all()
    return [
        {
            "id": t.id,
            "public_trade_id": t.public_trade_id,
            "user_id": t.user_id,
            "market_type": t.market_type,
            "direction": t.direction,
            "amount": str(Decimal(t.amount).quantize(Decimal("0.01"))),
            "status": t.status,
            "result": t.result,
            "created_at": t.created_at,
        }
        for t in rows
    ]


@admin_ops_router.get("/deposits")
def admin_list_deposits_route(
    _admin: User = Depends(require_admin_permission("deposits.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(Deposit).order_by(desc(Deposit.id)).limit(100)).all()
    return [
        {
            "id": d.id,
            "deposit_reference": d.deposit_reference,
            "user_id": d.user_id,
            "requested_amount": str(d.requested_amount),
            "currency": d.requested_currency,
            "status": d.status,
            "environment": d.environment,
            "created_at": d.created_at,
        }
        for d in rows
    ]


@admin_ops_router.get("/withdrawals")
def admin_list_withdrawals_route(
    _admin: User = Depends(require_admin_permission("withdrawals.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(Withdrawal)
        .options(selectinload(Withdrawal.destination))
        .order_by(desc(Withdrawal.id))
        .limit(100)
    ).all()
    return [
        {
            "id": w.id,
            "withdrawal_reference": w.withdrawal_reference,
            "user_id": w.user_id,
            "requested_amount": str(w.requested_amount),
            "final_payout_amount": str(w.final_payout_amount),
            "currency": w.currency,
            "masked_destination": w.destination.masked_destination if w.destination else "",
            "status": w.status,
            "environment": w.environment,
            "requested_at": w.requested_at,
        }
        for w in rows
    ]


@admin_ops_router.post("/withdrawals/{withdrawal_id}/review")
def admin_review_withdrawal_route(
    withdrawal_id: int,
    payload: AdminWithdrawalReviewRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("withdrawals.review")),
    db: Session = Depends(get_db),
) -> dict:
    w = review_sandbox_withdrawal(
        db,
        admin=admin,
        withdrawal_id=withdrawal_id,
        decision=payload.decision,
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )
    return {
        "withdrawal_reference": w.withdrawal_reference,
        "status": w.status,
        "reservation_state": w.reservation_state,
    }


@admin_ops_router.get("/wallets")
def admin_list_wallets_route(
    _admin: User = Depends(require_admin_permission("ledger.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(DemoWallet).order_by(DemoWallet.id.asc()).limit(100)).all()
    return [
        {
            "id": w.id,
            "user_id": w.user_id,
            "currency": w.currency,
            "available_balance": str(Decimal(w.available_balance).quantize(Decimal("0.01"))),
            "reserved_balance": str(Decimal(w.reserved_balance).quantize(Decimal("0.01"))),
            "total_balance": str(
                (Decimal(w.available_balance) + Decimal(w.reserved_balance)).quantize(
                    Decimal("0.01")
                )
            ),
        }
        for w in rows
    ]


@admin_ops_router.get("/ledger")
def admin_list_ledger_route(
    _admin: User = Depends(require_admin_permission("ledger.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(DemoWalletTransaction).order_by(desc(DemoWalletTransaction.id)).limit(100)
    ).all()
    return [
        {
            "id": tx.id,
            "transaction_reference": tx.transaction_reference,
            "transaction_type": tx.transaction_type,
            "amount": str(Decimal(tx.amount).quantize(Decimal("0.01"))),
            "new_balance": str(Decimal(tx.new_balance).quantize(Decimal("0.01"))),
            "status": tx.status,
            "created_at": tx.created_at,
        }
        for tx in rows
    ]


@admin_ops_router.get("/promotions")
def admin_list_promotions_route(
    _admin: User = Depends(require_admin_permission("reports.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(PromotionCampaign).order_by(PromotionCampaign.id.asc())).all()
    return [
        {
            "id": c.id,
            "campaign_code": c.campaign_code,
            "campaign_name": c.campaign_name,
            "promotion_type": c.promotion_type,
            "used_count": c.used_count,
            "status": c.status,
            "environment": c.environment,
        }
        for c in rows
    ]


@admin_ops_router.patch("/promotions/{promotion_id}")
def admin_patch_promotion_route(
    promotion_id: int,
    payload: AdminPromotionPatchRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("promotions.configure")),
    db: Session = Depends(get_db),
) -> dict:
    camp = db.scalar(select(PromotionCampaign).where(PromotionCampaign.id == promotion_id))
    if not camp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    prev = camp.status
    camp.status = payload.status
    record_admin_audit(
        db,
        actor=admin,
        action="PROMOTION_STATUS_UPDATED",
        target_entity="promotion_campaign",
        target_id=camp.campaign_code,
        previous_value={"status": prev},
        new_value={"status": camp.status},
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"id": camp.id, "campaign_code": camp.campaign_code, "status": camp.status}


@admin_ops_router.get("/support/tickets")
def admin_list_support_tickets_route(
    _admin: User = Depends(require_admin_permission("support.manage")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(select(SupportTicket).order_by(desc(SupportTicket.id)).limit(100)).all()
    return [
        {
            "id": t.id,
            "ticket_reference": t.ticket_reference,
            "user_id": t.user_id,
            "subject": t.subject,
            "category": t.category,
            "priority": t.priority,
            "status": t.status,
            "assigned_agent_id": t.assigned_agent_id,
            "created_at": t.created_at,
        }
        for t in rows
    ]


@admin_ops_router.get("/support/tickets/{ticket_id}")
def admin_get_support_ticket_detail_route(
    ticket_id: int,
    _admin: User = Depends(require_admin_permission("support.manage")),
    db: Session = Depends(get_db),
) -> dict:
    t = db.scalar(
        select(SupportTicket)
        .options(selectinload(SupportTicket.messages))
        .where(SupportTicket.id == ticket_id)
    )
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    return {
        "id": t.id,
        "ticket_reference": t.ticket_reference,
        "user_id": t.user_id,
        "subject": t.subject,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "assigned_agent_id": t.assigned_agent_id,
        "messages": [
            {
                "id": m.id,
                "sender_type": m.sender_type,
                "message": m.message_content,
                "is_internal": m.is_internal,
                "created_at": m.created_at,
            }
            for m in sorted(t.messages, key=lambda x: x.id)
        ],
    }


@admin_ops_router.patch("/support/tickets/{ticket_id}")
def admin_patch_support_ticket_route(
    ticket_id: int,
    payload: AdminSupportTicketPatchRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("support.manage")),
    db: Session = Depends(get_db),
) -> dict:
    t = db.scalar(select(SupportTicket).where(SupportTicket.id == ticket_id))
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    prev = {"status": t.status, "priority": t.priority}
    if payload.status:
        t.status = payload.status
        db.add(
            SupportTicketStatusHistory(
                ticket_id=t.id,
                previous_status=prev["status"],
                new_status=payload.status,
                changed_by=f"ADMIN:{admin.id}",
                reason="Admin status update",
                created_at=datetime.now(timezone.utc),
            )
        )
    if payload.priority:
        t.priority = payload.priority
    if payload.assigned_agent_id is not None:
        t.assigned_agent_id = payload.assigned_agent_id
    record_admin_audit(
        db,
        actor=admin,
        action="SUPPORT_TICKET_UPDATED",
        target_entity="support_ticket",
        target_id=t.ticket_reference,
        previous_value=prev,
        new_value={"status": t.status, "priority": t.priority},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"id": t.id, "ticket_reference": t.ticket_reference, "status": t.status}


@admin_ops_router.post("/support/tickets/{ticket_id}/reply")
def admin_reply_support_ticket_route(
    ticket_id: int,
    payload: AdminSupportReplyRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("support.manage")),
    db: Session = Depends(get_db),
) -> dict:
    t = admin_reply_or_note_ticket(
        db,
        admin=admin,
        ticket_id=ticket_id,
        message=payload.message,
        is_internal=False,
        ip_address=request.client.host if request.client else None,
    )
    return {"ticket_reference": t.ticket_reference, "status": t.status}


@admin_ops_router.post("/support/tickets/{ticket_id}/internal-note")
def admin_internal_note_ticket_route(
    ticket_id: int,
    payload: AdminSupportReplyRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("support.manage")),
    db: Session = Depends(get_db),
) -> dict:
    t = admin_reply_or_note_ticket(
        db,
        admin=admin,
        ticket_id=ticket_id,
        message=payload.message,
        is_internal=True,
        ip_address=request.client.host if request.client else None,
    )
    return {"ticket_reference": t.ticket_reference, "internal_note_added": True}


@admin_ops_router.get("/notifications/delivery-logs")
def admin_delivery_logs_route(
    _admin: User = Depends(require_admin_permission("audit.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(NotificationDeliveryLog).order_by(desc(NotificationDeliveryLog.id)).limit(100)
    ).all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "channel": l.channel,
            "template_name": l.template_name,
            "delivery_status": l.delivery_status,
            "created_at": l.created_at,
        }
        for l in rows
    ]


@admin_ops_router.get("/audit-logs", response_model=list[AdminAuditLogOut])
def admin_list_audit_logs_route(
    _admin: User = Depends(require_admin_permission("audit.read")),
    db: Session = Depends(get_db),
) -> list[AdminAuditLogOut]:
    rows = db.scalars(select(AdminAuditLog).order_by(desc(AdminAuditLog.id)).limit(100)).all()
    return [
        AdminAuditLogOut(
            audit_reference=r.audit_reference,
            actor_user_id=r.actor_user_id,
            role_name=r.role_name,
            action=r.action,
            target_entity=r.target_entity,
            target_id=r.target_id,
            previous_value=r.previous_value,
            new_value=r.new_value,
            reason=r.reason,
            created_at=r.created_at,
        )
        for r in rows
    ]


@admin_ops_router.get("/roles")
def admin_roles_route(
    _admin: User = Depends(require_admin_permission("roles.manage")),
    db: Session = Depends(get_db),
) -> dict:
    roles, perms = list_roles_and_permissions(db)
    return {"roles": [r.model_dump() for r in roles], "permissions": perms}


@admin_ops_router.post("/roles/assign")
def admin_assign_role_route(
    payload: AssignAdminRoleRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("admins.manage")),
    db: Session = Depends(get_db),
) -> dict:
    ensure_rbac_seed(db)
    role = db.scalar(select(AdminRole).where(AdminRole.role_code == payload.role_code.upper()))
    target_user = db.scalar(select(User).where(User.id == payload.user_id))
    if not role or not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role or user not found.")
    existing = db.scalar(
        select(AdminUserRole).where(
            AdminUserRole.user_id == target_user.id, AdminUserRole.role_id == role.id
        )
    )
    if not existing:
        db.add(
            AdminUserRole(
                user_id=target_user.id,
                role_id=role.id,
                assigned_by=admin.id,
                created_at=datetime.now(timezone.utc),
            )
        )
    record_admin_audit(
        db,
        actor=admin,
        action="ADMIN_ROLE_ASSIGNED",
        target_entity="user",
        target_id=str(target_user.id),
        new_value={"role_code": role.role_code},
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"user_id": target_user.id, "role_code": role.role_code}


@admin_ops_router.get("/settings")
def admin_get_settings_route(
    _admin: User = Depends(require_admin_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> dict:
    ensure_rbac_seed(db)
    settings = get_settings()
    flags = db.scalars(
        select(OperationalFeatureFlag).order_by(OperationalFeatureFlag.id.asc())
    ).all()
    return {
        "real_money_gates": {
            "real_trading_enabled": settings.real_trading_enabled,
            "production_deposits_enabled": settings.production_deposits_enabled,
            "production_withdrawals_enabled": settings.production_withdrawals_enabled,
            "production_promotions_enabled": settings.production_promotions_enabled,
        },
        "feature_flags": [
            {
                "flag_key": f.flag_key,
                "is_enabled": f.is_enabled,
                "description": f.description,
            }
            for f in flags
        ],
    }


@admin_ops_router.patch("/settings")
def admin_patch_settings_route(
    payload: AdminFeatureFlagPatchRequest,
    request: Request,
    admin: User = Depends(require_admin_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> dict:
    ensure_rbac_seed(db)
    flag = db.scalar(
        select(OperationalFeatureFlag).where(
            OperationalFeatureFlag.flag_key == payload.flag_key
        )
    )
    if not flag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature flag not found.")
    prev = flag.is_enabled
    flag.is_enabled = payload.is_enabled
    flag.updated_by = admin.id
    record_admin_audit(
        db,
        actor=admin,
        action="FEATURE_FLAG_UPDATED",
        target_entity="operational_feature_flag",
        target_id=flag.flag_key,
        previous_value={"is_enabled": prev},
        new_value={"is_enabled": flag.is_enabled},
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"flag_key": flag.flag_key, "is_enabled": flag.is_enabled}


@admin_ops_router.post("/reports/export")
def admin_export_report_route(
    report_type: str = Query(default="AUDIT"),
    request: Request = None,  # type: ignore[assignment]
    admin: User = Depends(require_admin_permission("reports.export")),
    db: Session = Depends(get_db),
) -> Response:
    csv_bytes = generate_admin_report_csv(db, report_type)
    record_admin_audit(
        db,
        actor=admin,
        action="ADMIN_REPORT_EXPORTED",
        target_entity="report",
        target_id=report_type.upper(),
        ip_address=request.client.host if request and request.client else None,
    )
    db.commit()
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="prime-admin-{report_type.lower()}.csv"'
        },
    )
