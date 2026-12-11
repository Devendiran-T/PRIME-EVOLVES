"""Ultra-low-latency trade entry, idempotency, provider timeout, and latency telemetry tests."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.latency_tracker import execution_latency_tracker


def _setup_demo_trader(client: TestClient, email: str) -> tuple[dict[str, str], dict, int]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Latency Trader",
            "email": email,
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "United Kingdom",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    tok = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": tok}).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    acct = client.post("/api/v1/accounts/demo", headers=headers, json={}).json()
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    return headers, acct, btc["id"]


def test_fast_repeated_calls_same_idempotency_key_no_duplicate_debit(
    client: TestClient,
) -> None:
    execution_latency_tracker.clear()
    headers, acct, btc_id = _setup_demo_trader(client, "fastrepeat@example.com")
    initial_balance = Decimal(str(acct["balance"]))

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(
            return_value=StandardizedQuote(
                symbol="BTC/USD",
                category="CRYPTO",
                market_type="LIVE",
                provider="crypto_primary",
                price=Decimal("95000.00"),
                bid=Decimal("94999.00"),
                ask=Decimal("95001.00"),
                timestamp=datetime.now(timezone.utc),
                status="CONNECTED",
                is_stale=False,
            )
        ),
    ):
        payload = {
            "account_id": acct["id"],
            "asset_id": btc_id,
            "market_type": "LIVE",
            "direction": "CALL",
            "amount": "25.00",
            "expiry_seconds": 60,
            "idempotency_key": "fast-repeat-key-001",
        }
        r1 = client.post("/api/v1/trading/demo/orders", headers=headers, json=payload)
        r2 = client.post("/api/v1/trading/demo/orders", headers=headers, json=payload)
        assert r1.status_code == 201, r1.text
        assert r2.status_code == 201, r2.text
        assert r1.json()["trade"]["public_trade_id"] == r2.json()["trade"]["public_trade_id"]

    acct_after = client.get("/api/v1/accounts/active", headers=headers).json()
    assert Decimal(str(acct_after["balance"])) == initial_balance - Decimal("25.00")

    summary = execution_latency_tracker.summary()
    assert summary["sample_count"] >= 1
    assert summary["avg_total_ms"] > 0


def test_provider_timeout_rejects_cleanly_without_balance_debit(
    client: TestClient,
) -> None:
    headers, acct, btc_id = _setup_demo_trader(client, "timeouttrader@example.com")
    initial_balance = Decimal(str(acct["balance"]))

    async def _slow_timeout(_self, _sym: str):
        await asyncio.sleep(0.01)
        return None

    with patch.object(CoinbasePublicCryptoProvider, "get_quote", new=_slow_timeout):
        resp = client.post(
            "/api/v1/trading/demo/orders",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc_id,
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "50.00",
                "expiry_seconds": 60,
                "idempotency_key": "timeout-key-001",
            },
        )
        assert resp.status_code in {422, 503}

    acct_after = client.get("/api/v1/accounts/active", headers=headers).json()
    assert Decimal(str(acct_after["balance"])) == initial_balance


def test_simultaneous_call_and_put_record_latency_traces(
    client: TestClient,
) -> None:
    execution_latency_tracker.clear()
    headers, acct, btc_id = _setup_demo_trader(client, "simultrader@example.com")
    initial_balance = Decimal(str(acct["balance"]))

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(
            side_effect=lambda _sym: StandardizedQuote(
                symbol="BTC/USD",
                category="CRYPTO",
                market_type="LIVE",
                provider="crypto_primary",
                price=Decimal("95123.45"),
                bid=Decimal("95122.00"),
                ask=Decimal("95124.00"),
                timestamp=datetime.now(timezone.utc),
                status="CONNECTED",
                is_stale=False,
            )
        ),
    ):
        r_call = client.post(
            "/api/v1/trading/demo/orders",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc_id,
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.00",
                "expiry_seconds": 60,
                "idempotency_key": "simul-call-001",
            },
        )
        r_put = client.post(
            "/api/v1/trading/demo/orders",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc_id,
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "15.00",
                "expiry_seconds": 60,
                "idempotency_key": "simul-put-001",
            },
        )
        assert r_call.status_code == 201
        assert r_put.status_code == 201
        assert r_call.json()["trade"]["public_trade_id"] != r_put.json()["trade"]["public_trade_id"]

    acct_after = client.get("/api/v1/accounts/active", headers=headers).json()
    assert Decimal(str(acct_after["balance"])) == initial_balance - Decimal("25.00")

    summary = execution_latency_tracker.summary()
    assert summary["sample_count"] == 2
    assert len(summary["recent_traces"]) == 2
    assert "p99_total_ms" in summary


def test_execute_endpoint_and_conflicting_idempotency_key_rejection(
    client: TestClient,
) -> None:
    execution_latency_tracker.clear()
    headers, acct, btc_id = _setup_demo_trader(client, "execconflict@example.com")

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(
            side_effect=lambda _sym: StandardizedQuote(
                symbol="BTC/USD",
                category="CRYPTO",
                market_type="LIVE",
                provider="crypto_primary",
                price=Decimal("95200.00"),
                bid=Decimal("95199.00"),
                ask=Decimal("95201.00"),
                timestamp=datetime.now(timezone.utc),
                status="CONNECTED",
                is_stale=False,
            )
        ),
    ):
        r1 = client.post(
            "/api/v1/trades/execute",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc_id,
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "20.00",
                "expiry_seconds": 60,
                "idempotency_key": "exec-key-001",
            },
        )
        assert r1.status_code == 201, r1.text

        # Conflicting reuse with different direction must be rejected
        conflict = client.post(
            "/api/v1/trades/execute",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc_id,
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "20.00",
                "expiry_seconds": 60,
                "idempotency_key": "exec-key-001",
            },
        )
        assert conflict.status_code == 422
        assert execution_latency_tracker.summary()["rejection_count"] >= 1
