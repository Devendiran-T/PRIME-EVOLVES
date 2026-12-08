"""User profile, settings, demo account isolation, and RBAC authorization tests."""

from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.services.authentication.auth_service import login_attempt_tracker


def _create_verified_user_and_login(
    client: TestClient, email: str, password: str = "StrongPass!123"
) -> tuple[int, str]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jordan Lee",
            "email": email,
            "password": password,
            "confirm_password": password,
            "country": "Germany",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    user_id = reg.json()["user_id"]
    token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login.status_code == 200
    return user_id, login.json()["access_token"]


def test_profile_and_settings_management(client: TestClient) -> None:
    _uid, access = _create_verified_user_and_login(client, "profile@example.com")
    headers = {"Authorization": f"Bearer {access}"}

    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["roles"] == ["USER"]

    # Attempt to inject role in PATCH /users/me is ignored / cannot escalate
    patched = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Jordan K. Lee", "roles": ["SUPER_ADMIN"]},
    )
    assert patched.status_code == 200
    assert patched.json()["full_name"] == "Jordan K. Lee"
    assert patched.json()["roles"] == ["USER"]

    prof = client.patch(
        "/api/v1/users/me/profile",
        headers=headers,
        json={"display_name": "JLee", "timezone": "Europe/Berlin"},
    )
    assert prof.status_code == 200
    assert prof.json()["display_name"] == "JLee"
    assert prof.json()["timezone"] == "Europe/Berlin"

    settings = client.patch(
        "/api/v1/users/me/settings",
        headers=headers,
        json={"display_currency": "EUR", "language": "de"},
    )
    assert settings.status_code == 200
    assert settings.json()["display_currency"] == "EUR"


def test_demo_account_creation_isolation_and_real_restriction(
    client: TestClient,
) -> None:
    _u1, access1 = _create_verified_user_and_login(client, "acc1@example.com")
    _u2, access2 = _create_verified_user_and_login(client, "acc2@example.com")
    h1 = {"Authorization": f"Bearer {access1}"}
    h2 = {"Authorization": f"Bearer {access2}"}

    # Create demo account for user 1
    demo = client.post("/api/v1/accounts/demo", headers=h1, json={"currency": "USD"})
    assert demo.status_code == 201
    demo_data = demo.json()
    assert demo_data["account_type"] == "DEMO"
    assert Decimal(demo_data["balance"]) == Decimal("10000.00000000")
    assert demo_data["real_trading_enabled"] is False

    # Duplicate demo account rejected
    dup = client.post("/api/v1/accounts/demo", headers=h1, json={"currency": "USD"})
    assert dup.status_code == 409

    # Active account returns demo account
    active = client.get("/api/v1/accounts/active", headers=h1)
    assert active.status_code == 200
    assert active.json()["id"] == demo_data["id"]

    # Switching to DEMO succeeds; switching to REAL is forbidden
    sw_demo = client.post(
        "/api/v1/accounts/switch", headers=h1, json={"account_mode": "DEMO"}
    )
    assert sw_demo.status_code == 200
    sw_real = client.post(
        "/api/v1/accounts/switch", headers=h1, json={"account_mode": "REAL"}
    )
    assert sw_real.status_code == 403

    # User 2 cannot access User 1's account by ID
    cross = client.get(f"/api/v1/accounts/{demo_data['id']}", headers=h2)
    assert cross.status_code == 403


def test_rbac_and_blocked_user_enforcement(
    client: TestClient, db_session: Session
) -> None:
    uid, access = _create_verified_user_and_login(client, "rbac@example.com")
    headers = {"Authorization": f"Bearer {access}"}

    # Regular USER cannot access admin routes
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/overview", headers=headers).status_code == 403

    # Grant ADMIN role in database -> allowed
    db_session.add(UserRole(user_id=uid, role_name="ADMIN", status="ACTIVE"))
    db_session.commit()
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 200
    overview = client.get("/api/v1/admin/overview", headers=headers)
    assert overview.status_code == 200
    assert overview.json()["real_trading_enabled"] is False

    # Block user -> existing valid JWT immediately rejected on protected endpoints
    user = db_session.get(User, uid)
    assert user is not None
    user.status = "BLOCKED"
    db_session.commit()
    assert client.get("/api/v1/users/me", headers=headers).status_code == 403
