"""PRD 15 tests: Unified history center, trade analytics, search, CSV/PDF exports, and IDOR isolation."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.models.account import Account
from app.models.market import Asset, MarketProvider
from app.models.trading import Trade
from app.models.user import User


def _register_and_login(client, db_session, email: str, password: str = "StrongPass123!") -> tuple[str, int]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": "History Tester",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert reg.status_code in (200, 201), reg.text
    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    user.email_verified = True
    user.status = "ACTIVE"
    db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"], user.id


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_sample_trades(db_session, user_id: int) -> tuple[str, str]:
    # Ensure account, asset, provider exist
    client_acct = db_session.scalar(select(Account).where(Account.user_id == user_id))
    if not client_acct:
        client_acct = Account(
            user_id=user_id,
            account_number=f"DEMO-{user_id}-TEST",
            account_type="DEMO",
            currency="USD",
            balance=Decimal("10000.00"),
            is_active=True,
        )
        db_session.add(client_acct)
        db_session.flush()

    asset = db_session.scalar(select(Asset))
    provider = db_session.scalar(select(MarketProvider))
    if not provider:
        provider = MarketProvider(code="SIMULATED_TEST", name="Simulated Test", is_active=True)
        db_session.add(provider)
        db_session.flush()
    if not asset:
        from app.models.market import AssetCategory
        cat = AssetCategory(name="Forex", slug="forex", sort_order=1, is_active=True)
        db_session.add(cat)
        db_session.flush()
        asset = Asset(
            category_id=cat.id,
            symbol="EUR/USD",
            display_name="Euro / US Dollar",
            market_type="OTC",
            is_active=True,
        )
        db_session.add(asset)
        db_session.flush()

    now = datetime.now(timezone.utc)
    t_win = Trade(
        public_trade_id=f"TRD-WIN-{user_id}",
        user_id=user_id,
        account_id=client_acct.id,
        asset_id=asset.id,
        provider_id=provider.id,
        account_type="DEMO",
        market_type="OTC",
        direction="CALL",
        amount=Decimal("100.00"),
        currency="USD",
        payout_percentage=Decimal("82.00"),
        entry_price=Decimal("1.100000"),
        entry_timestamp=now - timedelta(minutes=10),
        expiry_duration=60,
        expiry_timestamp=now - timedelta(minutes=9),
        settlement_price=Decimal("1.102000"),
        settlement_timestamp=now - timedelta(minutes=9),
        profit_loss=Decimal("82.00"),
        total_return=Decimal("182.00"),
        status="SETTLED",
        result="WIN",
        idempotency_key=f"hist-win-{user_id}",
    )
    t_open = Trade(
        public_trade_id=f"TRD-OPEN-{user_id}",
        user_id=user_id,
        account_id=client_acct.id,
        asset_id=asset.id,
        provider_id=provider.id,
        account_type="DEMO",
        market_type="LIVE",
        direction="PUT",
        amount=Decimal("50.00"),
        currency="USD",
        payout_percentage=Decimal("80.00"),
        entry_price=Decimal("1.105000"),
        entry_timestamp=now,
        expiry_duration=120,
        expiry_timestamp=now + timedelta(minutes=2),
        status="OPEN",
        idempotency_key=f"hist-open-{user_id}",
    )
    db_session.add_all([t_win, t_open])
    db_session.commit()
    return t_win.public_trade_id, t_open.public_trade_id


def test_prd15_overview_trades_performance_and_modules(client, db_session):
    token, user_id = _register_and_login(client, db_session, "hist_main@example.com")
    win_id, open_id = _seed_sample_trades(db_session, user_id)

    # Create deposit + promo reward so overview & cross-module history aggregate real records
    dep = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 250, "currency": "USD"},
    ).json()
    client.post(
        "/api/v1/payments/sandbox/complete",
        headers=_headers(token),
        json={"deposit_reference": dep["deposit_reference"], "outcome": "SUCCEEDED"},
    )
    client.post(
        "/api/v1/promotions/codes/apply",
        headers=_headers(token),
        json={"code": "PRIMEWELCOME"},
    )

    ov = client.get("/api/v1/history/overview", headers=_headers(token))
    assert ov.status_code == 200
    data = ov.json()
    assert data["total_trades"] == 2
    assert data["open_trades"] == 1
    assert data["completed_trades"] == 1
    assert data["winning_trades"] == 1
    assert Decimal(str(data["net_trading_result"])) == Decimal("82.00")
    assert Decimal(str(data["total_deposits"])) == Decimal("250.00")
    assert Decimal(str(data["total_rewards"])) == Decimal("50.00")

    # Filter OTC vs LIVE trades
    otc = client.get("/api/v1/history/trades?market_type=OTC", headers=_headers(token)).json()
    assert otc["total"] == 1
    assert otc["items"][0]["public_trade_id"] == win_id

    open_res = client.get("/api/v1/history/trades/open", headers=_headers(token)).json()
    assert len(open_res) == 1
    assert open_res[0]["public_trade_id"] == open_id

    # Trade detail
    detail = client.get(f"/api/v1/history/trades/{win_id}", headers=_headers(token))
    assert detail.status_code == 200
    assert detail.json()["result"] == "WIN"

    # Performance analytics excludes OPEN trade
    perf = client.get("/api/v1/history/performance", headers=_headers(token)).json()
    assert perf["total_trades"] == 1
    assert Decimal(str(perf["win_rate"])) == Decimal("100.00")
    assert Decimal(str(perf["net_result"])) == Decimal("82.00")

    # Cross-module tabs & search (including wallet-transactions)
    assert client.get("/api/v1/wallets", headers=_headers(token)).status_code == 200
    wtx = client.get("/api/v1/history/wallet-transactions", headers=_headers(token))
    assert wtx.status_code == 200
    assert client.get("/api/v1/history/deposits", headers=_headers(token)).json()["total"] == 1
    assert client.get("/api/v1/history/rewards", headers=_headers(token)).json()["total"] == 1
    assert client.get("/api/v1/history/activity", headers=_headers(token)).json()["total"] >= 4
    search = client.get(f"/api/v1/history/search?q={dep['deposit_reference']}", headers=_headers(token)).json()
    assert search["total"] >= 1


def test_prd15_csv_pdf_exports_and_idor_security(client, db_session):
    token_a, user_a_id = _register_and_login(client, db_session, "hist_exp_a@example.com")
    token_b, _ = _register_and_login(client, db_session, "hist_exp_b@example.com")
    win_id, _ = _seed_sample_trades(db_session, user_a_id)

    # CSV export
    csv_job = client.post(
        "/api/v1/history/exports",
        headers=_headers(token_a),
        json={"export_type": "TRADES", "file_format": "CSV"},
    )
    assert csv_job.status_code == 201, csv_job.text
    csv_ref = csv_job.json()["job_reference"]

    csv_dl = client.get(f"/api/v1/history/exports/{csv_ref}/download", headers=_headers(token_a))
    assert csv_dl.status_code == 200
    assert "text/csv" in csv_dl.headers["content-type"]
    assert win_id in csv_dl.text

    # PDF export
    pdf_job = client.post(
        "/api/v1/history/exports",
        headers=_headers(token_a),
        json={"export_type": "ACTIVITY", "file_format": "PDF"},
    )
    assert pdf_job.status_code == 201
    pdf_ref = pdf_job.json()["job_reference"]
    pdf_dl = client.get(f"/api/v1/history/exports/{pdf_ref}/download", headers=_headers(token_a))
    assert pdf_dl.status_code == 200
    assert "application/pdf" in pdf_dl.headers["content-type"]
    assert pdf_dl.content.startswith(b"%PDF-1.4")

    # User B cannot access User A's trade or export
    assert client.get(f"/api/v1/history/trades/{win_id}", headers=_headers(token_b)).status_code == 404
    assert client.get(f"/api/v1/history/exports/{csv_ref}/download", headers=_headers(token_b)).status_code == 404
