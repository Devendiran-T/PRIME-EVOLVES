"""Market catalog and asset filtering tests."""

from fastapi.testclient import TestClient


def test_list_categories(client: TestClient) -> None:
    response = client.get("/api/v1/markets/categories")
    assert response.status_code == 200
    codes = [c["code"] for c in response.json()]
    assert codes == ["FOREX", "CRYPTO", "COMMODITIES", "STOCKS", "INDICES"]


def test_list_assets_and_filters(client: TestClient) -> None:
    all_resp = client.get("/api/v1/markets/assets")
    assert all_resp.status_code == 200
    assert all_resp.json()["total"] >= 10

    otc_resp = client.get("/api/v1/markets/assets", params={"market_type": "OTC"})
    assert otc_resp.status_code == 200
    otc_items = otc_resp.json()["items"]
    assert len(otc_items) >= 1
    assert all(item["market_type"] == "OTC" for item in otc_items)
    assert all(item["status"] == "UNAVAILABLE" for item in otc_items)
    assert all(item["is_tradable"] is False for item in otc_items)

    crypto_resp = client.get("/api/v1/markets/assets", params={"category": "CRYPTO", "search": "BTC"})
    assert crypto_resp.status_code == 200
    assert any(item["symbol"] == "BTC/USD" for item in crypto_resp.json()["items"])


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

    missing_resp = client.get("/api/v1/markets/assets/999999")
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error_code"] == "NOT_FOUND"

    invalid_resp = client.get("/api/v1/markets/assets/0")
    assert invalid_resp.status_code == 422


def test_user_favorites_persistence(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Fav User",
            "email": "fav@example.com",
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
        json={"email": "fav@example.com", "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    assets = client.get("/api/v1/markets/assets").json()["items"]
    asset_id = assets[0]["id"]

    assert client.get("/api/v1/markets/favorites", headers=headers).json() == []
    added = client.post(f"/api/v1/markets/favorites/{asset_id}", headers=headers)
    assert added.status_code == 200
    assert asset_id in added.json()

    removed = client.delete(f"/api/v1/markets/favorites/{asset_id}", headers=headers)
    assert removed.status_code == 200
    assert asset_id not in removed.json()


def test_user_favorites_persistence(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Fav Tester",
            "email": "fav@example.com",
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
        json={"email": "fav@example.com", "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    asset_id = client.get("/api/v1/markets/assets").json()["items"][0]["id"]
    assert client.get("/api/v1/markets/favorites", headers=headers).json() == []
    assert client.post(f"/api/v1/markets/favorites/{asset_id}", headers=headers).json() == [asset_id]
    assert client.delete(f"/api/v1/markets/favorites/{asset_id}", headers=headers).json() == []
