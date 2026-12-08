"""PRD 08 trading panel, order configuration, payout, preview, handoff, and security tests."""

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
from app.models.trading import DemoOrderRequest, Trade, TradeContractConfig
from app.services.authentication.auth_service import login_attempt_tracker


def _setup_user_with_demo(
    client: TestClient, email: str
) -> tuple[int, str, int]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Order Config Tester",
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
    assert (
        client.post("/api/v1/auth/verify-email", json={"token": token}).status_code
        == 200
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!123"},
    )
    access = login.json()["access_token"]
    acc = client.post(
        "/api/v1/accounts/demo",
        headers={"Authorization": f"Bearer {access}"},
        json={"currency": "USD"},
    )
    assert acc.status_code == 201
    return uid, access, acc.json()["id"]


def _btc_quote(price: str = "95000.00", age_seconds: int = 0) -> StandardizedQuote:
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


def test_prd08_trading_config_account_and_payout_variants(
    client: TestClient, db_session: Session
) -> None:
    _uid, access, account_id = _setup_user_with_demo(client, "prd08_cfg@example.com")
    headers = {"Authorization": f"Bearer {access}"}

    cfg = client.get("/api/v1/trading/config")
    assert cfg.status_code == 200
    cfg_data = cfg.json()
    assert cfg_data["demo_trading_enabled"] is True
    assert cfg_data["real_trading_enabled"] is False
    assert 60 in cfg_data["supported_expiries"]
    assert cfg_data["suggested_amounts"] == [100, 250, 500, 1000]

    acc_info = client.get("/api/v1/trading/account", headers=headers)
    assert acc_info.status_code == 200
    assert acc_info.json()["has_active_account"] is True
    assert acc_info.json()["active_account"]["id"] == account_id
    assert acc_info.json()["real_account_enabled"] is False

    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    otc = next(a for a in assets if a["market_type"] == "OTC")

    # Asset configuration & payout
    asset_cfg = client.get(f"/api/v1/trading/assets/{btc['id']}/configuration")
    assert asset_cfg.status_code == 200
    assert asset_cfg.json()["symbol"] == "BTC/USD"
    assert asset_cfg.json()["payout_available"] is True
    assert Decimal(asset_cfg.json()["payout_percentage"]) == Decimal("85.00")

    # Override payout for specific expiry via TradeContractConfig (e.g., 300s -> 92%)
    db_session.add(
        TradeContractConfig(
            asset_id=btc["id"],
            market_type="LIVE",
            account_type="DEMO",
            expiry_duration=300,
            payout_percentage=Decimal("92.00"),
            minimum_amount=Decimal("5.00"),
            maximum_amount=Decimal("500.00"),
            draw_policy="REFUND_STAKE",
            enabled=True,
        )
    )
    db_session.commit()

    p60 = client.get(
        f"/api/v1/trading/assets/{btc['id']}/payout",
        params={"expiry_seconds": 60, "market_mode": "LIVE"},
    )
    assert p60.status_code == 200
    assert Decimal(p60.json()["payout_percentage"]) == Decimal("85.00")

    p300 = client.get(
        f"/api/v1/trading/assets/{btc['id']}/payout",
        params={"expiry_seconds": 300, "market_mode": "LIVE"},
    )
    assert p300.status_code == 200
    assert Decimal(p300.json()["payout_percentage"]) == Decimal("92.00")

    # Missing payout on unavailable OTC returns payout_available=False (never fabricated)
    p_otc = client.get(
        f"/api/v1/trading/assets/{otc['id']}/payout",
        params={"market_mode": "OTC"},
    )
    assert p_otc.status_code == 200
    assert p_otc.json()["payout_available"] is False
    assert p_otc.json()["payout_percentage"] is None

    # Market mode mismatch rejected
    mismatch = client.get(
        f"/api/v1/trading/assets/{btc['id']}/payout",
        params={"market_mode": "OTC"},
    )
    assert mismatch.status_code == 422

    # REAL account payout query reports blocked
    p_real = client.get(
        f"/api/v1/trading/assets/{btc['id']}/payout",
        params={"account_type": "REAL"},
    )
    assert p_real.status_code == 200
    assert p_real.json()["payout_available"] is False


@pytest.mark.asyncio
async def test_prd08_order_preview_validation_amount_expiry_and_payout(
    client: TestClient, db_session: Session
) -> None:
    uid, access, account_id = _setup_user_with_demo(client, "prd08_prev@example.com")
    headers = {"Authorization": f"Bearer {access}"}
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        # 1. Valid CALL preview -> 100 @ 85% -> profit 85.00, return 185.00
        ok = client.post(
            "/api/v1/trading/orders/preview",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
            },
        )
        assert ok.status_code == 200, ok.text
        body = ok.json()
        assert body["valid"] is True
        assert body["can_execute_demo"] is True
        assert body["direction"] == "CALL"
        assert Decimal(body["payout_percentage"]) == Decimal("85.00")
        assert Decimal(body["potential_profit"]) == Decimal("85.00000000")
        assert Decimal(body["potential_return"]) == Decimal("185.00000000")
        assert Decimal(body["reference_price"]) == Decimal("95000.00")

        # Confirm preview created zero trades and left balance untouched
        assert len(db_session.scalars(select(Trade).where(Trade.user_id == uid)).all()) == 0

        # 2. Zero & Negative amounts rejected in preview
        for bad_amt in ("0", "-10"):
            r = client.post(
                "/api/v1/trading/orders/preview",
                headers=headers,
                json={
                    "account_id": account_id,
                    "asset_id": btc["id"],
                    "market_mode": "LIVE",
                    "direction": "PUT",
                    "amount": bad_amt,
                    "expiry_seconds": 60,
                },
            )
            assert r.status_code == 200
            assert r.json()["can_execute_demo"] is False
            assert r.json()["validation_errors"]

        # 3. Excessive decimal precision (3 decimals) rejected
        prec = client.post(
            "/api/v1/trading/orders/preview",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "10.125",
                "expiry_seconds": 60,
            },
        )
        assert prec.status_code == 200
        assert prec.json()["can_execute_demo"] is False
        assert any("decimal" in e.lower() for e in prec.json()["validation_errors"])

        # 4. Non-numeric amount -> 422 Pydantic
        bad_txt = client.post(
            "/api/v1/trading/orders/preview",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "abc",
                "expiry_seconds": 60,
            },
        )
        assert bad_txt.status_code == 422

        # 5. Below min & above max rejected
        low = client.post(
            "/api/v1/trading/orders/preview",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "0.50",
                "expiry_seconds": 60,
            },
        )
        assert low.json()["can_execute_demo"] is False

        high = client.post(
            "/api/v1/trading/orders/preview",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "5000.00",
                "expiry_seconds": 60,
            },
        )
        assert high.json()["can_execute_demo"] is False

        # 6. Unsupported expiry rejected
        bad_exp = client.post(
            "/api/v1/trading/orders/preview",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 45,
            },
        )
        assert bad_exp.json()["can_execute_demo"] is False
        assert any("expiry" in e.lower() for e in bad_exp.json()["validation_errors"])


@pytest.mark.asyncio
async def test_prd08_demo_handoff_idempotency_and_security_isolation(
    client: TestClient, db_session: Session
) -> None:
    u1, h1_tok, acc1 = _setup_user_with_demo(client, "prd08_sec1@example.com")
    _u2, h2_tok, acc2 = _setup_user_with_demo(client, "prd08_sec2@example.com")
    h1 = {"Authorization": f"Bearer {h1_tok}"}
    h2 = {"Authorization": f"Bearer {h2_tok}"}

    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    # Unauthenticated blocked
    assert (
        client.post(
            "/api/v1/trading/demo/orders",
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd08-unauth-1",
            },
        ).status_code
        == 401
    )

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        # Forged payout / forged balance in body are ignored cleanly; authoritative server values apply
        created = client.post(
            "/api/v1/trading/demo/orders",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd08-handoff-001",
                "payout_percentage": "999.00",
                "balance": "9999999.00",
                "entry_price": "1.00",
            },
        )
        assert created.status_code == 201, created.text
        data = created.json()
        assert data["status"] == "HANDED_OFF"
        assert Decimal(data["trade"]["payout_percentage"]) == Decimal("85.00")
        assert Decimal(data["trade"]["entry_price"]) == Decimal("95000.00")

        # Duplicate idempotency key returns identical handoff without double debit
        replay = client.post(
            "/api/v1/trading/demo/orders",
            headers=h1,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd08-handoff-001",
            },
        )
        assert replay.status_code == 201
        assert replay.json()["order_request_id"] == data["order_request_id"]
        assert replay.json()["trade"]["id"] == data["trade"]["id"]

        # Verify balance debited exactly once (10000 - 100 = 9900)
        bal = client.get(f"/api/v1/accounts/{acc1}/balance", headers=h1).json()
        assert Decimal(bal["balance"]) == Decimal("9900.00000000")

        # Verify DemoOrderRequest persisted
        req_rows = db_session.scalars(
            select(DemoOrderRequest).where(DemoOrderRequest.user_id == u1)
        ).all()
        assert len(req_rows) == 1
        assert req_rows[0].trade_id == data["trade"]["id"]

        # Unauthorized cross-user account access -> 403
        cross = client.post(
            "/api/v1/trading/demo/orders",
            headers=h2,
            json={
                "account_id": acc1,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd08-cross-acc",
            },
        )
        assert cross.status_code == 403

        # REAL account execution disabled -> 403
        real_acc = Account(
            user_id=u1,
            account_number="REAL-PRD08-1",
            account_type="REAL",
            currency="USD",
            balance=Decimal("5000.00"),
            status="ACTIVE",
            is_active=False,
            is_default=False,
            real_trading_enabled=False,
        )
        db_session.add(real_acc)
        db_session.commit()

        real_preview = client.post(
            "/api/v1/trading/orders/preview",
            headers=h1,
            json={
                "account_id": real_acc.id,
                "asset_id": btc["id"],
                "market_mode": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
            },
        )
        assert real_preview.status_code == 200
        assert real_preview.json()["can_execute_demo"] is False
        assert real_preview.json()["account_type"] == "REAL"

        real_submit = client.post(
            "/api/v1/trading/demo/orders",
            headers=h1,
            json={
                "account_id": real_acc.id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd08-real-blocked",
            },
        )
        assert real_submit.status_code == 403

        # Invalid asset ID -> 404
        assert (
            client.post(
                "/api/v1/trading/orders/preview",
                headers=h1,
                json={
                    "account_id": acc1,
                    "asset_id": 999999,
                    "market_mode": "LIVE",
                    "direction": "CALL",
                    "amount": "10.00",
                    "expiry_seconds": 60,
                },
            ).status_code
            == 404
        )
