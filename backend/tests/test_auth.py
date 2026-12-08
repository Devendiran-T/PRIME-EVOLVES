"""Authentication, email verification, session rotation, and password recovery tests."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_token
from app.models.auth import PasswordResetToken
from app.models.user import User
from app.services.authentication.auth_service import login_attempt_tracker


def _register_and_verify(
    client: TestClient, email: str = "trader@example.com", password: str = "StrongPass!123"
) -> dict:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Morgan",
            "email": email,
            "password": password,
            "confirm_password": password,
            "country": "United Kingdom",
            "phone": "+441234567890",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["status"] == "PENDING_VERIFICATION"
    assert data["email_verified"] is False
    token = data["dev_verification_token"]
    assert token

    ver = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert ver.status_code == 200
    return data


def test_registration_validation_cases(client: TestClient) -> None:
    # Invalid email
    r1 = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": "not-an-email",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert r1.status_code == 422

    # Weak password
    r2 = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": "weak@example.com",
            "password": "password",
            "confirm_password": "password",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert r2.status_code == 422

    # Password mismatch
    r3 = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": "mismatch@example.com",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!999",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert r3.status_code == 422

    # Terms not accepted
    r4 = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex",
            "email": "terms@example.com",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "US",
            "terms_accepted": False,
        },
    )
    assert r4.status_code == 422

    # Duplicate email
    _register_and_verify(client, email="dup@example.com")
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Two",
            "email": "DUP@example.com",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert dup.status_code == 409


def test_login_statuses_and_expired_token(
    client: TestClient, db_session: Session
) -> None:
    # Unverified account cannot login
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Pending User",
            "email": "pending@example.com",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "CA",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    unverified_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "StrongPass!123"},
    )
    assert unverified_login.status_code == 403

    # Verify and login successfully
    ver_token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": ver_token}).status_code == 200
    # Reused verification token rejected
    assert client.post("/api/v1/auth/verify-email", json={"token": ver_token}).status_code == 422

    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "StrongPass!123"},
    )
    assert ok_login.status_code == 200
    assert ok_login.json()["access_token"]

    # Wrong password & unknown account
    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "WrongPassword!1"},
    )
    assert bad_pw.status_code == 401
    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "StrongPass!123"},
    )
    assert unknown.status_code == 401

    # Expired access token rejected
    expired_token = create_access_token(
        subject=str(reg.json()["user_id"]),
        expires_delta=timedelta(seconds=-10),
    )
    me_expired = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert me_expired.status_code == 401

    # Suspended and blocked accounts rejected
    user = db_session.get(User, reg.json()["user_id"])
    assert user is not None
    user.status = "SUSPENDED"
    db_session.commit()
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "pending@example.com", "password": "StrongPass!123"},
        ).status_code
        == 403
    )

    user.status = "BLOCKED"
    db_session.commit()
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "pending@example.com", "password": "StrongPass!123"},
        ).status_code
        == 403
    )


def test_refresh_rotation_and_logout(client: TestClient) -> None:
    _register_and_verify(client, email="rotate@example.com")
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "rotate@example.com", "password": "StrongPass!123", "remember_me": True},
    )
    assert login_resp.status_code == 200
    access1 = login_resp.json()["access_token"]

    sessions_resp = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {access1}"},
    )
    assert sessions_resp.status_code == 200
    assert len(sessions_resp.json()) == 1
    assert sessions_resp.json()[0]["remember_me"] is True

    refresh_resp = client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == 200
    assert refresh_resp.json()["access_token"] != access1

    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_password_recovery_and_session_invalidation(
    client: TestClient, db_session: Session
) -> None:
    reg = _register_and_verify(client, email="reset@example.com")
    client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "StrongPass!123"},
    )

    forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset@example.com"},
    )
    assert forgot.status_code == 200
    reset_token = forgot.json()["dev_token"]
    assert reset_token

    # Invalid reset token
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": "invalid_token_value_123456",
                "new_password": "NewStrongPass!456",
                "confirm_password": "NewStrongPass!456",
            },
        ).status_code
        == 422
    )

    # Valid reset token updates password and invalidates sessions
    reset_ok = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "NewStrongPass!456",
            "confirm_password": "NewStrongPass!456",
        },
    )
    assert reset_ok.status_code == 200

    # Reused reset token rejected
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": "AnotherPass!789",
                "confirm_password": "AnotherPass!789",
            },
        ).status_code
        == 422
    )

    # Existing refresh cookie invalidated
    assert client.post("/api/v1/auth/refresh").status_code == 401

    # Expired reset token rejected
    expired_raw = "expired_reset_token_1234567890"
    db_session.add(
        PasswordResetToken(
            user_id=reg["user_id"],
            token_hash=hash_token(expired_raw),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        )
    )
    db_session.commit()
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": expired_raw,
                "new_password": "NewStrongPass!999",
                "confirm_password": "NewStrongPass!999",
            },
        ).status_code
        == 422
    )



def test_email_otp_verification_attempts_resend_and_google_status(
    client: TestClient,
) -> None:
    from app.services.authentication.auth_service import otp_rate_limiter

    otp_rate_limiter._history.clear()

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "OTP Trader",
            "email": "otp@example.com",
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
            "country": "United Kingdom",
            "country_code": "+44",
            "phone": "7700900123",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    reg_data = reg.json()
    first_otp = reg_data["dev_verification_otp"]
    assert first_otp and len(first_otp) == 6

    # Wrong OTP is rejected
    wrong_code = "000000" if first_otp != "000000" else "999999"
    bad_otp = client.post(
        "/api/v1/auth/verify-email",
        json={"email": "otp@example.com", "otp": wrong_code},
    )
    assert bad_otp.status_code == 422

    # Resend OTP invalidates old OTP and applies cooldown on immediate second resend
    resent = client.post(
        "/api/v1/auth/resend-otp",
        json={"email": "otp@example.com"},
    )
    assert resent.status_code == 200
    second_otp = resent.json()["dev_otp"]
    assert second_otp and len(second_otp) == 6

    # Immediate repeat resend hits cooldown (429)
    cooldown_hit = client.post(
        "/api/v1/auth/resend-otp",
        json={"email": "otp@example.com"},
    )
    assert cooldown_hit.status_code == 429

    # Unknown email also does not enumerate existence (first call returns 200)
    unknown_resend = client.post(
        "/api/v1/auth/resend-otp",
        json={"email": "doesnotexist@example.com"},
    )
    assert unknown_resend.status_code == 200
    assert unknown_resend.json()["dev_otp"] is None

    # Old OTP no longer works after resend
    if first_otp != second_otp:
        stale = client.post(
            "/api/v1/auth/verify-email",
            json={"email": "otp@example.com", "otp": first_otp},
        )
        assert stale.status_code == 422

    # Valid new OTP verifies and allows login
    ok_verify = client.post(
        "/api/v1/auth/verify-email",
        json={"email": "otp@example.com", "otp": second_otp},
    )
    assert ok_verify.status_code == 200

    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "otp@example.com", "password": "StrongPass!1"},
    )
    assert ok_login.status_code == 200

    # Google OAuth status reports disabled when unconfigured
    g_status = client.get("/api/v1/auth/google/status")
    assert g_status.status_code == 200
    assert g_status.json()["enabled"] is False
    g_login = client.get("/api/v1/auth/google/login")
    assert g_login.status_code == 503
