"""Health endpoint tests."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.core.redis import set_redis_client


def test_root_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["real_trading_enabled"] is False


def test_api_v1_health_healthy(client: TestClient) -> None:
    with patch("app.services.health_service.check_database_health", return_value=(True, "connected")):
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    names = {c["name"]: c["status"] for c in data["components"]}
    assert names == {"mysql": "healthy", "redis": "healthy"}


def test_database_health_unhealthy_returns_503(client: TestClient) -> None:
    with patch("app.services.health_service.check_database_health", return_value=(False, "connection refused")):
        response = client.get("/api/v1/health/database")
    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"


def test_redis_health_unhealthy_returns_503(client: TestClient) -> None:
    failing_redis = AsyncMock()
    failing_redis.ping = AsyncMock(side_effect=ConnectionError("Redis down"))
    set_redis_client(failing_redis)
    response = client.get("/api/v1/health/redis")
    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"
