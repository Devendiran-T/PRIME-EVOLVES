"""Indicator catalog, drawing persistence, template, and LIVE/OTC/user isolation tests."""

from fastapi.testclient import TestClient

from app.services.authentication.auth_service import login_attempt_tracker


def _login_user(client: TestClient, email: str) -> str:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Chart User",
            "email": email,
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "StrongPass!123"}
    )
    return login.json()["access_token"]


def test_indicator_catalog_and_configuration_isolation(client: TestClient) -> None:
    catalog = client.get("/api/v1/indicators")
    assert catalog.status_code == 200
    ids = {item["id"] for item in catalog.json()}
    assert {"sma", "ema", "wma", "vwap", "ichimoku", "psar", "rsi", "macd", "stochastic", "cci", "roc", "williams_r", "awesome", "bollinger", "atr", "keltner", "volume", "obv", "mfi", "adx"}.issubset(ids)

    sma_defaults = client.get("/api/v1/indicators/sma/settings")
    assert sma_defaults.status_code == 200
    assert sma_defaults.json()["default_settings"]["period"] == 14

    h1 = {"Authorization": f"Bearer {_login_user(client, 'ind1@example.com')}"}
    h2 = {"Authorization": f"Bearer {_login_user(client, 'ind2@example.com')}"}

    created = client.post(
        "/api/v1/indicators/configurations",
        headers=h1,
        json={
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "1m",
            "indicator_name": "rsi",
            "configuration_json": {"period": 14, "overbought": 70, "oversold": 30},
            "visibility": True,
        },
    )
    assert created.status_code == 201
    cfg_id = created.json()["id"]

    # LIVE vs OTC and Asset isolation
    assert client.get("/api/v1/indicators/configurations", headers=h1, params={"asset_id": 1, "market_type": "LIVE", "timeframe": "1m"}).json()[0]["id"] == cfg_id
    assert client.get("/api/v1/indicators/configurations", headers=h1, params={"asset_id": 1, "market_type": "OTC", "timeframe": "1m"}).json() == []
    assert client.get("/api/v1/indicators/configurations", headers=h1, params={"asset_id": 2, "market_type": "LIVE", "timeframe": "1m"}).json() == []

    # User 2 cannot modify or delete User 1's indicator config
    assert client.put(f"/api/v1/indicators/configurations/{cfg_id}", headers=h2, json={"visibility": False}).status_code == 403
    assert client.delete(f"/api/v1/indicators/configurations/{cfg_id}", headers=h2).status_code == 403


def test_drawings_and_templates_persistence_and_isolation(client: TestClient) -> None:
    h1 = {"Authorization": f"Bearer {_login_user(client, 'draw1@example.com')}"}
    h2 = {"Authorization": f"Bearer {_login_user(client, 'draw2@example.com')}"}

    d1 = client.post(
        "/api/v1/chart/drawings",
        headers=h1,
        json={
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "1m",
            "drawing_type": "trendline",
            "drawing_data_json": {"x1": 0.1, "y1": 0.2, "x2": 0.8, "y2": 0.7, "color": "#c8ff29"},
        },
    )
    assert d1.status_code == 201
    drawing_id = d1.json()["id"]

    # LIVE drawings do not leak to OTC, other assets, or other users
    assert len(client.get("/api/v1/chart/drawings", headers=h1, params={"asset_id": 1, "market_type": "LIVE", "timeframe": "1m"}).json()) == 1
    assert client.get("/api/v1/chart/drawings", headers=h1, params={"asset_id": 1, "market_type": "OTC", "timeframe": "1m"}).json() == []
    assert client.get("/api/v1/chart/drawings", headers=h2, params={"asset_id": 1, "market_type": "LIVE", "timeframe": "1m"}).json() == []

    # Update & ownership check
    assert client.put(f"/api/v1/chart/drawings/{drawing_id}", headers=h2, json={"drawing_data_json": {}}).status_code == 403
    upd = client.put(f"/api/v1/chart/drawings/{drawing_id}", headers=h1, json={"drawing_data_json": {"x1": 0.2, "y1": 0.3}})
    assert upd.status_code == 200

    # Template create & apply
    tpl = client.post(
        "/api/v1/chart/templates",
        headers=h1,
        json={
            "template_name": "Momentum Setup",
            "is_default": True,
            "configuration_json": {
                "indicators": [
                    {"indicator_name": "ema", "configuration_json": {"period": 20, "color": "#c8ff29"}, "visibility": True}
                ]
            },
        },
    )
    assert tpl.status_code == 201
    tpl_id = tpl.json()["id"]

    applied = client.post(
        f"/api/v1/chart/templates/{tpl_id}/apply",
        headers=h1,
        json={"asset_id": 2, "market_type": "LIVE", "timeframe": "5m"},
    )
    assert applied.status_code == 200
    assert len(applied.json()) == 1
    assert applied.json()[0]["indicator_name"] == "ema"


def test_prd07_chart_indicators_aliases_sanitization_and_layouts(client: TestClient) -> None:
    h1 = {"Authorization": f"Bearer {_login_user(client, 'layout1@example.com')}"}
    h2 = {"Authorization": f"Bearer {_login_user(client, 'layout2@example.com')}"}

    # Reject unsupported indicator & unsupported drawing type
    bad_ind = client.post(
        "/api/v1/chart/indicators",
        headers=h1,
        json={
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "1m",
            "indicator_name": "fake_oracle",
            "configuration_json": {},
            "visibility": True,
        },
    )
    assert bad_ind.status_code == 422

    bad_drw = client.post(
        "/api/v1/chart/drawings",
        headers=h1,
        json={
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "1m",
            "drawing_type": "evil_widget",
            "drawing_data_json": {"x1": 0.1, "y1": 0.1, "x2": 0.2, "y2": 0.2},
        },
    )
    assert bad_drw.status_code == 422

    # Sanitize script tags in text annotations
    xss_drw = client.post(
        "/api/v1/chart/drawings",
        headers=h1,
        json={
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "1m",
            "drawing_type": "text",
            "drawing_data_json": {
                "x1": 0.2,
                "y1": 0.3,
                "x2": 0.2,
                "y2": 0.3,
                "text": "<script>alert(1)</script>Support <b>zone</b>",
                "color": "#D6A94F",
                "lineWidth": 2,
                "lineStyle": "solid",
            },
        },
    )
    assert xss_drw.status_code == 201
    saved_text = xss_drw.json()["drawing_data_json"]["text"]
    assert "<script>" not in saved_text
    assert "&lt;b&gt;zone&lt;/b&gt;" in saved_text

    # /api/v1/chart/indicators create + list + update + delete
    ind_res = client.post(
        "/api/v1/chart/indicators",
        headers=h1,
        json={
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "1m",
            "indicator_name": "ema",
            "configuration_json": {"period": 20, "color": "#c8ff29"},
            "visibility": True,
        },
    )
    assert ind_res.status_code == 201
    ind_id = ind_res.json()["id"]
    listed = client.get(
        "/api/v1/chart/indicators",
        headers=h1,
        params={"asset_id": 1, "market_type": "LIVE", "timeframe": "1m"},
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    # Saved Chart Layouts CRUD + Duplicate + LIVE/OTC & Cross-User isolation
    created_layout = client.post(
        "/api/v1/chart/layouts",
        headers=h1,
        json={
            "layout_name": "Gold Trend Pro",
            "asset_id": 1,
            "market_type": "LIVE",
            "timeframe": "5m",
            "is_default": True,
            "layout_config_json": {
                "indicators": [{"indicator_name": "ema", "configuration_json": {"period": 20}, "visibility": True}],
                "drawings": [{"drawing_type": "trendline", "drawing_data_json": {"x1": 0.1, "y1": 0.2, "x2": 0.8, "y2": 0.5}}],
                "chart_type": "candlestick",
            },
        },
    )
    assert created_layout.status_code == 201
    layout_id = created_layout.json()["id"]

    # Market isolation: OTC query returns empty
    assert client.get("/api/v1/chart/layouts", headers=h1, params={"asset_id": 1, "market_type": "OTC"}).json() == []
    assert len(client.get("/api/v1/chart/layouts", headers=h1, params={"asset_id": 1, "market_type": "LIVE"}).json()) == 1

    # Rename & Duplicate
    renamed = client.put(
        f"/api/v1/chart/layouts/{layout_id}",
        headers=h1,
        json={"layout_name": "Gold Trend V2"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["layout_name"] == "Gold Trend V2"

    dup = client.post(f"/api/v1/chart/layouts/{layout_id}/duplicate", headers=h1)
    assert dup.status_code == 201
    assert "(Copy)" in dup.json()["layout_name"]

    # Cross-user isolation
    assert client.get(f"/api/v1/chart/layouts/{layout_id}", headers=h2).status_code == 403
    assert client.put(f"/api/v1/chart/layouts/{layout_id}", headers=h2, json={"layout_name": "Hack"}).status_code == 403
    assert client.delete(f"/api/v1/chart/layouts/{layout_id}", headers=h2).status_code == 403

    assert client.delete(f"/api/v1/chart/layouts/{layout_id}", headers=h1).status_code == 200
    assert client.delete(f"/api/v1/chart/indicators/{ind_id}", headers=h1).status_code == 200

    # Drawings were NOT copied to asset 2
    assert client.get("/api/v1/chart/drawings", headers=h1, params={"asset_id": 2, "market_type": "LIVE", "timeframe": "5m"}).json() == []
