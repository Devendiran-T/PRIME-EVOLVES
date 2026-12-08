"""PRD 05 Market catalog, search, sorting, LIVE/OTC isolation, and favorites tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.market import Asset, MarketCandle, MarketProvider


def _register_and_login(client: TestClient, email: str, name: str = "Market User") -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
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
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!123"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_list_categories(client: TestClient) -> None:
    response = client.get("/api/v1/markets/categories")
    assert response.status_code == 200
    codes = [c["code"] for c in response.json()]
    assert codes == ["FOREX", "CRYPTO", "COMMODITIES", "STOCKS", "INDICES"]


def test_list_assets_and_live_otc_isolation(client: TestClient) -> None:
    all_resp = client.get("/api/v1/markets/assets", params={"page_size": 100})
    assert all_resp.status_code == 200
    body = all_resp.json()
    assert body["total"] >= 25
    assert body["page"] == 1

    otc_resp = client.get("/api/v1/markets/assets", params={"market_type": "OTC"})
    assert otc_resp.status_code == 200
    otc_items = otc_resp.json()["items"]
    assert len(otc_items) >= 5
    assert all(item["market_type"] == "OTC" for item in otc_items)
    assert all(item["status"] == "UNAVAILABLE" for item in otc_items)
    assert all(item["is_tradable"] is False for item in otc_items)
    assert all(item["latest_price"] is None for item in otc_items)
    assert all(item["payout_percentage"] is None for item in otc_items)

    status_resp = client.get("/api/v1/markets/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["otc_available"] is False


def test_search_filters_sorting_and_pagination(client: TestClient, db_session: Session) -> None:
    # Insert genuine candles on two assets to test price_change_pct & gain/loss sorting without fabrication
    btc = db_session.scalar(select(Asset).where(Asset.symbol == "BTC/USD"))
    eth = db_session.scalar(select(Asset).where(Asset.symbol == "ETH/USD"))
    provider = db_session.scalar(select(MarketProvider).where(MarketProvider.code == "crypto_primary"))
    assert btc and eth and provider

    now = datetime.now(timezone.utc)
    db_session.add_all(
        [
            MarketCandle(
                asset_id=btc.id,
                market_type="LIVE",
                provider_id=provider.id,
                timeframe="1m",
                open=Decimal("60000"),
                high=Decimal("60100"),
                low=Decimal("59900"),
                close=Decimal("60000"),
                candle_timestamp=now - timedelta(minutes=2),
            ),
            MarketCandle(
                asset_id=btc.id,
                market_type="LIVE",
                provider_id=provider.id,
                timeframe="1m",
                open=Decimal("60000"),
                high=Decimal("61200"),
                low=Decimal("60000"),
                close=Decimal("61200"),
                candle_timestamp=now - timedelta(minutes=1),
            ),
            MarketCandle(
                asset_id=eth.id,
                market_type="LIVE",
                provider_id=provider.id,
                timeframe="1m",
                open=Decimal("3000"),
                high=Decimal("3010"),
                low=Decimal("2900"),
                close=Decimal("3000"),
                candle_timestamp=now - timedelta(minutes=2),
            ),
            MarketCandle(
                asset_id=eth.id,
                market_type="LIVE",
                provider_id=provider.id,
                timeframe="1m",
                open=Decimal("3000"),
                high=Decimal("3000"),
                low=Decimal("2940"),
                close=Decimal("2940"),
                candle_timestamp=now - timedelta(minutes=1),
            ),
        ]
    )
    db_session.commit()

    # Search by symbol respecting LIVE market mode
    search_live = client.get(
        "/api/v1/markets/search",
        params={"q": "btc", "market_type": "LIVE"},
    )
    assert search_live.status_code == 200
    assert [i["symbol"] for i in search_live.json()["items"]] == ["BTC/USD"]
    assert float(search_live.json()["items"][0]["price_change_pct"]) > 0

    # Search by company name
    search_stock = client.get("/api/v1/markets/search", params={"q": "Apple", "market_type": "LIVE"})
    assert search_stock.status_code == 200
    assert any(i["symbol"] == "AAPL" for i in search_stock.json()["items"])

    # Empty search result
    empty_search = client.get("/api/v1/markets/search", params={"q": "NONEXISTENT_XYZ"})
    assert empty_search.status_code == 200
    assert empty_search.json()["total"] == 0

    # Gain / Loss sorting on real candles
    gain_resp = client.get(
        "/api/v1/markets/assets",
        params={"category": "CRYPTO", "market_type": "LIVE", "sort_by": "gain"},
    )
    assert gain_resp.status_code == 200
    assert gain_resp.json()["items"][0]["symbol"] == "BTC/USD"

    loss_resp = client.get(
        "/api/v1/markets/assets",
        params={"category": "CRYPTO", "market_type": "LIVE", "sort_by": "loss"},
    )
    assert loss_resp.status_code == 200
    assert loss_resp.json()["items"][0]["symbol"] == "ETH/USD"

    # Pagination
    paged = client.get("/api/v1/markets/assets", params={"page": 2, "page_size": 5})
    assert paged.status_code == 200
    assert len(paged.json()["items"]) == 5
    assert paged.json()["page"] == 2
    assert paged.json()["total_pages"] >= 5


def test_invalid_market_type_filter(client: TestClient) -> None:
    response = client.get("/api/v1/markets/assets", params={"market_type": "SYNTHETIC"})
    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_asset_detail_and_not_found(client: TestClient) -> None:
    list_resp = client.get("/api/v1/markets/assets")
    first_id = list_resp.json()["items"][0]["id"]

    detail_resp = client.get(f"/api/v1/markets/assets/{first_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == first_id
    assert "sessions" in detail_resp.json()
    assert "provider_name" in detail_resp.json()

    missing_resp = client.get("/api/v1/markets/assets/999999")
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error_code"] == "NOT_FOUND"

    invalid_resp = client.get("/api/v1/markets/assets/0")
    assert invalid_resp.status_code == 422


def test_favorites_separation_reordering_and_cross_user_isolation(client: TestClient) -> None:
    # Unauthorized request blocked
    assert client.get("/api/v1/markets/favorites").status_code == 401
    assert client.post("/api/v1/markets/favorites", json={"asset_id": 1}).status_code == 401

    headers_a = _register_and_login(client, "fav_a@example.com", "Fav A")
    headers_b = _register_and_login(client, "fav_b@example.com", "Fav B")

    live_items = client.get("/api/v1/markets/assets", params={"market_type": "LIVE"}).json()["items"]
    otc_items = client.get("/api/v1/markets/assets", params={"market_type": "OTC"}).json()["items"]
    live_1, live_2 = live_items[0], live_items[1]
    otc_1 = otc_items[0]

    # Reject market_type mismatch
    mismatch = client.post(
        "/api/v1/markets/favorites",
        json={"asset_id": live_1["id"], "market_type": "OTC"},
        headers=headers_a,
    )
    assert mismatch.status_code == 422

    # Add LIVE & OTC favorites cleanly + duplicate prevention
    assert client.post(f"/api/v1/markets/favorites/{live_1['id']}", headers=headers_a).status_code == 200
    assert client.post(f"/api/v1/markets/favorites/{live_1['id']}", headers=headers_a).json() == [live_1["id"]]
    assert client.post(
        "/api/v1/markets/favorites",
        json={"asset_id": live_2["id"], "market_type": "LIVE"},
        headers=headers_a,
    ).status_code == 200
    assert client.post(
        "/api/v1/markets/favorites",
        json={"asset_id": otc_1["id"], "market_type": "OTC"},
        headers=headers_a,
    ).status_code == 200

    # Filter favorites strictly by LIVE vs OTC
    live_favs = client.get("/api/v1/markets/favorites", params={"market_type": "LIVE"}, headers=headers_a).json()
    otc_favs = client.get("/api/v1/markets/favorites", params={"market_type": "OTC"}, headers=headers_a).json()
    assert live_favs == [live_1["id"], live_2["id"]]
    assert otc_favs == [otc_1["id"]]

    # Reorder LIVE favorites without disrupting OTC favorites
    reordered = client.patch(
        "/api/v1/markets/favorites/reorder",
        json={"asset_ids": [live_2["id"], live_1["id"]], "market_type": "LIVE"},
        headers=headers_a,
    )
    assert reordered.status_code == 200
    assert [i["asset_id"] for i in reordered.json()] == [live_2["id"], live_1["id"]]
    assert client.get("/api/v1/markets/favorites", params={"market_type": "LIVE"}, headers=headers_a).json() == [
        live_2["id"],
        live_1["id"],
    ]

    # Cross-user isolation: User B sees empty watchlist and cannot alter User A's items
    assert client.get("/api/v1/markets/favorites", headers=headers_b).json() == []
    client.delete(f"/api/v1/markets/favorites/{live_1['id']}", headers=headers_b)
    assert client.get("/api/v1/markets/favorites", params={"market_type": "LIVE"}, headers=headers_a).json() == [
        live_2["id"],
        live_1["id"],
    ]

    # Clean delete for User A
    client.delete(f"/api/v1/markets/favorites/{live_1['id']}", headers=headers_a)
    assert client.get("/api/v1/markets/favorites", params={"market_type": "LIVE"}, headers=headers_a).json() == [
        live_2["id"]
    ]
