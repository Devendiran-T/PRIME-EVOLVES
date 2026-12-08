"""PRD 12 tests: Deposit system, sandbox payment gateway, signed webhooks, and demo isolation."""

import hashlib
import hmac
import json
from decimal import Decimal

from sqlalchemy import select

from app.core.config import get_settings
from app.models.user import User
from app.models.wallet import DemoWallet
from app.modules.deposits.models import Deposit, DepositLedgerEntry, SandboxFundingWallet


def _register_and_login(client, db_session, email: str, password: str = "StrongPass123!") -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": "Deposit Tester",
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


def test_prd12_payment_methods_and_limits(client, db_session):
    token = _register_and_login(client, db_session, "dep_methods@example.com")
    methods_res = client.get("/api/v1/deposits/payment-methods", headers=_headers(token))
    assert methods_res.status_code == 200
    methods = methods_res.json()
    assert len(methods) >= 4
    assert all(m["environment"] == "SANDBOX" for m in methods)

    limits_res = client.get("/api/v1/deposits/limits", headers=_headers(token))
    assert limits_res.status_code == 200
    limits = limits_res.json()
    assert limits["environment"] == "SANDBOX"
    assert limits["production_deposits_enabled"] is False
    assert limits["sandbox_payment_enabled"] is True


def test_prd12_deposit_validation_bounds_and_idempotency(client, db_session):
    token = _register_and_login(client, db_session, "dep_bounds@example.com")

    low = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 5, "currency": "USD"},
    )
    assert low.status_code == 400

    high = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 99999, "currency": "USD"},
    )
    assert high.status_code == 400

    bad_ccy = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 100, "currency": "JPY"},
    )
    assert bad_ccy.status_code == 400

    idem_key = "idem-dep-unique-001"
    first = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={
            "payment_method_code": "SANDBOX_CARD",
            "amount": 250,
            "currency": "USD",
            "idempotency_key": idem_key,
        },
    )
    assert first.status_code == 201, first.text
    second = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={
            "payment_method_code": "SANDBOX_CARD",
            "amount": 250,
            "currency": "USD",
            "idempotency_key": idem_key,
        },
    )
    assert second.status_code == 201
    assert first.json()["deposit_reference"] == second.json()["deposit_reference"]


def test_prd12_sandbox_credit_isolated_from_demo_wallet(client, db_session):
    token = _register_and_login(client, db_session, "dep_credit_iso@example.com")

    wallets_before = client.get("/api/v1/wallets", headers=_headers(token))
    assert wallets_before.status_code == 200
    demo_before = next(
        (
            Decimal(str(w["available_balance"]))
            for w in wallets_before.json().get("wallets", [])
            if w["wallet_type"] == "DEMO"
        ),
        Decimal("0.00"),
    )

    create_res = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CRYPTO_USDT", "amount": 200, "currency": "USD"},
    )
    assert create_res.status_code == 201, create_res.text
    dep_ref = create_res.json()["deposit_reference"]
    assert create_res.json()["status"] == "PENDING_PAYMENT"
    # 0.5% fee on 200 = 1.00, net = 199.00
    assert Decimal(str(create_res.json()["fee_amount"])) == Decimal("1.00")
    assert Decimal(str(create_res.json()["net_amount"])) == Decimal("199.00")

    complete_res = client.post(
        "/api/v1/payments/sandbox/complete",
        headers=_headers(token),
        json={"deposit_reference": dep_ref, "outcome": "SUCCEEDED"},
    )
    assert complete_res.status_code == 200, complete_res.text
    assert complete_res.json()["status"] == "CREDITED"

    detail_res = client.get(f"/api/v1/deposits/{dep_ref}", headers=_headers(token))
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["status"] == "CREDITED"
    assert detail["is_credited"] is True
    assert Decimal(str(detail["credited_amount"])) == Decimal("199.00")
    assert [h["new_status"] for h in detail["status_history"]] == [
        "CREATED",
        "PENDING_PAYMENT",
        "CONFIRMED",
        "CREDITED",
    ]

    # SandboxFundingWallet credited once
    sbx_wallet_res = client.get("/api/v1/deposits/sandbox-wallet", headers=_headers(token))
    assert sbx_wallet_res.status_code == 200
    assert Decimal(str(sbx_wallet_res.json()["available_balance"])) == Decimal("199.00")

    # DemoWallet strictly untouched
    wallets_after = client.get("/api/v1/wallets", headers=_headers(token))
    assert wallets_after.status_code == 200
    demo_after = next(
        (
            Decimal(str(w["available_balance"]))
            for w in wallets_after.json().get("wallets", [])
            if w["wallet_type"] == "DEMO"
        ),
        Decimal("0.00"),
    )
    assert demo_after == demo_before

    # Balanced double-entry deposit ledger rows
    dep_row = db_session.scalar(select(Deposit).where(Deposit.deposit_reference == dep_ref))
    assert dep_row is not None
    ledger_rows = db_session.scalars(
        select(DepositLedgerEntry).where(DepositLedgerEntry.deposit_id == dep_row.id)
    ).all()
    assert len(ledger_rows) == 2
    debits = sum(Decimal(r.amount) for r in ledger_rows if r.entry_side == "DEBIT")
    credits = sum(Decimal(r.amount) for r in ledger_rows if r.entry_side == "CREDIT")
    assert debits == credits == Decimal("199.00")


def test_prd12_webhook_signature_validation_and_replay_protection(client, db_session):
    token = _register_and_login(client, db_session, "dep_webhook@example.com")
    create_res = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 150, "currency": "USD"},
    )
    assert create_res.status_code == 201
    dep_ref = create_res.json()["deposit_reference"]

    payload = {
        "event_id": "evt_manual_001",
        "event_type": "PAYMENT_SUCCEEDED",
        "deposit_reference": dep_ref,
        "provider_transaction_id": "tx_manual_001",
        "status": "SUCCEEDED",
        "amount": "150.00",
        "currency": "USD",
    }
    raw_body = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    # Forged signature rejected
    bad_wh = client.post(
        "/api/v1/payments/webhooks/SANDBOX_PAY",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Sandbox-Signature": "forged_bad_sig",
        },
    )
    assert bad_wh.status_code == 401

    # Valid signature credits once
    secret = get_settings().sandbox_webhook_secret.encode("utf-8")
    valid_sig = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    ok_wh = client.post(
        "/api/v1/payments/webhooks/SANDBOX_PAY",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Sandbox-Signature": valid_sig,
        },
    )
    assert ok_wh.status_code == 200, ok_wh.text
    assert ok_wh.json()["duplicate"] is False
    assert ok_wh.json()["status"] == "CREDITED"

    # Replay same event_id -> duplicate=True, balance stays 150.00
    replay_wh = client.post(
        "/api/v1/payments/webhooks/SANDBOX_PAY",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Sandbox-Signature": valid_sig,
        },
    )
    assert replay_wh.status_code == 200
    assert replay_wh.json()["duplicate"] is True

    sbx_wallet = client.get("/api/v1/deposits/sandbox-wallet", headers=_headers(token)).json()
    assert Decimal(str(sbx_wallet["available_balance"])) == Decimal("150.00")


def test_prd12_failed_deposit_and_cross_user_isolation(client, db_session):
    token_a = _register_and_login(client, db_session, "dep_user_a@example.com")
    token_b = _register_and_login(client, db_session, "dep_user_b@example.com")

    create_res = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token_a),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 100, "currency": "USD"},
    )
    dep_ref = create_res.json()["deposit_reference"]

    # User B cannot access or cancel User A's deposit
    assert client.get(f"/api/v1/deposits/{dep_ref}", headers=_headers(token_b)).status_code == 404
    assert client.post(f"/api/v1/deposits/{dep_ref}/cancel", headers=_headers(token_b)).status_code == 404

    # Simulated failure credits zero
    fail_res = client.post(
        "/api/v1/payments/sandbox/complete",
        headers=_headers(token_a),
        json={"deposit_reference": dep_ref, "outcome": "FAILED"},
    )
    assert fail_res.status_code == 200
    assert fail_res.json()["status"] == "FAILED"

    sbx_wallet = client.get("/api/v1/deposits/sandbox-wallet", headers=_headers(token_a)).json()
    assert Decimal(str(sbx_wallet["available_balance"])) == Decimal("0.00")
