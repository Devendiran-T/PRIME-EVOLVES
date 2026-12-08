"""PRD 18 Compliance Approval Gates & Data Privacy FastAPI routers."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.modules.admin.rbac import require_admin_permission
from app.modules.compliance.models import ComplianceApprovalGate, ComplianceGateAudit, UserPrivacyRequest
from app.modules.compliance.service import (
    build_user_privacy_export,
    ensure_compliance_gates_seeded,
    record_privacy_request,
    serialize_compliance_gate,
)

compliance_router = APIRouter(prefix="/compliance", tags=["Compliance"])
admin_compliance_router = APIRouter(prefix="/admin/compliance", tags=["Admin Compliance"])
privacy_router = APIRouter(prefix="/users/me", tags=["Privacy"])


class PrivacyRequestCreate(BaseModel):
    request_type: str = Field(min_length=3, max_length=32)
    notes: str | None = Field(default=None, max_length=500)


class ComplianceGateOverrideAttempt(BaseModel):
    is_approved: bool
    reason: str = Field(min_length=3, max_length=300)


@compliance_router.get("/gates")
def list_public_compliance_gates(db: Session = Depends(get_db)) -> dict:
    """Return read-only production compliance gate status (all disabled unless formally approved)."""
    gates = ensure_compliance_gates_seeded(db)
    return {
        "real_money_ready": all(g.is_approved for g in gates),
        "gates": [serialize_compliance_gate(g, include_audits=False) for g in gates],
    }


@admin_compliance_router.get("/gates")
def list_admin_compliance_gates(
    _admin: User = Depends(require_admin_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> dict:
    """Return compliance gates with full audit history for operational visibility."""
    gates = ensure_compliance_gates_seeded(db)
    return {
        "real_money_ready": all(g.is_approved for g in gates),
        "gates": [serialize_compliance_gate(g, include_audits=True) for g in gates],
    }


@admin_compliance_router.patch("/gates/{gate_code}")
def block_admin_compliance_gate_override(
    gate_code: str,
    payload: ComplianceGateOverrideAttempt,
    admin: User = Depends(require_admin_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> dict:
    """Reject ordinary software-admin attempts to enable legal/regulatory compliance gates."""
    gates = ensure_compliance_gates_seeded(db)
    gate = next((g for g in gates if g.gate_code == gate_code.upper()), None)
    if not gate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Compliance gate not found."
        )
    db.add(
        ComplianceGateAudit(
            gate_id=gate.id,
            action="UNAUTHORIZED_ADMIN_OVERRIDE_BLOCKED",
            actor_reference=f"ADMIN:{admin.id}",
            previous_status=gate.approval_status,
            new_status=gate.approval_status,
            details={"attempted_is_approved": payload.is_approved, "reason": payload.reason},
        )
    )
    db.commit()
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            "Compliance approval gates cannot be unlocked by software administrators. "
            "Requires documented legal, regulatory, and provider release approval."
        ),
    )


@privacy_router.get("/privacy-export")
def export_my_personal_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Authorized self-service export of the user's personal data (secrets omitted)."""
    return build_user_privacy_export(db, current_user)


@privacy_router.post("/privacy-request", status_code=status.HTTP_201_CREATED)
def submit_my_privacy_request(
    payload: PrivacyRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Record a tracked privacy request (DATA_EXPORT, CORRECTION, DELETION_REVIEW)."""
    req = record_privacy_request(
        db,
        user=current_user,
        request_type=payload.request_type,
        notes=payload.notes,
    )
    return {
        "request_reference": req.request_reference,
        "request_type": req.request_type,
        "status": req.status,
        "created_at": req.created_at,
    }


@privacy_router.get("/privacy-requests")
def list_my_privacy_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List privacy requests submitted by the authenticated user."""
    rows = db.scalars(
        select(UserPrivacyRequest)
        .where(UserPrivacyRequest.user_id == current_user.id)
        .order_by(desc(UserPrivacyRequest.id))
        .limit(50)
    ).all()
    return [
        {
            "request_reference": r.request_reference,
            "request_type": r.request_type,
            "status": r.status,
            "notes": r.notes,
            "created_at": r.created_at,
        }
        for r in rows
    ]
