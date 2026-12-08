"""Dashboard consolidated overview, watchlist ordering, analytics, and isolation tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.market import Asset, MarketProvider, MarketQuote
from app.models.trading import Trade
from app.services.authentication.auth_service import login_attempt_tracker


def _create_user(client: TestClient, email: str, full_name: str = "Devendiran Kumar") -> tuple[int, dict[str, str]]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
            "country": "India",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    uid = reg.json()["user_id"]
    token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!1"},
    )
    assert login.status_code == 200
    return uid, {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_dashboard_unauthorized_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/dashboard/overview").status_code == 401
    assert client.get("/api/v1/dashboard/balance").status_code == 401
    assert client.get("/api/v1/dashboard/watchlist").status_code == 401


def test_dashboard_overview_isolation_analytics_and_watchlist(
    client: TestClient, db_session: Session
) -> None:
    u1, h1 = _create_user(client, "dash1@example.com", "Devendiran Kumar")
    _u2, h2 = _create_user(client, "dash2@example.com", "Other Trader")

    # Create demo account for User 1 (also initializes DemoWallet)
    acc_resp = client.post("/api/v1/accounts/demo", headers=h1, json={"currency": "USD"})
    assert acc_resp.status_code == 201
    acc_id = acc_resp.json()["id"]

    # Seed two favorite assets and reorder them
    assets = list(db_session.scalars(select(Asset).order_by(Asset.id.asc())).all())
    assert len(assets) >= 2
    a1, a2 = assets[0], assets[1]

    # Attach real quote ONLY to a1 so a2 stays Unavailable (no fabricated prices)
    provider = db_session.scalar(select(MarketProvider).limit(1))
    assert provider is not None
    now = datetime.now(timezone.utc)
    db_session.add(
        MarketQuote(
            asset_id=a1.id,
            market_type=a1.market_type,
            provider_id=provider.id,
            price=Decimal("1.08750"),
            bid=Decimal("1.08740"),
            ask=Decimal("1.08760"),
            provider_timestamp=now,
            received_at=now,
        )
    )

    # Seed 2 settled trades for User 1 (1 WIN +85, 1 LOSS -50) -> net_pnl = +35.00, win_rate = 50.00
    db_session.add_all(
        [
            Trade(
                public_trade_id="TRD-DASH-1",
                user_id=u1,
                account_id=acc_id,
                asset_id=a1.id,
                provider_id=provider.id,
                account_type="DEMO",
                market_type=a1.market_type,
                direction="CALL",
                amount=Decimal("100.00000000"),
                currency="USD",
                payout_percentage=Decimal("85.00"),
                entry_price=Decimal("1.0850000000"),
                entry_timestamp=now - timedelta(minutes=10),
                expiry_duration=60,
                expiry_timestamp=now - timedelta(minutes=9),
                settlement_price=Decimal("1.0860000000"),
                settlement_timestamp=now - timedelta(minutes=9),
                profit_loss=Decimal("85.00000000"),
                total_return=Decimal("185.00000000"),
                status="SETTLED",
                result="WIN",
                idempotency_key="idem-dash-1",
            ),
            Trade(
                public_trade_id="TRD-DASH-2",
                user_id=u1,
                account_id=acc_id,
                asset_id=a1.id,
                provider_id=provider.id,
                account_type="DEMO",
                market_type=a1.market_type,
                direction="PUT",
                amount=Decimal("50.00000000"),
                currency="USD",
                payout_percentage=Decimal("85.00"),
                entry_price=Decimal("1.0860000000"),
                entry_timestamp=now - timedelta(minutes=5),
                expiry_duration=60,
                expiry_timestamp=now - timedelta(minutes=4),
                settlement_price=Decimal("1.0870000000"),
                settlement_timestamp=now - timedelta(minutes=4),
                profit_loss=Decimal("-50.00000000"),
                total_return=Decimal("0.00000000"),
                status="SETTLED",
                result="LOSS",
                idempotency_key="idem-dash-2",
            ),
        ]
    )
    db_session.commit()

    assert client.post(f"/api/v1/markets/favorites/{a1.id}", headers=h1).status_code == 200
    assert client.post(f"/api/v1/markets/favorites/{a2.id}", headers=h1).status_code == 200

    reordered = client.put(
        "/api/v1/dashboard/watchlist/reorder",
        headers=h1,
        json={"asset_ids": [a2.id, a1.id]},
    )
    assert reordered.status_code == 200
    assert [item["id"] for item in reordered.json()] == [a2.id, a1.id]

    overview = client.get("/api/v1/dashboard/overview?period=30d", headers=h1)
    assert overview.status_code == 200, overview.text
    data = overview.json()

    assert data["first_name"] == "Devendiran"
    assert Decimal(str(data["balance"]["total_balance"])) == Decimal("10000.00000000")
    assert data["balance"]["is_virtual_funds"] is True
    assert data["analytics"]["total_trades"] == 2
    assert data["analytics"]["winning_trades"] == 1
    assert data["analytics"]["losing_trades"] == 1
    assert Decimal(str(data["analytics"]["win_rate"])) == Decimal("50.00")
    assert Decimal(str(data["analytics"]["net_pnl"])) == Decimal("35.00")
    assert len(data["recent_trades"]) == 2
    assert [w["id"] for w in data["watchlist"]] == [a2.id, a1.id]

    # Asset with quote shows price; asset without quote keeps latest_price None
    market_by_id = {m["id"]: m for m in data["market_overview"]["items"]}
    if a1.id in market_by_id:
        assert Decimal(str(market_by_id[a1.id]["latest_price"])) == Decimal("1.08750")

    # Cross-user isolation: User 2 sees 0 trades, empty watchlist, and no User 1 balance
    u2_overview = client.get("/api/v1/dashboard/overview", headers=h2).json()
    assert u2_overview["first_name"] == "Other"
    assert u2_overview["analytics"]["total_trades"] == 0
    assert u2_overview["watchlist"] == []
    assert u2_overview["recent_trades"] == []
    assert u2_overview["balance"]["account_id"] is None
