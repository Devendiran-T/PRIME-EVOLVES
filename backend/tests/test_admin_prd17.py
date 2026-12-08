"""PRD 17 tests: Centralized Admin & Operations Panel, RBAC, Audit Logs, Sandbox Reviews, Support Internal Notes, and Reports."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.models.user import User, UserRole
from app.modules.admin.models import AdminAuditLog
from app.modules.deposits.models import SandboxFundingWallet
from app.modules.withdrawals.models import PayoutDestination, Withdrawal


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
            "full_name": f"User {email}",
            "country": "US",
            "terms_accepted": True,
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


def test_prd17_rbac_least_privilege_and_role_assignment(client, db_session):
    user_token, user_id = _register_and_login(client, db_session, "plain_user17@example.com")
    analyst_token, analyst_id = _register_and_login(client, db_session, "analyst17@example.com")
    super_token, _ = _register_and_login(
        client, db_session, "superadmin17@example.com", role="SUPER_ADMIN"
    )

    # Regular user blocked from all admin endpoints
    assert client.get("/api/v1/admin/dashboard/overview", headers=_headers(user_token)).status_code == 403
    assert client.get("/api/v1/admin/roles", headers=_headers(user_token)).status_code == 403

    # SUPER_ADMIN sees roles & assigns ANALYST_READ_ONLY to analyst user
    roles_res = client.get("/api/v1/admin/roles", headers=_headers(super_token))
    assert roles_res.status_code == 200, roles_res.text
    role_codes = {r["role_code"] for r in roles_res.json()["roles"]}
    assert {
        "SUPER_ADMIN",
        "OPERATIONS_ADMIN",
        "KYC_REVIEWER",
        "FINANCE_REVIEWER",
        "TRADING_OPERATIONS",
        "SUPPORT_AGENT",
        "ANALYST_READ_ONLY",
    }.issubset(role_codes)

    assign_res = client.post(
        "/api/v1/admin/roles/assign",
        headers=_headers(super_token),
        json={
            "user_id": analyst_id,
            "role_code": "ANALYST_READ_ONLY",
            "reason": "Grant read-only analytics visibility",
        },
    )
    assert assign_res.status_code == 200, assign_res.text

    # ANALYST_READ_ONLY can read overview, trades, ledger, and export reports
    assert client.get("/api/v1/admin/dashboard/overview", headers=_headers(analyst_token)).status_code == 200
    assert client.get("/api/v1/admin/trades", headers=_headers(analyst_token)).status_code == 200
    assert client.get("/api/v1/admin/ledger", headers=_headers(analyst_token)).status_code == 200
    export_res = client.post(
        "/api/v1/admin/reports/export?report_type=TRADES",
        headers=_headers(analyst_token),
    )
    assert export_res.status_code == 200
    assert "text/csv" in export_res.headers["content-type"]

    # ANALYST_READ_ONLY cannot mutate users, withdrawals, or settings
    assert (
        client.patch(
            f"/api/v1/admin/users/{user_id}/status",
            headers=_headers(analyst_token),
            json={"status": "SUSPENDED", "reason": "Unauthorized attempt"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/admin/settings",
            headers=_headers(analyst_token),
            json={
                "flag_key": "sandbox_withdrawal_auto_review",
                "is_enabled": True,
                "reason": "Unauthorized attempt",
            },
        ).status_code
        == 403
    )


def test_prd17_user_suspend_reactivate_and_audit_logs(client, db_session):
    _, target_id = _register_and_login(client, db_session, "suspend_target17@example.com")
    super_token, super_id = _register_and_login(
        client, db_session, "ops_super17@example.com", role="SUPER_ADMIN"
    )

    suspend_res = client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        headers=_headers(super_token),
        json={"status": "SUSPENDED", "reason": "Compliance review hold"},
    )
    assert suspend_res.status_code == 200, suspend_res.text
    assert suspend_res.json()["status"] == "SUSPENDED"

    reactivate_res = client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        headers=_headers(super_token),
        json={"status": "ACTIVE", "reason": "Compliance review cleared"},
    )
    assert reactivate_res.status_code == 200
    assert reactivate_res.json()["status"] == "ACTIVE"

    logs_res = client.get("/api/v1/admin/audit-logs", headers=_headers(super_token))
    assert logs_res.status_code == 200
    actions = [item["action"] for item in logs_res.json()]
    assert "USER_STATUS_UPDATED" in actions
    db_log = db_session.scalar(
        select(AdminAuditLog)
        .where(AdminAuditLog.actor_user_id == super_id, AdminAuditLog.action == "USER_STATUS_UPDATED")
        .order_by(AdminAuditLog.id.desc())
    )
    assert db_log is not None
    assert db_log.target_id == str(target_id)


def test_prd17_withdrawal_reject_releases_reserved_balance(client, db_session):
    user_token, user_id = _register_and_login(client, db_session, "wd_user17@example.com")
    super_token, _ = _register_and_login(
        client, db_session, "finance_super17@example.com", role="SUPER_ADMIN"
    )

    # Fund sandbox wallet with $500 via deposit
    dep = client.post(
        "/api/v1/deposits/create",
        headers=_headers(user_token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 500, "currency": "USD"},
    )
    assert dep.status_code == 201, dep.text
    comp = client.post(
        "/api/v1/payments/sandbox/complete",
        headers=_headers(user_token),
        json={"deposit_reference": dep.json()["deposit_reference"], "outcome": "SUCCEEDED"},
    )
    assert comp.status_code == 200, comp.text

    # Add payout destination
    dest_res = client.post(
        "/api/v1/withdrawals/destinations",
        headers=_headers(user_token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "account_holder_name": "Jane Doe",
            "currency": "USD",
            "country": "US",
            "details": {
                "bank_name": "Prime Test Bank",
                "account_number": "1234567890",
                "confirm_account_number": "1234567890",
                "routing_code": "PRME0001",
            },
        },
    )
    assert dest_res.status_code in (200, 201), dest_res.text
    dest_id = dest_res.json()["id"]

    dest = db_session.scalar(select(PayoutDestination).where(PayoutDestination.id == dest_id))
    assert dest is not None
    dest.verification_status = "VERIFIED"
    db_session.commit()

    # Create withdrawal for $100 (reserves funds)
    wd_res = client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(user_token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "payout_destination_id": dest_id,
            "amount": 100,
            "currency": "USD",
        },
    )
    assert wd_res.status_code in (200, 201), wd_res.text
    wd_ref = wd_res.json()["withdrawal_reference"]

    wd = db_session.scalar(select(Withdrawal).where(Withdrawal.withdrawal_reference == wd_ref))
    assert wd is not None

    review_res = client.post(
        f"/api/v1/admin/withdrawals/{wd.id}/review",
        headers=_headers(super_token),
        json={"decision": "REJECT", "reason": "Destination mismatch in sandbox review"},
    )
    assert review_res.status_code == 200, review_res.text
    assert review_res.json()["status"] == "REJECTED"

    db_session.expire_all()
    wallet = db_session.scalar(
        select(SandboxFundingWallet).where(SandboxFundingWallet.user_id == user_id)
    )
    assert wallet is not None
    assert Decimal(wallet.available_balance) == Decimal("500.00")


def test_prd17_support_internal_note_hidden_from_user_and_settings_gates(client, db_session):
    user_token, _ = _register_and_login(client, db_session, "ticket_owner17@example.com")
    super_token, _ = _register_and_login(
        client, db_session, "support_super17@example.com", role="SUPER_ADMIN"
    )

    ticket_res = client.post(
        "/api/v1/support/tickets",
        headers=_headers(user_token),
        json={
            "category": "TECHNICAL",
            "priority": "HIGH",
            "subject": "Order confirmation delay",
            "description": "Please check my sandbox execution log.",
        },
    )
    assert ticket_res.status_code in (200, 201), ticket_res.text
    ticket_id = ticket_res.json()["id"]
    ticket_ref = ticket_res.json()["ticket_reference"]

    # Admin public reply + internal-only note
    pub_res = client.post(
        f"/api/v1/admin/support/tickets/{ticket_id}/reply",
        headers=_headers(super_token),
        json={"message": "We are reviewing your execution log now."},
    )
    assert pub_res.status_code == 200, pub_res.text

    priv_res = client.post(
        f"/api/v1/admin/support/tickets/{ticket_id}/internal-note",
        headers=_headers(super_token),
        json={"message": "INTERNAL ONLY: escalate to trading ops if latency > 500ms."},
    )
    assert priv_res.status_code == 200, priv_res.text

    # User view must NOT include internal note
    user_detail = client.get(f"/api/v1/support/tickets/{ticket_ref}", headers=_headers(user_token))
    assert user_detail.status_code == 200
    user_messages = [m["message_content"] for m in user_detail.json()["messages"]]
    assert "We are reviewing your execution log now." in user_messages
    assert not any("INTERNAL ONLY" in m for m in user_messages)

    # Admin view DOES include internal note
    admin_detail = client.get(f"/api/v1/admin/support/tickets/{ticket_id}", headers=_headers(super_token))
    assert admin_detail.status_code == 200
    admin_messages = [m["message"] for m in admin_detail.json()["messages"]]
    assert any("INTERNAL ONLY" in m for m in admin_messages)

    # Settings & real-money safety gates
    settings_res = client.get("/api/v1/admin/settings", headers=_headers(super_token))
    assert settings_res.status_code == 200
    gates = settings_res.json()["real_money_gates"]
    assert gates["real_trading_enabled"] is False
    assert gates["production_deposits_enabled"] is False
    assert gates["production_withdrawals_enabled"] is False
    assert gates["production_promotions_enabled"] is False

    first_flag = settings_res.json()["feature_flags"][0]
    patch_res = client.patch(
        "/api/v1/admin/settings",
        headers=_headers(super_token),
        json={
            "flag_key": first_flag["flag_key"],
            "is_enabled": not first_flag["is_enabled"],
            "reason": "Toggle operational feature flag in test",
        },
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["is_enabled"] is (not first_flag["is_enabled"])

    health_res = client.get("/api/v1/admin/dashboard/health", headers=_headers(super_token))
    assert health_res.status_code == 200
    assert len(health_res.json()) >= 4
