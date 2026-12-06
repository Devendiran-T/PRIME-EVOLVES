"""Comprehensive trading engine, CALL/PUT execution, expiry, settlement, ledger, and security tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.models.account import Account
from app.models.market import Asset
from app.models.trading import DemoLedger, SettlementJob, Trade
from app.models.user import UserRole
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.settlement_service import SettlementService
from app.services.trading.trade_reconciliation_service import (
    TradeReconciliationService,
)


def _setup_trader(client: TestClient, email: str) -> tuple[int, str, int]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Trade Tester",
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
    acc = client.post(
        "/api/v1/accounts/demo",
        headers={"Authorization": f"Bearer {access}"},
        json={"currency": "USD"},
    )
    assert acc.status_code == 201
    return uid, access, acc.json()["id"]


def _btc_quote(price: str, age_seconds: int = 0) -> StandardizedQuote:
    return StandardizedQuote(
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="crypto_primary",
        price=Decimal(price),
        bid=Decimal(price),
        ask=Decimal(price),
        timestamp=datetime.now(timezone.utc) - timedelta(seconds=age_seconds),
    )


@pytest.mark.asyncio
async def test_call_win_put_loss_draw_and_ledger_reconciliation(
    client: TestClient, db_session: Session
) -> None:
    _uid, access, account_id = _setup_trader(client, "engine1@example.com")
    headers = {"Authorization": f"Bearer {access}"}
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    # 1. Valid CALL trade at 95000.00 -> settles at 95100.00 -> WIN (85% payout)
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        resp = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-call-win-001",
            },
        )
        assert resp.status_code == 201, resp.text
        trade1 = resp.json()
        assert trade1["status"] == "OPEN"
        assert Decimal(trade1["entry_price"]) == Decimal("95000.00")

        # Duplicate idempotency key returns same trade without double debit
        replay = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-call-win-001",
            },
        )
        assert replay.status_code == 201
        assert replay.json()["id"] == trade1["id"]

    bal_after_debit = client.get(
        f"/api/v1/accounts/{account_id}/balance", headers=headers
    ).json()
    assert Decimal(bal_after_debit["balance"]) == Decimal("9900.00000000")

    # Settle trade1 at 95100.00 -> WIN (+85.00 profit, 185.00 total return)
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95100.00")),
    ):
        settled = await SettlementService(db_session).settle_trade(trade1["id"])
        assert settled is not None
        assert settled.status == "WON"
        assert settled.result == "WIN"
        assert settled.profit_loss == Decimal("85.00000000")
        assert settled.total_return == Decimal("185.00000000")

        # Duplicate settlement is idempotent no-op
        settled_again = await SettlementService(db_session).settle_trade(trade1["id"])
        assert settled_again is not None
        assert settled_again.status == "WON"

    bal_after_win = client.get(
        f"/api/v1/accounts/{account_id}/balance", headers=headers
    ).json()
    assert Decimal(bal_after_win["balance"]) == Decimal("10085.00000000")

    # 2. Valid PUT trade at 95100.00 -> settles at 95100.00 -> DRAW (refund stake)
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(side_effect=lambda *_a, **_kw: _btc_quote("95100.00")),
    ):
        resp2 = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "50.00",
                "expiry_seconds": 120,
                "idempotency_key": "idem-put-draw-002",
            },
        )
        assert resp2.status_code == 201
        trade2 = resp2.json()

        settled2 = await SettlementService(db_session).settle_trade(trade2["id"])
        assert settled2 is not None
        assert settled2.status == "DRAW"
        assert settled2.result == "DRAW"
        assert settled2.total_return == Decimal("50.00000000")

    # 3. Valid PUT trade at 95100.00 -> settles at 95200.00 -> LOSS
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95100.00")),
    ):
        resp3 = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "20.00",
                "expiry_seconds": 300,
                "idempotency_key": "idem-put-loss-003",
            },
        )
        assert resp3.status_code == 201
        trade3 = resp3.json()

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95200.00")),
    ):
        settled3 = await SettlementService(db_session).settle_trade(trade3["id"])
        assert settled3 is not None
        assert settled3.status == "LOST"
        assert settled3.result == "LOSS"
        assert settled3.profit_loss == Decimal("-20.00000000")

    # Reconcile balance vs demo_ledger: 10000 + 85 - 20 = 10065
    report = TradeReconciliationService(db_session).reconcile_account(account_id)
    assert report.is_balanced is True
    assert report.recorded_balance == Decimal("10065.00000000")
    assert report.ledger_calculated_balance == Decimal("10065.00000000")

    # History & open endpoints
    assert client.get("/api/v1/trades/open", headers=headers).json()["total"] == 0
    assert client.get("/api/v1/trades/history", headers=headers).json()["total"] == 3


@pytest.mark.asyncio
async def test_validation_stale_quote_otc_and_security_isolation(
    client: TestClient, db_session: Session
) -> None:
    _u1, access1, acc1 = _setup_trader(client, "sec1@example.com")
    _u2, access2, _acc2 = _setup_trader(client, "sec2@example.com")
    h1 = {"Authorization": f"Bearer {access1}"}
    h2 = {"Authorization": f"Bearer {access2}"}

    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    otc = next(a for a in assets if a["market_type"] == "OTC")

    # Unauthenticated rejected
    assert client.post("/api/v1/trades", json={}).status_code == 401

    # Cross-user account access rejected
    assert (
        client.post(
            "/api/v1/trades",
            headers=h2,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-cross-user",
            },
        ).status_code
        == 403
    )

    # REAL account execution rejected
    real_acc = Account(
        user_id=_u1,
        account_number="REAL-TEST-1",
        account_type="REAL",
        currency="USD",
        balance=Decimal("1000.00"),
        status="ACTIVE",
        is_active=False,
        is_default=False,
        real_trading_enabled=False,
    )
    db_session.add(real_acc)
    db_session.commit()

    assert (
        client.post(
            "/api/v1/trades",
            headers=h1,
            json={
                "account_id": real_acc.id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-real-blocked",
            },
        ).status_code
        == 403
    )

    # Insufficient balance rejected
    assert (
        client.post(
            "/api/v1/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "50000.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-insuff-bal",
            },
        ).status_code
        == 422
    )

    # Unsupported expiry rejected
    assert (
        client.post(
            "/api/v1/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 999,
                "idempotency_key": "idem-bad-exp",
            },
        ).status_code
        == 422
    )

    # OTC unavailable asset rejected (never uses LIVE prices)
    assert (
        client.post(
            "/api/v1/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": otc["id"],
                "market_type": "OTC",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-otc-unavail",
            },
        ).status_code
        == 422
    )

    # Stale entry quote rejected
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00", age_seconds=120)),
    ):
        stale_resp = client.post(
            "/api/v1/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-stale-quote",
            },
        )
        assert stale_resp.status_code == 422

    # Balance untouched after all rejections
    bal = client.get(f"/api/v1/accounts/{acc1}/balance", headers=h1).json()
    assert Decimal(bal["balance"]) == Decimal("10000.00000000")


@pytest.mark.asyncio
async def test_worker_restart_recovery_and_settlement_review(
    client: TestClient, db_session: Session
) -> None:
    _uid, access, account_id = _setup_trader(client, "worker@example.com")
    headers = {"Authorization": f"Bearer {access}"}
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        resp = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "idem-worker-rec-1",
            },
        )
        assert resp.status_code == 201
        trade_id = resp.json()["id"]

    # Simulate past expiry on persisted SettlementJob (as if server restarted)
    job = db_session.scalar(
        select(SettlementJob).where(SettlementJob.trade_id == trade_id)
    )
    assert job is not None
    job.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    # If settlement quote unavailable for 3 attempts -> moves to SETTLEMENT_REVIEW
    with patch.object(
        CoinbasePublicCryptoProvider, "get_quote", new=AsyncMock(return_value=None)
    ):
        for _ in range(3):
            await SettlementService(db_session).process_due_jobs()

    trade = db_session.get(Trade, trade_id)
    assert trade is not None
    assert trade.status == "SETTLEMENT_REVIEW"
    assert trade.settlement_price is None
