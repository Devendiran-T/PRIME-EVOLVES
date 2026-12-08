"""PRD 18 tests: Security headers, Compliance Gates, IDOR/SQLi/Mass-Assignment, Privacy Export, Performance & Backup/Restore."""

import sqlite3
import tempfile
import time
from pathlib import Path

from sqlalchemy import select

from app.models.user import User, UserRole
from app.modules.compliance.models import ComplianceGateAudit


def _register_and_login(
    client,
    db_session,
    email: str,
    *,
    role: str = "USER",
    password: str = "StrongPass123!",
) -> tuple[str, int]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": f"PRD18 {email}",
            "country": "US",
            "terms_accepted": True,
            "role": "SUPER_ADMIN",  # mass assignment attempt should be ignored
        },
    )
    assert reg.status_code in (200, 201), reg.text
    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    user.email_verified = True
    user.status = "ACTIVE"
    if role != "USER":
        db_session.add(UserRole(user_id=user.id, role_name=role, status="ACTIVE"))
    db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"], user.id


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_prd18_security_headers_and_sensitive_no_cache(client, db_session):
    token, _ = _register_and_login(client, db_session, "sec_headers18@example.com")
    res = client.get("/api/v1/users/me", headers=_headers(token))
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "no-store" in (res.headers.get("Cache-Control") or "")


def test_prd18_compliance_gates_locked_and_admin_override_blocked(client, db_session):
    super_token, _ = _register_and_login(
        client, db_session, "compliance_super18@example.com", role="SUPER_ADMIN"
    )

    pub = client.get("/api/v1/compliance/gates")
    assert pub.status_code == 200, pub.text
    payload = pub.json()
    assert payload["real_money_ready"] is False
    codes = {g["gate_code"] for g in payload["gates"]}
    assert codes == {
        "REAL_MONEY_TRADING_APPROVED",
        "LIVE_EXECUTION_PROVIDER_APPROVED",
        "DEPOSIT_PRODUCTION_APPROVED",
        "WITHDRAWAL_PRODUCTION_APPROVED",
        "KYC_PRODUCTION_APPROVED",
        "JURISDICTION_APPROVED",
    }
    assert all(g["is_approved"] is False and g["approval_status"] == "DISABLED" for g in payload["gates"])

    # Software admin cannot unlock legal/regulatory compliance gates
    attempt = client.patch(
        "/api/v1/admin/compliance/gates/REAL_MONEY_TRADING_APPROVED",
        headers=_headers(super_token),
        json={"is_approved": True, "reason": "Attempted software override"},
    )
    assert attempt.status_code == 403

    audit = db_session.scalar(
        select(ComplianceGateAudit)
        .where(ComplianceGateAudit.action == "UNAUTHORIZED_ADMIN_OVERRIDE_BLOCKED")
        .order_by(ComplianceGateAudit.id.desc())
    )
    assert audit is not None


def test_prd18_idor_mass_assignment_sqli_and_secret_redaction(client, db_session):
    token_a, _ = _register_and_login(client, db_session, "user_a18@example.com")
    token_b, _ = _register_and_login(client, db_session, "user_b18@example.com")

    # Mass assignment did not grant SUPER_ADMIN
    assert (
        client.get("/api/v1/admin/dashboard/overview", headers=_headers(token_a)).status_code == 403
    )

    # User A creates support ticket; User B cannot read it (IDOR protection)
    t_res = client.post(
        "/api/v1/support/tickets",
        headers=_headers(token_a),
        json={
            "category": "SECURITY",
            "priority": "NORMAL",
            "subject": "Private account ticket",
            "description": "Private details for User A only.",
        },
    )
    assert t_res.status_code in (200, 201), t_res.text
    t_ref = t_res.json()["ticket_reference"]
    assert client.get(f"/api/v1/support/tickets/{t_ref}", headers=_headers(token_b)).status_code == 404

    # SQLi string in FAQ / asset search handled safely
    sqli_res = client.get("/api/v1/support/faqs?q=' OR 1=1 --")
    assert sqli_res.status_code == 200

    # No password_hash or secret leaked in user export
    me_res = client.get("/api/v1/users/me", headers=_headers(token_a))
    assert "password_hash" not in me_res.text


def test_prd18_privacy_export_and_request_tracking(client, db_session):
    token, user_id = _register_and_login(client, db_session, "privacy18@example.com")

    exp = client.get("/api/v1/users/me/privacy-export", headers=_headers(token))
    assert exp.status_code == 200, exp.text
    data = exp.json()
    assert data["account"]["user_id"] == user_id
    assert data["account"]["email"] == "privacy18@example.com"
    assert "password_hash" not in exp.text

    req = client.post(
        "/api/v1/users/me/privacy-request",
        headers=_headers(token),
        json={"request_type": "DATA_EXPORT", "notes": "Annual privacy copy"},
    )
    assert req.status_code == 201, req.text
    assert req.json()["request_type"] == "DATA_EXPORT"

    hist = client.get("/api/v1/users/me/privacy-requests", headers=_headers(token))
    assert hist.status_code == 200
    assert len(hist.json()) == 1


def test_prd18_latency_benchmark_and_backup_restore_integrity(client):
    start = time.perf_counter()
    for path in ("/health", "/api/v1/compliance/gates"):
        r = client.get(path)
        assert r.status_code == 200
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 2000

    # Backup & restore verification using SQLite online backup API
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = Path(tmpdir) / "source.db"
        bak_path = Path(tmpdir) / "backup.db"

        src_conn = sqlite3.connect(src_path)
        src_conn.execute("CREATE TABLE ledger_check (id INTEGER PRIMARY KEY, ref TEXT NOT NULL)")
        src_conn.execute("INSERT INTO ledger_check (ref) VALUES ('JRN-INTEGRITY-1')")
        src_conn.commit()

        bak_conn = sqlite3.connect(bak_path)
        src_conn.backup(bak_conn)
        src_conn.close()

        integrity = bak_conn.execute("PRAGMA integrity_check").fetchone()
        assert integrity == ("ok",)
        row = bak_conn.execute("SELECT ref FROM ledger_check WHERE id = 1").fetchone()
        assert row == ("JRN-INTEGRITY-1",)
        bak_conn.close()
