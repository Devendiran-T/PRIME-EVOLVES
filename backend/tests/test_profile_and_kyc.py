"""Profile, private photo storage, KYC workflow, security, and RBAC tests."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import UserRole
from app.services.authentication.auth_service import login_attempt_tracker

MINIMAL_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc`\x00\x00\x00\x02\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82"
)
MINIMAL_PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


def _register_verify_login(client: TestClient, email: str) -> tuple[int, dict[str, str]]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kyc User",
            "email": email,
            "password": "StrongPass!1",
            "confirm_password": "StrongPass!1",
            "country": "United Kingdom",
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


def test_profile_crud_and_private_photo_security(client: TestClient) -> None:
    # Unauthorized access rejected
    assert client.get("/api/v1/profile/me").status_code == 401

    _uid, headers = _register_verify_login(client, "prof_kyc@example.com")

    me = client.get("/api/v1/profile/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["user"]["kyc_status"] == "NOT_STARTED"

    # Future DOB rejected
    bad_dob = client.patch(
        "/api/v1/profile/me",
        headers=headers,
        json={"date_of_birth": (date.today() + timedelta(days=5)).isoformat()},
    )
    assert bad_dob.status_code == 422

    # Valid profile update
    updated = client.patch(
        "/api/v1/profile/me",
        headers=headers,
        json={
            "first_name": "Alex",
            "last_name": "Morgan",
            "date_of_birth": "1992-05-14",
            "nationality": "British",
            "city": "London",
            "postal_code": "EC1A 1BB",
            "residential_address": "10 Bishopsgate",
            "phone": "+44 7700900123",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["profile"]["city"] == "London"
    assert updated.json()["user"]["phone_verified"] is False

    # Executable file rejected for photo upload
    exe_res = client.post(
        "/api/v1/profile/photo",
        headers=headers,
        files={"file": ("malware.exe", b"MZ\x90\x00\x03\x00", "application/octet-stream")},
    )
    assert exe_res.status_code == 422

    # Valid PNG photo upload & owner download & delete
    up_res = client.post(
        "/api/v1/profile/photo",
        headers=headers,
        files={"file": ("avatar.png", MINIMAL_PNG, "image/png")},
    )
    assert up_res.status_code == 200
    assert up_res.json()["photo_endpoint"] == "/api/v1/profile/photo"

    dl_res = client.get("/api/v1/profile/photo", headers=headers)
    assert dl_res.status_code == 200
    assert dl_res.content == MINIMAL_PNG

    del_res = client.delete("/api/v1/profile/photo", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["photo_endpoint"] is None


def test_kyc_workflow_idor_protection_and_resubmission(
    client: TestClient, db_session: Session, tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("PRIVATE_STORAGE_DIR", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()

    _u1, h1 = _register_verify_login(client, "kyc1@example.com")
    u2, h2 = _register_verify_login(client, "kyc2@example.com")

    # Jurisdiction policy check (restricted country unsupported)
    restricted = client.get(
        "/api/v1/kyc/requirements?country=North%20Korea", headers=h1
    )
    assert restricted.status_code == 200
    assert restricted.json()["supported"] is False

    # Step 1: Personal Details
    step1 = client.post(
        "/api/v1/kyc/personal-details",
        headers=h1,
        json={
            "legal_first_name": "Alex",
            "legal_last_name": "Morgan",
            "date_of_birth": "1990-01-15",
            "country": "United Kingdom",
            "nationality": "British",
            "state": "Greater London",
            "city": "London",
            "postal_code": "EC1A 1BB",
            "residential_address": "10 Bishopsgate",
        },
    )
    assert step1.status_code == 200
    assert step1.json()["overall_status"] == "INCOMPLETE"

    # Reject executable or stale address proof or expired ID
    bad_exe = client.post(
        "/api/v1/kyc/documents",
        headers=h1,
        data={
            "document_type": "PASSPORT",
            "document_category": "IDENTITY_FRONT",
            "document_expiry_date": (date.today() + timedelta(days=365)).isoformat(),
            "document_number": "P123456",
        },
        files={"file": ("evil.exe", b"MZ\x90\x00\x03\x00", "image/png")},
    )
    assert bad_exe.status_code == 422

    stale_addr = client.post(
        "/api/v1/kyc/documents",
        headers=h1,
        data={
            "document_type": "UTILITY_BILL",
            "document_category": "ADDRESS_PROOF",
            "document_issue_date": (date.today() - timedelta(days=120)).isoformat(),
        },
        files={"file": ("bill.pdf", MINIMAL_PDF, "application/pdf")},
    )
    assert stale_addr.status_code == 422

    # Step 2: Upload Passport Front (valid PNG)
    id_doc = client.post(
        "/api/v1/kyc/documents",
        headers=h1,
        data={
            "document_type": "PASSPORT",
            "document_category": "IDENTITY_FRONT",
            "document_expiry_date": (date.today() + timedelta(days=365)).isoformat(),
            "issuing_country": "United Kingdom",
            "document_number": "P99887766",
        },
        files={"file": ("passport.png", MINIMAL_PNG, "image/png")},
    )
    assert id_doc.status_code == 200, id_doc.text
    id_doc_id = id_doc.json()["id"]

    # Missing address proof blocks submission
    missing_submit = client.post(
        "/api/v1/kyc/submit",
        headers=h1,
        json={
            "consent_accepted": True,
            "identity_document_type": "PASSPORT",
            "address_document_type": "UTILITY_BILL",
        },
    )
    assert missing_submit.status_code == 422

    # Step 3: Upload Address Proof (valid PDF)
    addr_doc = client.post(
        "/api/v1/kyc/documents",
        headers=h1,
        data={
            "document_type": "UTILITY_BILL",
            "document_category": "ADDRESS_PROOF",
            "document_issue_date": (date.today() - timedelta(days=15)).isoformat(),
        },
        files={"file": ("bill.pdf", MINIMAL_PDF, "application/pdf")},
    )
    assert addr_doc.status_code == 200, addr_doc.text

    # IDOR check: User 2 cannot download or delete User 1's document
    assert client.get(f"/api/v1/kyc/documents/{id_doc_id}/download", headers=h2).status_code == 403
    assert client.delete(f"/api/v1/kyc/documents/{id_doc_id}", headers=h2).status_code == 403

    # Owner download decrypts cleanly
    owner_dl = client.get(f"/api/v1/kyc/documents/{id_doc_id}/download", headers=h1)
    assert owner_dl.status_code == 200
    assert owner_dl.content == MINIMAL_PNG

    # Step 5: Submit verification -> PENDING_REVIEW (never auto-approved)
    submitted = client.post(
        "/api/v1/kyc/submit",
        headers=h1,
        json={
            "consent_accepted": True,
            "identity_document_type": "PASSPORT",
            "address_document_type": "UTILITY_BILL",
        },
    )
    assert submitted.status_code == 200
    assert submitted.json()["overall_status"] == "PENDING_REVIEW"
    sub_id = submitted.json()["active_submission"]["id"]

    # Non-admin cannot review submission
    assert (
        client.post(
            f"/api/v1/admin/kyc/submissions/{sub_id}/review",
            headers=h2,
            json={"new_status": "APPROVED"},
        ).status_code
        == 403
    )

    # Grant User 2 ADMIN role and request resubmission
    db_session.add(UserRole(user_id=u2, role_name="ADMIN", status="ACTIVE"))
    db_session.commit()

    resub_review = client.post(
        f"/api/v1/admin/kyc/submissions/{sub_id}/review",
        headers=h2,
        json={
            "new_status": "RESUBMISSION_REQUIRED",
            "review_reason": "Please upload a clearer utility bill.",
        },
    )
    assert resub_review.status_code == 200
    assert resub_review.json()["verification_status"] == "RESUBMISSION_REQUIRED"

    # Notification created without duplicating
    notifs = client.get("/api/v1/notifications", headers=h1)
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 2

    # Resubmission creates a new submission while preserving history
    resub_doc = client.post(
        "/api/v1/kyc/documents",
        headers=h1,
        data={
            "document_type": "PASSPORT",
            "document_category": "IDENTITY_FRONT",
            "document_expiry_date": (date.today() + timedelta(days=365)).isoformat(),
            "document_number": "P99887766",
        },
        files={"file": ("passport2.png", MINIMAL_PNG, "image/png")},
    )
    assert resub_doc.status_code == 200
    resub_addr = client.post(
        "/api/v1/kyc/documents",
        headers=h1,
        data={
            "document_type": "BANK_STATEMENT",
            "document_category": "ADDRESS_PROOF",
            "document_issue_date": (date.today() - timedelta(days=5)).isoformat(),
        },
        files={"file": ("bank.pdf", MINIMAL_PDF, "application/pdf")},
    )
    assert resub_addr.status_code == 200

    resubmit = client.post(
        "/api/v1/kyc/submit",
        headers=h1,
        json={
            "consent_accepted": True,
            "identity_document_type": "PASSPORT",
            "address_document_type": "BANK_STATEMENT",
        },
    )
    assert resubmit.status_code == 200
    new_sub_id = resubmit.json()["active_submission"]["id"]
    assert new_sub_id != sub_id

    # Admin approves new submission
    approved = client.post(
        f"/api/v1/admin/kyc/submissions/{new_sub_id}/review",
        headers=h2,
        json={"new_status": "APPROVED"},
    )
    assert approved.status_code == 200
    assert approved.json()["verification_status"] == "APPROVED"

    # Invalid transition after APPROVED rejected
    bad_transition = client.post(
        f"/api/v1/admin/kyc/submissions/{new_sub_id}/review",
        headers=h2,
        json={"new_status": "REJECTED", "review_reason": "Cannot revert"},
    )
    assert bad_transition.status_code == 422

    # History preserves both submissions
    subs = client.get("/api/v1/kyc/submissions", headers=h1)
    assert subs.status_code == 200
    assert len(subs.json()) == 2
