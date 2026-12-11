"""Clock-based fixed expiry boundary, server authority, and API tests."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.expiry_service import ExpiryService


@pytest.mark.parametrize(
    ("sec", "expected_min", "expected_window"),
    [
        (1, 30, "WINDOW_A"),
        (15, 30, "WINDOW_A"),
        (29, 30, "WINDOW_A"),
        (30, 31, "WINDOW_B"),
        (45, 31, "WINDOW_B"),
        (59, 31, "WINDOW_B"),
    ],
)
def test_clock_expiry_minute_4_29_boundaries(
    sec: int, expected_min: int, expected_window: str
) -> None:
    entry = datetime(2026, 12, 11, 4, 29, sec, tzinfo=timezone.utc)
    expiry, window, duration = ExpiryService.compute_clock_expiry(entry)
    assert window == expected_window
    assert expiry == datetime(2026, 12, 11, 4, expected_min, 0, tzinfo=timezone.utc)
    assert duration == int((expiry - entry).total_seconds())


def test_clock_expiry_exact_4_30_00_boundary() -> None:
    entry = datetime(2026, 12, 11, 4, 30, 0, tzinfo=timezone.utc)
    expiry, window, duration = ExpiryService.compute_clock_expiry(entry)
    assert window == "WINDOW_A"
    assert expiry == datetime(2026, 12, 11, 4, 31, 0, tzinfo=timezone.utc)
    assert duration == 60


def test_clock_expiry_2m_and_5m_configurable_rules() -> None:
    # 2m mode: 04:28:15 has 105s (>=60s) to 04:30:00 -> WINDOW_A
    e2_a = datetime(2026, 12, 11, 4, 28, 15, tzinfo=timezone.utc)
    exp2_a, win2_a, _ = ExpiryService.compute_clock_expiry(e2_a, duration_seconds=120)
    assert win2_a == "WINDOW_A"
    assert exp2_a == datetime(2026, 12, 11, 4, 30, 0, tzinfo=timezone.utc)

    # 2m mode: 04:29:15 has 45s (<60s) to 04:30:00 -> rolls to 04:32:00 (WINDOW_B)
    e2_b = datetime(2026, 12, 11, 4, 29, 15, tzinfo=timezone.utc)
    exp2_b, win2_b, _ = ExpiryService.compute_clock_expiry(e2_b, duration_seconds=120)
    assert win2_b == "WINDOW_B"
    assert exp2_b == datetime(2026, 12, 11, 4, 32, 0, tzinfo=timezone.utc)

    # 5m mode: 04:26:00 has 240s (>=150s) to 04:30:00 -> WINDOW_A
    e5_a = datetime(2026, 12, 11, 4, 26, 0, tzinfo=timezone.utc)
    exp5_a, win5_a, _ = ExpiryService.compute_clock_expiry(e5_a, duration_seconds=300)
    assert win5_a == "WINDOW_A"
    assert exp5_a == datetime(2026, 12, 11, 4, 30, 0, tzinfo=timezone.utc)

    # 5m mode: 04:28:00 has 120s (<150s) to 04:30:00 -> rolls to 04:35:00 (WINDOW_B)
    e5_b = datetime(2026, 12, 11, 4, 28, 0, tzinfo=timezone.utc)
    exp5_b, win5_b, _ = ExpiryService.compute_clock_expiry(e5_b, duration_seconds=300)
    assert win5_b == "WINDOW_B"
    assert exp5_b == datetime(2026, 12, 11, 4, 35, 0, tzinfo=timezone.utc)


def test_clock_endpoint_and_trade_execution_rules(client: TestClient) -> None:
    clock_resp = client.get("/api/v1/trading/clock")
    assert clock_resp.status_code == 200
    c_data = clock_resp.json()
    assert c_data["window"] in {"WINDOW_A", "WINDOW_B"}
    assert c_data["expiry_timestamp"].endswith(("Z", "+00:00"))

    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Clock Trader",
            "email": "clocktrader@example.com",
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
        json={"email": "clocktrader@example.com", "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    acct_resp = client.post("/api/v1/accounts/demo", headers=headers, json={})
    assert acct_resp.status_code == 201, acct_resp.text
    acct = acct_resp.json()
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(
            side_effect=lambda _sym: StandardizedQuote(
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
        # Stale client timestamp (>30s) must be rejected
        stale_resp = client.post(
            "/api/v1/trading/demo/orders",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "5.00",
                "expiry_seconds": 60,
                "expiry_mode": "CLOCK",
                "client_request_timestamp": "2020-01-01T00:00:00Z",
                "idempotency_key": "clock-stale-1",
            },
        )
        assert stale_resp.status_code == 422

        # Valid CLOCK mode CALL & PUT + idempotency replay
        for direction, idem in [("CALL", "clock-call-1"), ("PUT", "clock-put-1")]:
            now_iso = datetime.now(timezone.utc).isoformat()
            payload = {
                "account_id": acct["id"],
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": direction,
                "amount": "5.00",
                "expiry_seconds": 60,
                "expiry_mode": "CLOCK",
                "client_request_timestamp": now_iso,
                "idempotency_key": idem,
            }
            r1 = client.post("/api/v1/trading/demo/orders", headers=headers, json=payload)
            assert r1.status_code == 201, r1.text
            r2 = client.post("/api/v1/trading/demo/orders", headers=headers, json=payload)
            assert r2.status_code == 201
            assert r1.json()["trade"]["id"] == r2.json()["trade"]["id"]
            exp_dt = datetime.fromisoformat(
                r1.json()["trade"]["expiry_timestamp"].replace("Z", "+00:00")
            )
            assert exp_dt.second == 0
            assert exp_dt.microsecond == 0
