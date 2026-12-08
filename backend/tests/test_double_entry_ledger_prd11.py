"""PRD 11 Double-Entry Ledger, Reconciliation, Currency & Wallet Isolation tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationException
from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.models.trading import SettlementJob
from app.models.user import UserRole
from app.models.wallet import DemoWallet, LedgerEntry, WalletAuditLog
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.settlement_service import SettlementService
from app.services.wallet.ledger_service import LedgerService


def _setup_user(
    client: TestClient,
    db_session: Session,
    email: str,
    *,
    make_admin: bool = False,
) -> tuple[int, str, int]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ledger Tester",
            "email": email,
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "United Kingdom",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    uid = reg.json()["user_id"]
    tok = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": tok}).status_code == 200
    if make_admin:
        db_session.add(UserRole(user_id=uid, role_name="ADMIN", status="ACTIVE"))
        db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!123"},
    )
    access = login.json()["access_token"]
    demo = client.post(
        "/api/v1/accounts/demo",
        json={"currency": "USD"},
        headers={"Authorization": f"Bearer {access}"},
    )
    assert demo.status_code == 201
    return uid, access, demo.json()["id"]


def _btc_quote(price: str) -> StandardizedQuote:
    return StandardizedQuote(
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="crypto_primary",
        price=Decimal(price),
        bid=Decimal(price),
        ask=Decimal(price),
        timestamp=datetime.now(timezone.utc),
    )


def test_prd11_wallets_overview_currencies_and_live_blocked(
    client: TestClient, db_session: Session
) -> None:
    _u1, tok1, _acc1 = _setup_user(client, db_session, "prd11_w1@example.com")
    _u2, tok2, _acc2 = _setup_user(client, db_session, "prd11_w2@example.com")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    assert client.get("/api/v1/wallets").status_code == 401

    ov = client.get("/api/v1/wallets", headers=h1)
    assert ov.status_code == 200
    data = ov.json()
    assert data["live_wallet_enabled"] is False
    assert any(w["account_type"] == "DEMO" and w["status"] == "ACTIVE" for w in data["items"])
    assert any(w["account_type"] == "LIVE" and w["status"] == "INACTIVE" for w in data["items"])

    demo_wallet_id = next(w["wallet_id"] for w in data["items"] if w["account_type"] == "DEMO")

    # Cross-user wallet access forbidden
    assert client.get(f"/api/v1/wallets/{demo_wallet_id}", headers=h2).status_code == 403
    assert client.get(f"/api/v1/wallets/{demo_wallet_id}/reconciliation", headers=h2).status_code == 403

    # Live wallet activation blocked
    assert client.post("/api/v1/wallets/live/activate", headers=h1).status_code == 403

    # Currency config endpoint
    curs = client.get("/api/v1/currencies")
    assert curs.status_code == 200
    assert any(c["code"] == "USD" and c["decimal_precision"] == 2 for c in curs.json())


@pytest.mark.asyncio
async def test_prd11_double_entry_trade_journals_reconciliation_and_reversal(
    client: TestClient, db_session: Session
) -> None:
    u1, tok1, acc1 = _setup_user(client, db_session, "prd11_jrn@example.com")
    _adm, admin_tok, _aacc = _setup_user(
        client, db_session, "prd11_adm@example.com", make_admin=True
    )
    h1 = {"Authorization": f"Bearer {tok1}"}
    ah = {"Authorization": f"Bearer {admin_tok}"}

    wallet_id = client.get("/api/v1/wallet", headers=h1).json()["id"]
    wallet_row = db_session.get(DemoWallet, wallet_id)
    assert wallet_row is not None

    # Unbalanced journal rejected
    with pytest.raises(ValidationException):
        LedgerService(db_session).post_balanced_journal(
            wallet=wallet_row,
            user_id=u1,
            transaction_reference="UNBAL-1",
            transaction_type="TEST",
            idempotency_key="unbal-1",
            description="Unbalanced test",
            lines=[
                ("SYSTEM_VIRTUAL_TREASURY", Decimal("100.00"), Decimal("0")),
                ("AVAILABLE_DEMO", Decimal("0"), Decimal("50.00")),
            ],
        )

    # Execute winning CALL trade -> generates balanced reservation + release + profit journals
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(side_effect=lambda *_a, **_kw: _btc_quote("95000.00")),
    ):
        tr = client.post(
            "/api/v1/demo/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd11-win-1",
            },
        )
        assert tr.status_code == 201
        trade_id = tr.json()["id"]

    # Check reconciliation during open trade (available 9900, reserved 100, total 10000)
    rec_mid = client.get(f"/api/v1/wallets/{wallet_id}/reconciliation", headers=h1).json()
    assert rec_mid["status"] == "MATCHED"
    assert Decimal(rec_mid["wallet_available"]) == Decimal("9900.00000000")
    assert Decimal(rec_mid["wallet_reserved"]) == Decimal("100.00000000")
    assert rec_mid["journals_balanced"] is True

    job = db_session.scalar(select(SettlementJob).where(SettlementJob.trade_id == trade_id))
    assert job is not None
    job.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(side_effect=lambda *_a, **_kw: _btc_quote("95200.00")),
    ):
        await SettlementService(db_session).process_due_jobs()

    rec_end = client.get(f"/api/v1/wallets/{wallet_id}/reconciliation", headers=h1).json()
    assert rec_end["status"] == "MATCHED"
    assert Decimal(rec_end["wallet_available"]) == Decimal("10085.00000000")
    assert Decimal(rec_end["wallet_reserved"]) == Decimal("0.00000000")
    assert Decimal(rec_end["journal_total_debits"]) == Decimal(rec_end["journal_total_credits"])

    # Verify transaction -> double-entry journal lookup
    txs = client.get(f"/api/v1/wallets/{wallet_id}/transactions", headers=h1).json()["items"]
    first_tx = txs[0]
    tx_ledger = client.get(f"/api/v1/transactions/{first_tx['id']}/ledger", headers=h1)
    assert tx_ledger.status_code == 200
    assert tx_ledger.json()["journal"] is not None
    assert len(tx_ledger.json()["debit_entries"]) >= 1
    assert len(tx_ledger.json()["credit_entries"]) >= 1

    # Admin journal reversal creates compensating journal without deleting original entries
    journals = client.get("/api/v1/ledger", headers=h1).json()["items"]
    target_j = journals[0]
    assert (
        client.post(
            f"/api/v1/ledger/{target_j['id']}/reverse",
            headers=h1,
            json={"reason": "Unauthorized user attempt"},
        ).status_code
        == 403
    )
    rev = client.post(
        f"/api/v1/ledger/{target_j['id']}/reverse",
        headers=ah,
        json={"reason": "Audit correction test"},
    )
    assert rev.status_code == 200
    assert rev.json()["transaction_type"] == "JOURNAL_REVERSAL"
    assert len(db_session.scalars(select(LedgerEntry).where(LedgerEntry.journal_id == target_j["id"])).all()) >= 2

    # Artificial mismatch detection & WalletAuditLog creation
    wallet_row = db_session.get(DemoWallet, wallet_id)
    assert wallet_row is not None
    wallet_row.available_balance = wallet_row.available_balance + Decimal("50.00")
    wallet_row.current_balance = wallet_row.current_balance + Decimal("50.00")
    db_session.commit()

    rec_bad = client.get(f"/api/v1/wallets/{wallet_id}/reconciliation", headers=h1).json()
    assert rec_bad["status"] == "MISMATCHED"
    assert Decimal(rec_bad["delta"]) == Decimal("50.00000000")
    audit_rows = db_session.scalars(
        select(WalletAuditLog).where(
            WalletAuditLog.wallet_id == wallet_id,
            WalletAuditLog.action == "RECONCILIATION_MISMATCH",
        )
    ).all()
    assert len(audit_rows) >= 1
