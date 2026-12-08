"""PRD 17 Granular RBAC seeding, permission enforcement, and append-only audit logging."""

import secrets
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User, UserRole
from app.modules.admin.models import (
    AdminAuditLog,
    AdminPermission,
    AdminRole,
    AdminRolePermission,
    AdminUserRole,
    OperationalFeatureFlag,
)

ALL_PERMISSIONS = [
    ("users.read", "View user accounts and profiles"),
    ("users.update", "Update permitted user account metadata"),
    ("users.suspend", "Suspend or reactivate user accounts"),
    ("kyc.read", "View KYC review queue and submissions"),
    ("kyc.review", "Approve, reject, or request KYC resubmission"),
    ("assets.read", "View platform trading assets"),
    ("assets.configure", "Configure asset metadata and visibility"),
    ("providers.read", "View LIVE and OTC market data providers"),
    ("providers.configure", "Configure provider settings"),
    ("trades.read", "Inspect demo and platform trade records"),
    ("deposits.read", "Inspect deposit records and gateway events"),
    ("withdrawals.read", "Inspect withdrawal requests"),
    ("withdrawals.review", "Review, approve, hold, or reject sandbox withdrawals"),
    ("ledger.read", "Inspect wallet balances and double-entry ledger"),
    ("promotions.configure", "Manage sandbox promotional campaigns"),
    ("support.manage", "Assign, reply, add internal notes, and resolve tickets"),
    ("reports.read", "View operational analytics and reports"),
    ("reports.export", "Export authorized operational reports"),
    ("admins.manage", "Manage administrative role assignments"),
    ("roles.manage", "Configure roles and granular permissions"),
    ("settings.manage", "Manage feature flags and operational settings"),
    ("audit.read", "Read tamper-evident administrative audit logs"),
]

ROLE_MATRIX: dict[str, tuple[str, str, list[str]]] = {
    "SUPER_ADMIN": (
        "Super Admin",
        "Full platform administrative access across all modules.",
        [p[0] for p in ALL_PERMISSIONS],
    ),
    "OPERATIONS_ADMIN": (
        "Operations Admin",
        "User operations, KYC, assets, providers, support, and monitoring.",
        [
            "users.read",
            "users.update",
            "users.suspend",
            "kyc.read",
            "assets.read",
            "assets.configure",
            "providers.read",
            "trades.read",
            "deposits.read",
            "withdrawals.read",
            "ledger.read",
            "support.manage",
            "reports.read",
            "reports.export",
            "settings.manage",
            "audit.read",
        ],
    ),
    "KYC_REVIEWER": (
        "KYC Reviewer",
        "Dedicated identity & address verification reviewer.",
        ["users.read", "kyc.read", "kyc.review", "audit.read"],
    ),
    "FINANCE_REVIEWER": (
        "Finance Reviewer",
        "Sandbox deposits, withdrawals review, and ledger reconciliation.",
        [
            "users.read",
            "deposits.read",
            "withdrawals.read",
            "withdrawals.review",
            "ledger.read",
            "reports.read",
            "reports.export",
            "audit.read",
        ],
    ),
    "TRADING_OPERATIONS": (
        "Trading Operations",
        "Asset configuration, LIVE/OTC provider health, and trade monitoring.",
        [
            "assets.read",
            "assets.configure",
            "providers.read",
            "providers.configure",
            "trades.read",
            "reports.read",
        ],
    ),
    "SUPPORT_AGENT": (
        "Support Agent",
        "Customer support ticket triage, replies, and internal notes.",
        ["users.read", "support.manage"],
    ),
    "ANALYST_READ_ONLY": (
        "Analyst / Read Only",
        "Read-only reporting and operational monitoring without mutation permissions.",
        [
            "users.read",
            "trades.read",
            "deposits.read",
            "withdrawals.read",
            "ledger.read",
            "reports.read",
            "reports.export",
            "audit.read",
        ],
    ),
}

DEFAULT_FEATURE_FLAGS = [
    ("DEMO_TRADING_ENABLED", True, "Enable virtual Demo trading execution"),
    ("LIVE_MARKET_DISPLAY_ENABLED", True, "Display authorized LIVE market data"),
    ("OTC_MARKET_DISPLAY_ENABLED", True, "Display isolated OTC market instruments"),
    ("DEPOSIT_SANDBOX_ENABLED", True, "Enable PRD 12 sandbox deposit checkout"),
    ("WITHDRAWAL_SANDBOX_ENABLED", True, "Enable PRD 13 sandbox withdrawal workflow"),
    ("PROMOTIONS_SANDBOX_ENABLED", True, "Enable PRD 14 sandbox promotions & referrals"),
    ("SUPPORT_CHAT_ENABLED", True, "Enable PRD 16 live support queue"),
]


def ensure_rbac_seed(db: Session) -> None:
    """Idempotently seed granular permissions, roles, and operational feature flags."""
    existing_perms = {
        p.permission_code: p
        for p in db.scalars(select(AdminPermission)).all()
    }
    changed = False
    for code, desc in ALL_PERMISSIONS:
        if code not in existing_perms:
            p = AdminPermission(permission_code=code, description=desc)
            db.add(p)
            db.flush()
            existing_perms[code] = p
            changed = True

    existing_roles = {
        r.role_code: r
        for r in db.scalars(
            select(AdminRole).options(selectinload(AdminRole.permissions))
        ).all()
    }
    for code, (name, desc, perm_codes) in ROLE_MATRIX.items():
        role = existing_roles.get(code)
        if not role:
            role = AdminRole(
                role_code=code, role_name=name, description=desc, is_system=True
            )
            db.add(role)
            db.flush()
            existing_roles[code] = role
            changed = True
            for pc in perm_codes:
                db.add(
                    AdminRolePermission(
                        role_id=role.id, permission_id=existing_perms[pc].id
                    )
                )

    existing_flags = set(db.scalars(select(OperationalFeatureFlag.flag_key)).all())
    for key, enabled, desc in DEFAULT_FEATURE_FLAGS:
        if key not in existing_flags:
            db.add(
                OperationalFeatureFlag(
                    flag_key=key, is_enabled=enabled, description=desc
                )
            )
            changed = True

    if changed:
        db.commit()


def get_user_effective_roles_and_permissions(
    db: Session, user: User
) -> tuple[list[str], set[str]]:
    """Resolve effective role codes and permission set for a user."""
    ensure_rbac_seed(db)

    role_codes: set[str] = set()
    # Explicit granular AdminUserRole mappings
    granular = db.scalars(
        select(AdminUserRole)
        .options(
            selectinload(AdminUserRole.role)
            .selectinload(AdminRole.permissions)
            .selectinload(AdminRolePermission.permission)
        )
        .where(AdminUserRole.user_id == user.id)
    ).all()

    perms: set[str] = set()
    for ur in granular:
        role_codes.add(ur.role.role_code)
        for rp in ur.role.permissions:
            perms.add(rp.permission.permission_code)

    # Backward-compatible legacy UserRole ("ADMIN", "SUPER_ADMIN")
    legacy_roles = db.scalars(
        select(UserRole.role_name).where(
            UserRole.user_id == user.id, UserRole.status == "ACTIVE"
        )
    ).all()
    for lr in legacy_roles:
        upper = lr.upper()
        if upper == "SUPER_ADMIN":
            role_codes.add("SUPER_ADMIN")
            perms.update(p[0] for p in ALL_PERMISSIONS)
        elif upper == "ADMIN" and not granular:
            role_codes.add("OPERATIONS_ADMIN")
            perms.update(ROLE_MATRIX["OPERATIONS_ADMIN"][2])

    return sorted(role_codes), perms


def require_admin_permission(permission_code: str):
    """FastAPI dependency enforcing least-privilege admin permission."""

    def _dependency(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        roles, perms = get_user_effective_roles_and_permissions(db, current_user)
        if not roles or permission_code not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required administrative permission: {permission_code}",
            )
        return current_user

    return _dependency


def record_admin_audit(
    db: Session,
    *,
    actor: User,
    action: str,
    target_entity: str,
    target_id: str | None = None,
    previous_value: dict[str, Any] | None = None,
    new_value: dict[str, Any] | None = None,
    reason: str | None = None,
    ip_address: str | None = None,
) -> AdminAuditLog:
    """Append an immutable administrative audit log entry."""
    roles, _ = get_user_effective_roles_and_permissions(db, actor)
    entry = AdminAuditLog(
        audit_reference=f"AUD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}",
        actor_user_id=actor.id,
        role_name=roles[0] if roles else "ADMIN",
        action=action,
        target_entity=target_entity,
        target_id=target_id,
        previous_value=previous_value,
        new_value=new_value,
        reason=reason,
        ip_address=ip_address,
        created_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    db.flush()
    return entry
