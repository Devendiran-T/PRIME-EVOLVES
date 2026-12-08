"""PRD 19 Investment Amount, Capital Percentage & Payout Management backend tests."""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.models.account import Account
from app.models.trading import Trade
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.trading.settlement_service import SettlementService


def _setup_trader(client: TestClient, email: str, currency: str = "USD") -> tuple[int, str, int]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Investment Tester",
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
        json={"currency": currency},
    )
    assert acc.status_code == 201
    return uid, access, acc.json()["id"]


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


def test_default_dollar_investment_records_capital_pct_and_payout(
    client: TestClient, db_session: Session
) -> None:
    _uid, access, account_id = _setup_trader(client, "prd19_default@example.com", "USD")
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
                "amount": "1.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd19-default-1usd-001",
            },
        )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert Decimal(data["amount"]) == Decimal("1.00")
    assert Decimal(data["payout_percentage"]) == Decimal("85.00")
    assert Decimal(data["capital_percentage"]) == Decimal("0.0100")
    assert Decimal(data["potential_profit"]) == Decimal("0.85")
    assert Decimal(data["expected_return"]) == Decimal("1.85")

    trade = db_session.scalar(select(Trade).where(Trade.id == data["id"]))
    assert trade is not None
    assert trade.capital_percentage == Decimal("0.0100")
    assert trade.potential_profit == Decimal("0.85000000")
    assert trade.expected_return == Decimal("1.85000000")


def test_capital_percentage_and_validation_rules(
    client: TestClient, db_session: Session
) -> None:
    _uid, access, account_id = _setup_trader(client, "prd19_pct@example.com", "USD")
    headers = {"Authorization": f"Bearer {access}"}
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    # Reject > available balance
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        over_resp = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "15000.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd19-over-001",
            },
        )
    assert over_resp.status_code in (400, 422)

    # Reject > 2 decimal places
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        prec_resp = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "10.123",
                "expiry_seconds": 60,
                "idempotency_key": "prd19-prec-001",
            },
        )
    assert prec_resp.status_code in (400, 422)

    # 10% of 10,000.00 USD = 1,000.00 USD
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        pct_resp = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "PUT",
                "amount": "1000.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd19-10pct-001",
            },
        )
    assert pct_resp.status_code == 201, pct_resp.text
    data = pct_resp.json()
    assert Decimal(data["capital_percentage"]) == Decimal("10.0000")
    assert Decimal(data["potential_profit"]) == Decimal("850.00")
    assert Decimal(data["expected_return"]) == Decimal("1850.00")


def test_inr_account_keeps_inr_currency_without_conversion(
    client: TestClient,
) -> None:
    _uid, access, account_id = _setup_trader(client, "prd19_inr@example.com", "INR")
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
                "idempotency_key": "prd19-inr-10-001",
            },
        )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["currency"] == "INR"
    assert Decimal(data["amount"]) == Decimal("10.00")
    assert Decimal(data["potential_profit"]) == Decimal("8.50")
    assert Decimal(data["expected_return"]) == Decimal("18.50")


@pytest.mark.asyncio
async def test_win_and_loss_settlement_atomic_balance(
    client: TestClient, db_session: Session
) -> None:
    _uid, access, account_id = _setup_trader(client, "prd19_settle@example.com", "USD")
    headers = {"Authorization": f"Bearer {access}"}
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        win_trade = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "100.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd19-win-settle-001",
            },
        ).json()

    acct = db_session.get(Account, account_id)
    assert acct is not None
    assert acct.balance == Decimal("9900.00")

    settlement_service = SettlementService(db_session)
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95100.00")),
    ):
        settled = await settlement_service.settle_trade(win_trade["id"])
    assert settled is not None
    assert settled.result == "WIN"
    assert Decimal(settled.total_return or 0) == Decimal("185.00")

    db_session.refresh(acct)
    assert acct.balance == Decimal("10085.00")

    # Place a second trade that loses -> stake is NOT returned
    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("95000.00")),
    ):
        loss_trade = client.post(
            "/api/v1/trades",
            headers=headers,
            json={
                "account_id": account_id,
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "direction": "CALL",
                "amount": "85.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd19-loss-settle-002",
            },
        ).json()

    with patch.object(
        CoinbasePublicCryptoProvider,
        "get_quote",
        new=AsyncMock(return_value=_btc_quote("94900.00")),
    ):
        settled_loss = await settlement_service.settle_trade(loss_trade["id"])
    assert settled_loss is not None
    assert settled_loss.result == "LOSS"
    assert Decimal(settled_loss.total_return or 0) == Decimal("0.00")

    db_session.refresh(acct)
    assert acct.balance == Decimal("10000.00")
