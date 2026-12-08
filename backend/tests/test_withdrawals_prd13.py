"""PRD 13 tests: Withdrawal system, encrypted destinations, atomic reservations, and payouts."""

import hashlib
import hmac
import json
from decimal import Decimal

from sqlalchemy import select

from app.core.config import get_settings
from app.models.user import User
from app.modules.withdrawals.models import (
    PayoutDestination,
    Withdrawal,
    WithdrawalLedgerEntry,
)


def _register_and_login(client, db_session, email: str, password: str = "StrongPass123!") -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": "Withdrawal Tester",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert reg.status_code in (200, 201), reg.text
    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    user.email_verified = True
    user.status = "ACTIVE"
    db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _fund_sandbox_wallet(client, token: str, amount: int = 500) -> None:
    dep = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": amount, "currency": "USD"},
    )
    assert dep.status_code == 201, dep.text
    comp = client.post(
        "/api/v1/payments/sandbox/complete",
        headers=_headers(token),
        json={"deposit_reference": dep.json()["deposit_reference"], "outcome": "SUCCEEDED"},
    )
    assert comp.status_code == 200, comp.text


def test_prd13_overview_methods_and_destination_encryption(client, db_session):
    token = _register_and_login(client, db_session, "wdr_dest@example.com")

    overview = client.get("/api/v1/withdrawals/overview", headers=_headers(token))
    assert overview.status_code == 200
    assert overview.json()["environment"] == "SANDBOX"
    assert overview.json()["production_withdrawals_enabled"] is False

    methods = client.get("/api/v1/withdrawals/methods", headers=_headers(token))
    assert methods.status_code == 200
    assert len(methods.json()) >= 4

    # Add bank payout destination
    add_res = client.post(
        "/api/v1/withdrawals/destinations",
        headers=_headers(token),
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
            "set_as_default": True,
        },
    )
    assert add_res.status_code == 201, add_res.text
    dest = add_res.json()
    assert "••••7890" in dest["masked_destination"]
    assert "1234567890" not in json.dumps(dest)
    assert dest["verification_status"] == "UNVERIFIED"

    # Confirm encrypted at rest in DB
    db_dest = db_session.scalar(select(PayoutDestination).where(PayoutDestination.id == dest["id"]))
    assert db_dest is not None
    assert "1234567890" not in db_dest.encrypted_destination_data

    # Verify destination in sandbox
    vfy_res = client.post(
        f"/api/v1/withdrawals/destinations/{dest['id']}/verify",
        headers=_headers(token),
        json={"simulate_fail": False},
    )
    assert vfy_res.status_code == 200
    assert vfy_res.json()["verification_status"] == "VERIFIED"


def test_prd13_validation_unverified_bounds_and_reservation_completion(client, db_session):
    token = _register_and_login(client, db_session, "wdr_flow@example.com")
    _fund_sandbox_wallet(client, token, amount=500)

    wallets_before = client.get("/api/v1/wallets", headers=_headers(token)).json()
    demo_before = next(
        (Decimal(str(w["available_balance"])) for w in wallets_before.get("wallets", []) if w["wallet_type"] == "DEMO"),
        Decimal("0.00"),
    )

    dest = client.post(
        "/api/v1/withdrawals/destinations",
        headers=_headers(token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "account_holder_name": "Jane Doe",
            "currency": "USD",
            "country": "US",
            "details": {
                "bank_name": "Prime Test Bank",
                "account_number": "9988776655",
                "confirm_account_number": "9988776655",
                "routing_code": "PRME0002",
            },
        },
    ).json()

    # Unverified destination rejected
    unverified_req = client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "payout_destination_id": dest["id"],
            "amount": 100,
            "currency": "USD",
        },
    )
    assert unverified_req.status_code == 400

    # Verify destination
    assert client.post(
        f"/api/v1/withdrawals/destinations/{dest['id']}/verify",
        headers=_headers(token),
    ).status_code == 200

    # Below min / above balance rejected
    assert client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "payout_destination_id": dest["id"],
            "amount": 5,
            "currency": "USD",
        },
    ).status_code == 400

    assert client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "payout_destination_id": dest["id"],
            "amount": 900,
            "currency": "USD",
        },
    ).status_code == 400

    # Valid withdrawal with idempotency key reserves funds atomically
    idem = "wdr-idem-001"
    w1 = client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "payout_destination_id": dest["id"],
            "amount": 200,
            "currency": "USD",
            "idempotency_key": idem,
        },
    )
    assert w1.status_code == 201, w1.text
    w2 = client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(token),
        json={
            "method_code": "SANDBOX_BANK_PAYOUT",
            "payout_destination_id": dest["id"],
            "amount": 200,
            "currency": "USD",
            "idempotency_key": idem,
        },
    )
    assert w2.status_code == 201
    assert w1.json()["withdrawal_reference"] == w2.json()["withdrawal_reference"]
    wdr_ref = w1.json()["withdrawal_reference"]
    assert w1.json()["status"] == "PROCESSING"
    assert Decimal(str(w1.json()["fee_amount"])) == Decimal("2.00")
    assert Decimal(str(w1.json()["final_payout_amount"])) == Decimal("198.00")

    # Overview reflects 300.00 available, 200.00 pending
    ov_mid = client.get("/api/v1/withdrawals/overview", headers=_headers(token)).json()
    assert Decimal(str(ov_mid["available_balance"])) == Decimal("300.00")
    assert Decimal(str(ov_mid["pending_withdrawal_amount"])) == Decimal("200.00")

    # Active withdrawal blocks deleting destination
    assert client.delete(
        f"/api/v1/withdrawals/destinations/{dest['id']}",
        headers=_headers(token),
    ).status_code == 400

    # Complete payout via sandbox simulation (signed webhook)
    sim = client.post(
        "/api/v1/payouts/sandbox/simulate",
        headers=_headers(token),
        json={"withdrawal_reference": wdr_ref, "outcome": "COMPLETED"},
    )
    assert sim.status_code == 200, sim.text
    assert sim.json()["status"] == "COMPLETED"

    ov_end = client.get("/api/v1/withdrawals/overview", headers=_headers(token)).json()
    assert Decimal(str(ov_end["available_balance"])) == Decimal("300.00")
    assert Decimal(str(ov_end["pending_withdrawal_amount"])) == Decimal("0.00")

    # Demo wallet untouched
    wallets_after = client.get("/api/v1/wallets", headers=_headers(token)).json()
    demo_after = next(
        (Decimal(str(w["available_balance"])) for w in wallets_after.get("wallets", []) if w["wallet_type"] == "DEMO"),
        Decimal("0.00"),
    )
    assert demo_after == demo_before

    # Ledger has RESERVE (2) + FINALIZE (2)
    w_row = db_session.scalar(select(Withdrawal).where(Withdrawal.withdrawal_reference == wdr_ref))
    assert w_row is not None
    entries = db_session.scalars(
        select(WithdrawalLedgerEntry).where(WithdrawalLedgerEntry.withdrawal_id == w_row.id)
    ).all()
    assert len(entries) == 4


def test_prd13_failed_payout_compensating_release_and_webhook_security(client, db_session):
    token_a = _register_and_login(client, db_session, "wdr_fail_a@example.com")
    token_b = _register_and_login(client, db_session, "wdr_fail_b@example.com")
    _fund_sandbox_wallet(client, token_a, amount=300)

    dest = client.post(
        "/api/v1/withdrawals/destinations",
        headers=_headers(token_a),
        json={
            "method_code": "SANDBOX_UPI_PAYOUT",
            "account_holder_name": "Alice Test",
            "currency": "USD",
            "country": "IN",
            "details": {"upi_id": "alice@okaxis"},
        },
    ).json()
    client.post(f"/api/v1/withdrawals/destinations/{dest['id']}/verify", headers=_headers(token_a))

    created = client.post(
        "/api/v1/withdrawals/create",
        headers=_headers(token_a),
        json={
            "method_code": "SANDBOX_UPI_PAYOUT",
            "payout_destination_id": dest["id"],
            "amount": 100,
            "currency": "USD",
        },
    ).json()
    wdr_ref = created["withdrawal_reference"]

    # User B cannot access User A's withdrawal or destination
    assert client.get(f"/api/v1/withdrawals/{wdr_ref}", headers=_headers(token_b)).status_code == 404
    assert client.delete(f"/api/v1/withdrawals/destinations/{dest['id']}", headers=_headers(token_b)).status_code == 404

    payload = {
        "event_id": "evt_po_fail_001",
        "event_type": "PAYOUT_FAILED",
        "withdrawal_reference": wdr_ref,
        "provider_payout_reference": "sbx_po_fail_001",
        "status": "FAILED",
        "amount": "99.50",
        "currency": "USD",
        "failure_reason": "Beneficiary bank rejected test transfer",
    }
    raw_body = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    # Bad signature rejected
    assert client.post(
        "/api/v1/payouts/webhooks/SANDBOX_PAY",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Sandbox-Signature": "invalid"},
    ).status_code == 401

    # Valid signature releases reservation once
    secret = get_settings().sandbox_payout_webhook_secret.encode("utf-8")
    sig = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    ok = client.post(
        "/api/v1/payouts/webhooks/SANDBOX_PAY",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Sandbox-Signature": sig},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "FAILED"

    # Replay ignored idempotently -> available_balance stays 300.00 (never 400.00!)
    replay = client.post(
        "/api/v1/payouts/webhooks/SANDBOX_PAY",
        content=raw_body,
        headers={"Content-Type": "application/json", "X-Sandbox-Signature": sig},
    )
    assert replay.status_code == 200
    assert replay.json()["duplicate"] is True

    ov = client.get("/api/v1/withdrawals/overview", headers=_headers(token_a)).json()
    assert Decimal(str(ov["available_balance"])) == Decimal("300.00")
    assert Decimal(str(ov["pending_withdrawal_amount"])) == Decimal("0.00")
