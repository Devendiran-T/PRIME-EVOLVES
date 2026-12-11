"""Trade lifecycle, RESULT_PENDING retry/escalation, and idempotent settlement tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.models.trading import SettlementJob, Trade
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.settlement_service import MAX_SETTLEMENT_ATTEMPTS, SettlementService
from app.services.trading.trade_state_service import TradeStateService


@pytest.mark.asyncio
async def test_result_pending_escalates_to_settlement_review_without_fake_outcome(
    client: TestClient,
    db_session: Session,
) -> None:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lifecycle Trader",
            "email": "lifecycle@example.com",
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
        json={"email": "lifecycle@example.com", "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    acct = client.post("/api/v1/accounts/demo", headers=headers, json={}).json()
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
        resp = client.post(
            "/api/v1/trades/execute",
            headers=headers,
            json={
                "account_id": acct["id"],
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "20.00",
                "expiry_seconds": 60,
                "idempotency_key": "lifecycle-pending-001",
            },
        )
        assert resp.status_code == 201
        trade_id = resp.json()["id"]

    # Simulate expiry reached while provider quote is unavailable
    trade = db_session.get(Trade, trade_id)
    assert trade is not None
    trade.expiry_timestamp = datetime.now(timezone.utc) - timedelta(seconds=5)
    job = db_session.scalar(select(SettlementJob).where(SettlementJob.trade_id == trade_id))
    if job:
        job.scheduled_at = trade.expiry_timestamp
    db_session.commit()

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=None),
    ):
        svc = SettlementService(db_session)
        # First failure -> RESULT_PENDING (never auto-marked WON/LOST)
        t1 = await svc.settle_trade(trade_id)
        assert t1 is not None
        assert t1.status == "RESULT_PENDING"
        assert t1.result is None

        # Exhaust remaining attempts -> SETTLEMENT_REVIEW
        for _ in range(MAX_SETTLEMENT_ATTEMPTS - 1):
            t1 = await svc.settle_trade(trade_id)
        assert t1 is not None
        assert t1.status == "SETTLEMENT_REVIEW"
        assert t1.result is None


def test_invalid_state_transition_rejected(db_session: Session) -> None:
    svc = TradeStateService(db_session)
    dummy = Trade(
        public_trade_id="TRD-DUMMY01",
        user_id=1,
        account_id=1,
        asset_id=1,
        provider_id=1,
        account_type="DEMO",
        market_type="LIVE",
        direction="CALL",
        amount=Decimal("10.00"),
        currency="USD",
        payout_percentage=Decimal("85.00"),
        capital_percentage=Decimal("1.0000"),
        potential_profit=Decimal("8.50"),
        expected_return=Decimal("18.50"),
        entry_price=Decimal("1.10000"),
        entry_timestamp=datetime.now(timezone.utc),
        expiry_duration=60,
        expiry_timestamp=datetime.now(timezone.utc) + timedelta(seconds=60),
        status="REJECTED",
        idempotency_key="dummy-key-01",
    )
    with pytest.raises(Exception):
        svc.transition(dummy, "WON", event_type="INVALID")
