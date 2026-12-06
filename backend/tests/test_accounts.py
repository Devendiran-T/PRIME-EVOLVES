"""Account foundation endpoint tests."""

from fastapi.testclient import TestClient


def test_account_types_keep_real_disabled(client: TestClient) -> None:
    response = client.get("/api/v1/accounts/types")
    assert response.status_code == 200
    by_type = {item["account_type"]: item for item in response.json()}
    assert by_type["DEMO"]["enabled"] is True
    assert by_type["REAL"]["enabled"] is False
    assert by_type["REAL"]["requires_legal_authorization"] is True
