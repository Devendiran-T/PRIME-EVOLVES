"""PRD 18 Compliance Gate seeding, inspection, and Data Privacy service."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, selectinload

from app.models.auth import UserPreference
from app.models.kyc import KycSubmission
from app.models.trading import Trade
from app.models.user import User, UserProfile
from app.modules.compliance.models import (
    ComplianceApprovalGate,
    ComplianceGateAudit,
    UserPrivacyRequest,
)
from app.modules.deposits.models import Deposit
from app.modules.support.models import SupportTicket
from app.modules.withdrawals.models import Withdrawal

DEFAULT_COMPLIANCE_GATES: list[tuple[str, str, str]] = [
    (
        "REAL_MONEY_TRADING_APPROVED",
        "Real-Money Trading Authorization",
        "Locked until legal, regulatory, and product classification approvals are completed per target jurisdiction (including India legal review).",
    ),
    (
        "LIVE_EXECUTION_PROVIDER_APPROVED",
        "Live Execution Provider Authorization",
        "Locked until an authorized broker/execution provider agreement and production technical certification are verified.",
    ),
    (
        "DEPOSIT_PRODUCTION_APPROVED",
        "Production Deposit Gateway Authorization",
        "Locked until payment aggregator/gateway production onboarding, webhook signing, and compliance sign-off are complete.",
    ),
    (
        "WITHDRAWAL_PRODUCTION_APPROVED",
        "Production Payout & Withdrawal Authorization",
        "Locked until AML/sanctions screening, payout rail certification, and treasury dual-control sign-off are complete.",
    ),
    (
        "KYC_PRODUCTION_APPROVED",
        "Production KYC & AML Screening Authorization",
        "Locked until automated KYC/sanctions/PEP provider integration and data-retention controls are certified.",
    ),
    (
        "JURISDICTION_APPROVED",
        "Target Jurisdiction Legal Authorization",
        "Locked until target-country legal opinions (including India-facing regulatory review) are filed and approved.",
    ),
]


def ensure_compliance_gates_seeded(db: Session) -> list[ComplianceApprovalGate]:
    """Ensure all 6 PRD 18 compliance approval gates exist and default to DISABLED."""
    existing = {
        g.gate_code: g
        for g in db.scalars(
            select(ComplianceApprovalGate).options(selectinload(ComplianceApprovalGate.audits))
        ).all()
    }
    changed = False
    for code, name, notes in DEFAULT_COMPLIANCE_GATES:
        if code not in existing:
            gate = ComplianceApprovalGate(
                gate_code=code,
                gate_name=name,
                approval_status="DISABLED",
                is_approved=False,
                approval_authority="LEGAL_AND_REGULATORY_RELEASE_BOARD",
                jurisdiction="PENDING_JURISDICTION_REVIEW (INDIA_LEGAL_REVIEW_REQUIRED)",
                notes=notes,
            )
            db.add(gate)
            db.flush()
            db.add(
                ComplianceGateAudit(
                    gate_id=gate.id,
                    action="GATE_INITIALIZED_LOCKED",
                    actor_reference="SYSTEM_SEED",
                    previous_status=None,
                    new_status="DISABLED",
                    details={"is_approved": False},
                )
            )
            changed = True

    if changed:
        db.commit()

    return db.scalars(
        select(ComplianceApprovalGate)
        .options(selectinload(ComplianceApprovalGate.audits))
        .order_by(ComplianceApprovalGate.id.asc())
    ).all()


def serialize_compliance_gate(gate: ComplianceApprovalGate, include_audits: bool = False) -> dict:
    data = {
        "gate_code": gate.gate_code,
        "gate_name": gate.gate_name,
        "approval_status": gate.approval_status,
        "is_approved": gate.is_approved,
        "approval_authority": gate.approval_authority,
        "jurisdiction": gate.jurisdiction,
        "effective_date": gate.effective_date,
        "review_date": gate.review_date,
        "evidence_reference": gate.evidence_reference,
        "notes": gate.notes,
    }
    if include_audits:
        data["audit_history"] = [
            {
                "action": a.action,
                "actor_reference": a.actor_reference,
                "previous_status": a.previous_status,
                "new_status": a.new_status,
                "evidence_reference": a.evidence_reference,
                "created_at": a.created_at,
            }
            for a in sorted(gate.audits, key=lambda x: x.id, reverse=True)
        ]
    return data


def build_user_privacy_export(db: Session, user: User) -> dict:
    """Build sanitized user personal data export (never exposes secrets/internal notes)."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    prefs = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    latest_kyc = db.scalar(
        select(KycSubmission)
        .where(KycSubmission.user_id == user.id)
        .order_by(desc(KycSubmission.id))
    )
    trade_count = int(
        db.scalar(select(func.count(Trade.id)).where(Trade.user_id == user.id)) or 0
    )
    deposit_count = int(
        db.scalar(select(func.count(Deposit.id)).where(Deposit.user_id == user.id)) or 0
    )
    withdrawal_count = int(
        db.scalar(select(func.count(Withdrawal.id)).where(Withdrawal.user_id == user.id)) or 0
    )
    ticket_count = int(
        db.scalar(select(func.count(SupportTicket.id)).where(SupportTicket.user_id == user.id))
        or 0
    )

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": {
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "country": user.country,
            "status": user.status,
            "email_verified": user.email_verified,
            "kyc_status": user.kyc_status,
            "terms_accepted_at": user.terms_accepted_at.isoformat()
            if getattr(user, "terms_accepted_at", None)
            else None,
            "created_at": user.created_at.isoformat(),
        },
        "profile": {
            "date_of_birth": str(profile.date_of_birth)
            if profile and profile.date_of_birth
            else None,
            "city": profile.city if profile else None,
            "postal_code": profile.postal_code if profile else None,
            "residential_address": profile.residential_address if profile else None,
        },
        "preferences": {
            "language": prefs.language if prefs else "en",
            "timezone": prefs.timezone if prefs else "UTC",
            "display_currency": prefs.display_currency if prefs else "USD",
            "theme": prefs.theme if prefs else "dark",
            "notification_preferences": prefs.notification_preferences if prefs else {},
        },
        "kyc_summary": {
            "latest_status": latest_kyc.verification_status if latest_kyc else user.kyc_status,
            "document_type": latest_kyc.document_type if latest_kyc else None,
            "submitted_at": latest_kyc.submitted_at.isoformat() if latest_kyc else None,
        },
        "activity_counts": {
            "demo_trades": trade_count,
            "sandbox_deposits": deposit_count,
            "sandbox_withdrawals": withdrawal_count,
            "support_tickets": ticket_count,
        },
    }


def record_privacy_request(
    db: Session,
    *,
    user: User,
    request_type: str,
    notes: str | None = None,
) -> UserPrivacyRequest:
    allowed = {"DATA_EXPORT", "CORRECTION", "DELETION_REVIEW"}
    rt = request_type.strip().upper()
    if rt not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported privacy request type. Allowed: {sorted(allowed)}",
        )
    req = UserPrivacyRequest(
        request_reference=f"PRV-{uuid.uuid4().hex[:10].upper()}",
        user_id=user.id,
        request_type=rt,
        status="RECORDED",
        notes=notes,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req
