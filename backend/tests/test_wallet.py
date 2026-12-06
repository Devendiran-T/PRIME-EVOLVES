"""Comprehensive backend tests for virtual DEMO wallet, ledger integrity, statements, and security."""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.models.account import Account
from app.models.market import Asset
from app.models.user import UserRole
from app.models.wallet import DemoWallet, DemoWalletTransaction
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.settlement_service import SettlementService
from app.services.wallet.wallet_service import WalletService


def _setup_wallet_user(client: TestClient, email: str) -> tuple[int, str, int]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Wallet Tester",
            "email": email,
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "United Kingdom",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    uid = reg.json()["user_id"]
    token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "StrongPass!123"}
    )
    access = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {access}"}
    demo = client.post("/api/v1/accounts/demo", json={"currency": "USD"}, headers=headers)
    assert demo.status_code == 201
    return uid, access, demo.json()["id"]


def test_wallet_creation_initial_credit_and_idempotency(
    client: TestClient, db_session: Session
) -> None:
    uid, access, acc_id = _setup_wallet_user(client, "wallet_init@example.com")
    headers = {"Authorization": f"Bearer {access}"}

    res = client.get("/api/v1/wallet", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert Decimal(data["initial_balance"]) == Decimal("10000.00000000")
    assert Decimal(data["current_balance"]) == Decimal("10000.00000000")
    assert Decimal(data["available_balance"]) == Decimal("10000.00000000")
    assert Decimal(data["reserved_balance"]) == Decimal("0.00000000")
    assert data["real_funding_enabled"] is False

    # Calling ensure_demo_wallet again must never credit initial balance twice
    WalletService(db_session).ensure_demo_wallet(user_id=uid, account_id=acc_id)
    db_session.commit()

    txs = client.get("/api/v1/wallet/transactions", headers=headers).json()
    assert txs["total"] == 1
    assert txs["items"][0]["transaction_type"] == "INITIAL_DEMO_CREDIT"


def test_trade_reservation_settlement_reconciliation_and_reset(
    client: TestClient, db_session: Session
) -> None:
    import asyncio

    uid, access, acc_id = _setup_wallet_user(client, "wallet_trade@example.com")
    headers = {"Authorization": f"Bearer {access}"}
    asset = db_session.scalar(select(Asset).where(Asset.symbol == "BTC/USD"))
    assert asset is not None

    entry_q = StandardizedQuote(
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="coinbase_public_crypto",
        price=Decimal("50000.00"),
        bid=Decimal("50000.00"),
        ask=Decimal("50000.00"),
        timestamp=datetime.now(timezone.utc),
        is_stale=False,
    )
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=entry_q),
    ):
        place = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": acc_id,
                "asset_id": asset.id,
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": 250.0,
                "expiry_seconds": 60,
                "idempotency_key": "wlt-trade-1",
            },
        )
    assert place.status_code == 201
    trade_id = place.json()["id"]

    # While trade is open: available = 9750, reserved = 250, total = 10000
    summary = client.get("/api/v1/wallet/summary", headers=headers).json()
    assert Decimal(summary["wallet"]["available_balance"]) == Decimal("9750.00000000")
    assert Decimal(summary["wallet"]["reserved_balance"]) == Decimal("250.00000000")
    assert Decimal(summary["wallet"]["current_balance"]) == Decimal("10000.00000000")
    assert summary["reconciled"] is True
    assert summary["can_reset"] is False

    # Reset must be rejected while open trade exists
    blocked_reset = client.post(
        "/api/v1/wallet/demo/reset",
        headers=headers,
        json={"reason": "Reset during open trade", "confirm": True},
    )
    assert blocked_reset.status_code == 409

    # Settle trade as WON
    win_q = StandardizedQuote(
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="coinbase_public_crypto",
        price=Decimal("50500.00"),
        bid=Decimal("50500.00"),
        ask=Decimal("50500.00"),
        timestamp=datetime.now(timezone.utc),
        is_stale=False,
    )
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=win_q),
    ):
        asyncio.run(SettlementService(db_session).settle_trade(trade_id))

    after_win = client.get("/api/v1/wallet/summary", headers=headers).json()
    assert Decimal(after_win["wallet"]["reserved_balance"]) == Decimal("0.00000000")
    assert Decimal(after_win["wallet"]["current_balance"]) > Decimal("10000.00000000")
    assert Decimal(after_win["total_profit"]) > Decimal("0")
    assert after_win["reconciled"] is True
    assert after_win["can_reset"] is True

    # Reset after settlement succeeds and preserves history
    reset_res = client.post(
        "/api/v1/wallet/demo/reset",
        headers=headers,
        json={"reason": "Fresh practice run", "confirm": True},
    )
    assert reset_res.status_code == 200
    assert Decimal(reset_res.json()["reset_balance"]) == Decimal("10000.00000000")

    tx_list = client.get("/api/v1/wallet/transactions?page=1&page_size=20", headers=headers).json()
    types = {t["transaction_type"] for t in tx_list["items"]}
    assert {
        "INITIAL_DEMO_CREDIT",
        "DEMO_TRADE_RESERVATION",
        "DEMO_TRADE_RELEASE",
        "DEMO_TRADE_PROFIT",
        "DEMO_BALANCE_RESET",
    }.issubset(types)


def test_idempotent_reservation_and_filters_pagination(
    client: TestClient, db_session: Session
) -> None:
    uid, access, acc_id = _setup_wallet_user(client, "wallet_idem@example.com")
    headers = {"Authorization": f"Bearer {access}"}
    svc = WalletService(db_session)
    svc.ensure_demo_wallet(user_id=uid, account_id=acc_id)
    db_session.commit()

    w1, tx1 = svc.reserve_for_trade(
        account_id=acc_id,
        trade_id=None,  # type: ignore[arg-type]
        amount=Decimal("50.00"),
        symbol="EUR/USD",
        idempotency_key="idem-rsv-1",
    )
    w2, tx2 = svc.reserve_for_trade(
        account_id=acc_id,
        trade_id=None,  # type: ignore[arg-type]
        amount=Decimal("50.00"),
        symbol="EUR/USD",
        idempotency_key="idem-rsv-1",
    )
    db_session.commit()
    assert tx1.id == tx2.id
    assert w1.available_balance == w2.available_balance

    # Pagination & filter tests
    p1 = client.get(
        "/api/v1/wallet/transactions?page=1&page_size=1&scope=CREDITS",
        headers=headers,
    )
    assert p1.status_code == 200
    assert len(p1.json()["items"]) == 1
    assert p1.json()["items"][0]["transaction_type"] == "INITIAL_DEMO_CREDIT"

    detail = client.get(f"/api/v1/wallet/transactions/{tx1.id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["transaction_reference"] == tx1.transaction_reference


def test_statement_exports_and_analytics(client: TestClient) -> None:
    _, access, _ = _setup_wallet_user(client, "wallet_stmt@example.com")
    headers = {"Authorization": f"Bearer {access}"}

    csv_res = client.post(
        "/api/v1/wallet/statements/export",
        headers=headers,
        json={"format": "CSV"},
    )
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    csv_text = csv_res.content.decode("utf-8")
    assert "PRIME EVOLVES" in csv_text
    assert "VIRTUAL DEMO ACCOUNT" in csv_text

    pdf_res = client.post(
        "/api/v1/wallet/statements/export",
        headers=headers,
        json={"format": "PDF"},
    )
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.headers["content-type"]
    assert pdf_res.content.startswith(b"%PDF-1.4")
    assert b"PRIME EVOLVES" in pdf_res.content
    assert b"VIRTUAL DEMO ACCOUNT" in pdf_res.content

    analytics = client.get("/api/v1/wallet/analytics?range=7d", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["range"] == "7d"
    assert len(analytics.json()["history"]) >= 1


def test_wallet_security_real_restrictions_and_ws_isolation(
    client: TestClient, db_session: Session
) -> None:
    assert client.get("/api/v1/wallet").status_code == 401

    uid1, access1, acc1 = _setup_wallet_user(client, "wallet_sec1@example.com")
    uid2, access2, _ = _setup_wallet_user(client, "wallet_sec2@example.com")
    h1 = {"Authorization": f"Bearer {access1}"}
    h2 = {"Authorization": f"Bearer {access2}"}

    # Real-money deposit & withdrawal endpoints remain blocked
    assert client.post("/api/v1/wallet/deposit", headers=h1).status_code == 403
    assert client.post("/api/v1/wallet/withdraw", headers=h1).status_code == 403

    # Cross-user wallet & transaction access forbidden
    assert client.get(f"/api/v1/wallet?account_id={acc1}", headers=h2).status_code == 403
    tx1_id = client.get("/api/v1/wallet/transactions", headers=h1).json()["items"][0]["id"]
    assert client.get(f"/api/v1/wallet/transactions/{tx1_id}", headers=h2).status_code == 403

    # Non-admin adjustment forbidden; admin adjustment allowed with audit
    w1_id = client.get("/api/v1/wallet", headers=h1).json()["id"]
    assert (
        client.post(
            "/api/v1/wallet/admin/adjust",
            headers=h1,
            json={"wallet_id": w1_id, "amount": 100, "reason": "Unauthorized test"},
        ).status_code
        == 403
    )
    db_session.add(UserRole(user_id=uid1, role_name="ADMIN", status="ACTIVE"))
    db_session.commit()
    adj = client.post(
        "/api/v1/wallet/admin/adjust",
        headers=h1,
        json={"wallet_id": w1_id, "amount": 500, "reason": "Authorized bonus"},
    )
    assert adj.status_code == 200
    assert adj.json()["transaction_type"] == "ADMIN_DEMO_ADJUSTMENT"

    # WebSocket cross-user isolation
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/ws/wallet/{uid1}?token={access2}") as ws:
            ws.receive_text()
    assert exc_info.value.code == 1008
