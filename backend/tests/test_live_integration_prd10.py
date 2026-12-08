"""PRD 10 Live Trading Integration, Provider Architecture, Mapping, Normalization & Paper Routing tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationException
from app.integrations.market_data.base_provider import StandardizedCandle, StandardizedQuote
from app.models.user import User, UserRole
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.providers.provider_architecture_service import (
    QuoteValidationService,
    get_paper_execution_adapter,
)


def _create_user(
    client: TestClient,
    db_session: Session,
    email: str,
    *,
    make_admin: bool = False,
) -> tuple[int, str]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Integration Tester",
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
    assert login.status_code == 200
    return uid, login.json()["access_token"]


def test_prd10_provider_registry_health_and_admin_rbac(
    client: TestClient, db_session: Session
) -> None:
    _u1, user_tok = _create_user(client, db_session, "prd10_user@example.com")
    _adm, admin_tok = _create_user(
        client, db_session, "prd10_admin@example.com", make_admin=True
    )
    uh = {"Authorization": f"Bearer {user_tok}"}
    ah = {"Authorization": f"Bearer {admin_tok}"}

    # Regular user cannot register providers
    forbidden = client.post(
        "/api/v1/providers",
        headers=uh,
        json={
            "code": "sandbox_fx_unauth",
            "name": "Unauthorized FX",
            "category_scope": "FOREX",
            "market_type": "LIVE",
        },
    )
    assert forbidden.status_code == 403

    # Admin registers sandbox provider
    created = client.post(
        "/api/v1/providers",
        headers=ah,
        json={
            "code": "sandbox_fx_broker",
            "name": "Sandbox FX Provider",
            "category_scope": "FOREX",
            "market_type": "LIVE",
            "provider_type": "BROKER",
            "environment": "SANDBOX",
            "api_base_url": "https://sandbox.broker.example",
            "auth_type": "API_KEY",
            "is_enabled": True,
        },
    )
    assert created.status_code == 201, created.text
    pid = created.json()["id"]
    assert created.json()["execution_enabled"] is False

    # Detail & health endpoint (records ProviderHealthLog, distinguishes data vs execution)
    health = client.get(f"/api/v1/providers/{pid}/health", params={"record": "true"})
    assert health.status_code == 200
    hdata = health.json()
    assert hdata["code"] == "sandbox_fx_broker"
    assert hdata["supports_execution"] is False
    assert hdata["execution_status"] == "DISABLED"
    assert len(hdata["recent_logs"]) == 1

    # Admin disables provider -> health shows DISABLED
    upd = client.patch(
        f"/api/v1/providers/{pid}",
        headers=ah,
        json={"is_enabled": False},
    )
    assert upd.status_code == 200
    health2 = client.get(f"/api/v1/providers/{pid}/health").json()
    assert health2["market_data_status"] == "DISABLED"


def test_prd10_instrument_mapping_and_live_otc_isolation(
    client: TestClient, db_session: Session
) -> None:
    _adm, admin_tok = _create_user(
        client, db_session, "prd10_map@example.com", make_admin=True
    )
    ah = {"Authorization": f"Bearer {admin_tok}"}

    instruments = client.get("/api/v1/instruments").json()
    assert len(instruments) > 0
    live_eur = next(i for i in instruments if i["symbol"] == "EUR/USD" and i["market_mode"] == "LIVE")
    otc_eur = next(i for i in instruments if i["market_mode"] == "OTC")

    # Register a second LIVE provider and map to EUR/USD LIVE
    prov_live = client.post(
        "/api/v1/providers",
        headers=ah,
        json={
            "code": "sandbox_live_eur",
            "name": "Sandbox Live EUR",
            "category_scope": "FOREX",
            "market_type": "LIVE",
        },
    ).json()
    prov_otc = client.post(
        "/api/v1/providers",
        headers=ah,
        json={
            "code": "sandbox_otc_feed",
            "name": "Sandbox OTC Feed",
            "category_scope": "FOREX",
            "market_type": "OTC",
        },
    ).json()

    ok_map = client.post(
        f"/api/v1/instruments/{live_eur['asset_id']}/providers",
        headers=ah,
        json={
            "provider_id": prov_live["id"],
            "provider_symbol": "FX:EURUSD",
            "exchange": "FX_ECN",
            "price_precision": 5,
            "is_primary": False,
        },
    )
    assert ok_map.status_code == 201, ok_map.text
    assert ok_map.json()["provider_symbol"] == "FX:EURUSD"

    # Cross-market mapping (OTC provider -> LIVE asset) MUST be rejected
    bad_map = client.post(
        f"/api/v1/instruments/{live_eur['asset_id']}/providers",
        headers=ah,
        json={
            "provider_id": prov_otc["id"],
            "provider_symbol": "OTC:EURUSD",
            "price_precision": 5,
        },
    )
    assert bad_map.status_code == 422

    # /api/v1/live/quotes/{otc_asset} must block cross-market substitution
    assert client.get(f"/api/v1/live/quotes/{otc_eur['asset_id']}").status_code == 422


def test_prd10_quote_and_candle_normalization_and_validation() -> None:
    now = datetime.now(timezone.utc)
    q_ok = QuoteValidationService.normalize_and_validate_quote(
        StandardizedQuote(
            asset_id=9001,
            symbol="GBP/USD",
            category="FOREX",
            market_type="LIVE",
            provider="test_fx",
            price=Decimal("1.2750"),
            bid=Decimal("1.2749"),
            ask=Decimal("1.2751"),
            timestamp=now,
        ),
        expected_market_mode="LIVE",
    )
    assert q_ok.is_stale is False

    # Stale quote flagged
    q_stale = QuoteValidationService.normalize_and_validate_quote(
        StandardizedQuote(
            asset_id=9002,
            symbol="USD/JPY",
            category="FOREX",
            market_type="LIVE",
            provider="test_fx",
            price=Decimal("150.10"),
            timestamp=now - timedelta(seconds=120),
        ),
        expected_market_mode="LIVE",
    )
    assert q_stale.is_stale is True
    assert q_stale.status == "STALE"

    # Cross-market quote rejected
    with pytest.raises(ValidationException):
        QuoteValidationService.normalize_and_validate_quote(
            StandardizedQuote(
                asset_id=9003,
                symbol="EUR/USD",
                category="FOREX",
                market_type="OTC",
                provider="test_fx",
                price=Decimal("1.08"),
                timestamp=now,
            ),
            expected_market_mode="LIVE",
        )

    # Valid candle normalized; malformed OHLC rejected
    c_ok = QuoteValidationService.validate_and_normalize_candle(
        StandardizedCandle(
            asset_id=1,
            market_type="LIVE",
            timeframe="1m",
            time=now,
            open=Decimal("1.0800"),
            high=Decimal("1.0850"),
            low=Decimal("1.0790"),
            close=Decimal("1.0820"),
            volume=Decimal("10"),
            provider="test_fx",
        )
    )
    assert c_ok.time.tzinfo == timezone.utc

    with pytest.raises(ValidationException):
        QuoteValidationService.validate_and_normalize_candle(
            StandardizedCandle(
                asset_id=1,
                market_type="LIVE",
                timeframe="1m",
                time=now,
                open=Decimal("1.0800"),
                high=Decimal("1.0700"),  # Invalid: high < open
                low=Decimal("1.0750"),
                close=Decimal("1.0820"),
                provider="test_fx",
            )
        )


@pytest.mark.asyncio
async def test_prd10_paper_order_routing_lifecycle_and_production_safeguards(
    client: TestClient, db_session: Session
) -> None:
    _u1, tok1 = _create_user(client, db_session, "prd10_ppr1@example.com")
    _u2, tok2 = _create_user(
        client, db_session, "prd10_ppr2@example.com", make_admin=True
    )
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    # Verify authorization safeguards remain disabled for production
    auth_flags = client.get("/api/v1/execution/authorization", headers=h1)
    assert auth_flags.status_code == 200
    assert auth_flags.json()["live_execution_enabled"] is False
    assert auth_flags.json()["production_provider_approved"] is False
    assert auth_flags.json()["jurisdiction_approved"] is False
    assert auth_flags.json()["real_trading_enabled"] is False

    # Production activation & production paper-order routing must both fail 403
    assert client.post("/api/v1/execution/production/activate", headers=h2).status_code == 403

    instruments = client.get("/api/v1/instruments").json()
    btc = next(i for i in instruments if i["symbol"] == "BTC/USD")

    prod_attempt = client.post(
        "/api/v1/paper/orders",
        headers=h1,
        json={
            "asset_id": btc["asset_id"],
            "market_mode": "LIVE",
            "environment": "PRODUCTION",
            "order_type": "MARKET",
            "direction": "CALL",
            "amount": "100.00",
            "expiry_seconds": 60,
            "idempotency_key": "prd10-prod-blocked-1",
        },
    )
    assert prod_attempt.status_code == 403

    # Valid PAPER order -> ACCEPTED with full event lifecycle
    ppr = client.post(
        "/api/v1/paper/orders",
        headers=h1,
        json={
            "asset_id": btc["asset_id"],
            "market_mode": "LIVE",
            "environment": "PAPER",
            "order_type": "MARKET",
            "direction": "CALL",
            "amount": "100.00",
            "expiry_seconds": 60,
            "idempotency_key": "prd10-paper-ok-1",
        },
    )
    assert ppr.status_code == 201, ppr.text
    order_data = ppr.json()
    assert order_data["status"] == "ACCEPTED"
    assert order_data["provider_order_id"].startswith("PPR-")
    assert [e["new_status"] for e in order_data["events"]] == [
        "CREATED",
        "VALIDATED",
        "PENDING_PROVIDER",
        "ACCEPTED",
    ]

    # Idempotent replay returns exact same paper order
    replay = client.post(
        "/api/v1/paper/orders",
        headers=h1,
        json={
            "asset_id": btc["asset_id"],
            "market_mode": "LIVE",
            "environment": "PAPER",
            "order_type": "MARKET",
            "direction": "CALL",
            "amount": "100.00",
            "expiry_seconds": 60,
            "idempotency_key": "prd10-paper-ok-1",
        },
    )
    assert replay.status_code == 201
    assert replay.json()["id"] == order_data["id"]

    # Cross-user access blocked
    assert client.get(f"/api/v1/execution/{order_data['id']}/status", headers=h2).status_code == 403

    # Cancel paper order cleanly
    cancelled = client.post(
        f"/api/v1/paper/orders/{order_data['id']}/cancel", headers=h1
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    # Simulated sandbox disconnect -> FAILED (PROVIDER_UNAVAILABLE), then recover
    adapter = get_paper_execution_adapter()
    adapter.set_simulated_availability(False)
    try:
        down_order = client.post(
            "/api/v1/paper/orders",
            headers=h1,
            json={
                "asset_id": btc["asset_id"],
                "market_mode": "LIVE",
                "environment": "PAPER",
                "order_type": "MARKET",
                "direction": "PUT",
                "amount": "50.00",
                "expiry_seconds": 60,
                "idempotency_key": "prd10-paper-down-1",
            },
        )
        assert down_order.status_code == 201
        assert down_order.json()["status"] == "FAILED"
        assert down_order.json()["error_code"] == "PROVIDER_UNAVAILABLE"
    finally:
        adapter.set_simulated_availability(True)
