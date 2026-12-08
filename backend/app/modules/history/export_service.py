"""Server-side CSV & branded PDF export generator for PRD 15."""

import csv
import io
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.system import AuditLog
from app.models.user import User
from app.modules.deposits.service import list_user_deposits
from app.modules.history.models import HistoryExportJob
from app.modules.history.schemas import CreateExportRequest, ExportJobResponse
from app.modules.history.service import (
    list_account_activity,
    list_trade_history,
    list_wallet_transactions,
)
from app.modules.promotions.service import list_user_rewards
from app.modules.withdrawals.service import list_user_withdrawals
from app.services.wallet.wallet_statement_service import _build_pdf_document


def create_export_job(
    db: Session, user: User, payload: CreateExportRequest
) -> ExportJobResponse:
    """Create a user-scoped export job with 24-hour expiration."""
    now = datetime.now(timezone.utc)
    job = HistoryExportJob(
        job_reference=f"EXP-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}",
        user_id=user.id,
        export_type=payload.export_type,
        file_format=payload.file_format,
        filter_configuration={
            "date_from": payload.date_from.isoformat() if payload.date_from else None,
            "date_to": payload.date_to.isoformat() if payload.date_to else None,
            "status": payload.status,
            "market_type": payload.market_type,
            "account_type": payload.account_type,
        },
        job_status="READY",
        expires_at=now + timedelta(hours=24),
        completed_at=now,
    )
    db.add(job)
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="HISTORY_EXPORT_CREATED",
            resource_type="history_export_job",
            resource_id=job.job_reference,
            details={"export_type": payload.export_type, "format": payload.file_format},
        )
    )
    db.commit()
    db.refresh(job)
    return _to_export_response(job)


def _to_export_response(job: HistoryExportJob) -> ExportJobResponse:
    return ExportJobResponse(
        job_reference=job.job_reference,
        export_type=job.export_type,
        file_format=job.file_format,
        job_status=job.job_status,
        download_url=f"/api/v1/history/exports/{job.job_reference}/download",
        expires_at=job.expires_at,
        created_at=job.created_at,
    )


def get_export_job(
    db: Session, user_id: int, export_id: str
) -> HistoryExportJob:
    """Fetch owned export job or raise 404."""
    job = db.scalar(
        select(HistoryExportJob).where(
            HistoryExportJob.user_id == user_id,
            HistoryExportJob.job_reference == export_id,
        )
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Export job not found."
        )
    exp = job.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > exp:
        raise HTTPException(
            status_code=status.HTTP_410_GONE, detail="Export download link expired."
        )
    return job


def render_export_bytes(
    db: Session, user: User, job: HistoryExportJob
) -> tuple[bytes, str, str]:
    """Generate CSV or branded PDF bytes strictly scoped to the owner's records."""
    cfg = job.filter_configuration or {}
    headers: list[str]
    rows: list[list[str]] = []

    if job.export_type == "TRADES":
        headers = [
            "Trade ID",
            "Account",
            "Asset",
            "Market",
            "Direction",
            "Amount",
            "Entry Price",
            "Exit Price",
            "P&L",
            "Status",
            "Created At",
        ]
        items, _ = list_trade_history(
            db,
            user_id=user.id,
            account_type=cfg.get("account_type"),
            market_type=cfg.get("market_type"),
            status_filter=cfg.get("status"),
            limit=500,
            offset=0,
        )
        for t in items:
            rows.append(
                [
                    t.public_trade_id,
                    t.account_type,
                    t.asset_symbol,
                    t.market_type,
                    t.direction,
                    f"{t.amount} {t.currency}",
                    str(t.entry_price),
                    str(t.exit_price or ""),
                    str(t.profit_loss or ""),
                    t.result or t.status,
                    t.created_at.isoformat(),
                ]
            )
    elif job.export_type == "DEPOSITS":
        headers = ["Reference", "Method", "Amount", "Fee", "Credited", "Status", "Created At"]
        items, _ = list_user_deposits(db, user.id, status_filter=cfg.get("status"), limit=500, offset=0)
        for d in items:
            rows.append(
                [
                    d.deposit_reference,
                    d.payment_method_code,
                    f"{d.requested_amount} {d.requested_currency}",
                    str(d.fee_amount),
                    f"{d.credited_amount} {d.settlement_currency}",
                    d.status,
                    d.created_at.isoformat(),
                ]
            )
    elif job.export_type == "WITHDRAWALS":
        headers = ["Reference", "Destination", "Amount", "Fee", "Final Payout", "Status", "Requested At"]
        items, _ = list_user_withdrawals(db, user.id, status_filter=cfg.get("status"), limit=500, offset=0)
        for w in items:
            rows.append(
                [
                    w.withdrawal_reference,
                    w.masked_destination,
                    f"{w.requested_amount} {w.currency}",
                    str(w.fee_amount),
                    f"{w.final_payout_amount} {w.currency}",
                    w.status,
                    w.requested_at.isoformat(),
                ]
            )
    elif job.export_type == "WALLET_TRANSACTIONS":
        headers = ["Reference", "Type", "Direction", "Debit", "Credit", "Balance After", "Status", "Date"]
        items, _ = list_wallet_transactions(db, user_id=user.id, limit=500, offset=0)
        for tx in items:
            rows.append(
                [
                    tx.transaction_reference,
                    tx.transaction_type,
                    tx.direction,
                    str(tx.debit),
                    str(tx.credit),
                    f"{tx.balance_after} {tx.currency}",
                    tx.status,
                    tx.created_at.isoformat(),
                ]
            )
    elif job.export_type == "REWARDS":
        headers = ["Reference", "Campaign", "Amount", "Status", "Withdrawable", "Issued At"]
        items, _ = list_user_rewards(db, user.id, limit=500, offset=0)
        for r in items:
            rows.append(
                [
                    r.reward_reference,
                    r.campaign_name,
                    f"{r.reward_amount} {r.currency}",
                    r.reward_status,
                    "No (Sandbox)",
                    r.issued_at.isoformat(),
                ]
            )
    else:
        headers = ["Module", "Type", "Reference", "Title", "Description", "Status", "Timestamp"]
        items, _ = list_account_activity(db, user_id=user.id, limit=500, offset=0)
        for ev in items:
            rows.append(
                [
                    ev.module,
                    ev.activity_type,
                    ev.reference_id or "",
                    ev.title,
                    ev.description,
                    ev.status,
                    ev.timestamp.isoformat(),
                ]
            )

    if job.file_format == "CSV":
        sbuf = io.StringIO()
        writer = csv.writer(sbuf)
        writer.writerow(headers)
        writer.writerows(rows)
        return (
            sbuf.getvalue().encode("utf-8"),
            "text/csv; charset=utf-8",
            f"prime-evolves-{job.export_type.lower()}-{job.job_reference}.csv",
        )

    lines = [
        "PRIME EVOLVES - TRADE . INVEST . GROW",
        f"History Export Report: {job.export_type}",
        f"Export Reference: {job.job_reference}",
        f"Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"Records Included: {len(rows)}",
        "-" * 90,
        " | ".join(headers),
        "-" * 90,
    ]
    for r in rows[:200]:
        lines.append(" | ".join(r))
    pdf_bytes = _build_pdf_document(lines)
    return (
        pdf_bytes,
        "application/pdf",
        f"prime-evolves-{job.export_type.lower()}-{job.job_reference}.pdf",
    )
