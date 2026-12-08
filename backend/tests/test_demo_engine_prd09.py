"""PRD 09 Demo Trading Execution Engine comprehensive backend tests."""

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
from app.models.trading import SettlementJob, Trade
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.settlement_service import SettlementService


def _register_and_login(client: TestClient, email: str) -> tuple[int, str]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Demo Engine Trader",
            "email": email,
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "United Kingdom",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    uid = reg.json()["user_id"]
    token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!123"},
    )
    assert login.status_code == 200
    return uid, login.json()["access_token"]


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


def test_prd09_demo_account_init_idempotency_and_isolation(client: TestClient) -> None:
    _u1, tok1 = _register_and_login(client, "prd09_acc1@example.com")
    _u2, tok2 = _register_and_login(client, "prd09_acc2@example.com")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    # Unauthenticated blocked
    assert client.get("/api/v1/demo/account").status_code == 401

    # Initialize demo account
    init1 = client.post("/api/v1/demo/account/initialize", headers=h1, json={"currency": "USD"})
    assert init1.status_code == 201
    d1 = init1.json()
    assert d1["account_type"] == "DEMO"
    assert Decimal(d1["available_balance"]) == Decimal("10000.00000000")
    assert Decimal(d1["reserved_balance"]) == Decimal("0.00000000")
    assert d1["real_trading_enabled"] is False

    # Repeat initialize is idempotent (prevents duplicate demo account)
    init1_again = client.post("/api/v1/demo/account/initialize", headers=h1, json={"currency": "USD"})
    assert init1_again.status_code == 201
    assert init1_again.json()["account_id"] == d1["account_id"]

    # Second user gets isolated account
    init2 = client.post("/api/v1/demo/account/initialize", headers=h2, json={"currency": "USD"})
    assert init2.status_code == 201
    assert init2.json()["account_id"] != d1["account_id"]


@pytest.mark.asyncio
async def test_prd09_execution_settlement_tie_refund_ledger_and_multi_expiry(
    client: TestClient, db_session: Session
) -> None:
    _u1, tok1 = _register_and_login(client, "prd09_exec1@example.com")
    _u2, tok2 = _register_and_login(client, "prd09_exec2@example.com")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    acc1 = client.post("/api/v1/demo/account/initialize", headers=h1, json={"currency": "USD"}).json()["account_id"]
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    otc = next(a for a in assets if a["market_type"] == "OTC")

    # Place 3 simultaneous trades: CALL (win), PUT (lose), CALL (tie refund)
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(side_effect=lambda *_a, **_kw: _btc_quote("95000.00")),
    ):
        t_win = client.post(
            "/api/v1/demo/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd09-t-win",
            },
        )
        assert t_win.status_code == 201, t_win.text
        win_id = t_win.json()["id"]

        # Duplicate idempotency key returns identical trade without double debit
        t_win_replay = client.post(
            "/api/v1/demo/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd09-t-win",
            },
        )
        assert t_win_replay.status_code == 201
        assert t_win_replay.json()["id"] == win_id

        t_loss = client.post(
            "/api/v1/demo/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "50.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd09-t-loss",
            },
        )
        assert t_loss.status_code == 201, t_loss.text
        loss_id = t_loss.json()["id"]

        t_draw = client.post(
            "/api/v1/demo/trades",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "40.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd09-t-draw",
            },
        )
        assert t_draw.status_code == 201
        draw_id = t_draw.json()["id"]

        # OTC unavailable feed rejected (never substitutes LIVE prices)
        assert (
            client.post(
                "/api/v1/demo/trades",
                headers=h1,
                json={
                    "account_id": acc1,
                    "asset_id": otc["id"],
                    "market_type": "OTC",
                    "direction": "CALL",
                    "amount": "10.00",
                    "expiry_seconds": 60,
                    "idempotency_key": "prd09-otc-fail",
                },
            ).status_code
            == 422
        )

    # Check open trades, status, timeline, and reserved balance (10000 - 190 = 9810, reserved = 190)
    acc_mid = client.get("/api/v1/demo/account", headers=h1).json()
    assert Decimal(acc_mid["available_balance"]) == Decimal("9810.00000000")
    assert Decimal(acc_mid["reserved_balance"]) == Decimal("190.00000000")
    assert Decimal(acc_mid["total_balance"]) == Decimal("10000.00000000")
    assert acc_mid["open_trade_count"] == 3

    open_list = client.get("/api/v1/demo/trades/open", headers=h1).json()
    assert open_list["total"] == 3

    status_res = client.get(f"/api/v1/demo/trades/{win_id}/status", headers=h1)
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "OPEN"
    assert status_res.json()["remaining_seconds"] >= 0

    timeline_res = client.get(f"/api/v1/demo/trades/{win_id}/timeline", headers=h1)
    assert timeline_res.status_code == 200
    assert len(timeline_res.json()["events"]) >= 1
    assert len(timeline_res.json()["snapshots"]) == 1

    # Cross-user security check
    assert client.get(f"/api/v1/demo/trades/{win_id}", headers=h2).status_code == 403
    assert client.get(f"/api/v1/demo/trades/{win_id}/status", headers=h2).status_code == 403

    # Expire win_id & loss_id simultaneously -> settle at 95200.00 (CALL wins +85, PUT loses -50)
    for tid in (win_id, loss_id):
        job = db_session.scalar(select(SettlementJob).where(SettlementJob.trade_id == tid))
        assert job is not None
        job.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(side_effect=lambda *_a, **_kw: _btc_quote("95200.00")),
    ):
        settled_count = await SettlementService(db_session).process_due_jobs()
        assert settled_count == 2
        # Duplicate settlement attempt must NOT double credit
        await SettlementService(db_session).settle_trade(win_id)

    # Expire draw_id -> settle at exact entry price 95000.00 -> DRAW refund (+40 stake back)
    draw_job = db_session.scalar(select(SettlementJob).where(SettlementJob.trade_id == draw_id))
    assert draw_job is not None
    draw_job.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(side_effect=lambda *_a, **_kw: _btc_quote("95000.00")),
    ):
        await SettlementService(db_session).process_due_jobs()

    # Final balance check:
    # Start: 10000
    # -100 + 185 = +85 (win)
    # -50 + 0 = -50 (loss)
    # -40 + 40 = 0 (draw refund)
    # Final = 10035.00
    acc_end = client.get("/api/v1/demo/account", headers=h1).json()
    assert Decimal(acc_end["available_balance"]) == Decimal("10035.00000000")
    assert Decimal(acc_end["reserved_balance"]) == Decimal("0.00000000")
    assert acc_end["open_trade_count"] == 0
    assert acc_end["completed_trade_count"] == 3

    # Full detail & ledger references check
    win_detail = client.get(f"/api/v1/demo/history/{win_id}", headers=h1).json()
    assert win_detail["result"] == "WIN"
    assert Decimal(win_detail["profit_loss"]) == Decimal("85.00000000")
    assert len(win_detail["snapshots"]) == 2
    assert len(win_detail["ledger_entries"]) == 2

    # History filters check
    won_only = client.get("/api/v1/demo/history", headers=h1, params={"status": "WON"}).json()
    assert won_only["total"] == 1
    refunded_only = client.get("/api/v1/demo/history", headers=h1, params={"status": "REFUNDED"}).json()
    assert refunded_only["total"] == 1
    assert refunded_only["items"][0]["id"] == draw_id

    # Ledger entries persisted cleanly
    ledger = client.get("/api/v1/demo/account/ledger", headers=h1).json()
    assert ledger["total"] == 5  # 3 debits + 1 win credit + 1 draw refund

    # REAL account execution rejected cleanly
    real_acc = Account(
        user_id=_u1,
        account_number="REAL-PRD09-1",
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
            "/api/v1/demo/trades",
            headers=h1,
            json={
                "account_id": real_acc.id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd09-real-blocked",
            },
        ).status_code
        == 403
    )
