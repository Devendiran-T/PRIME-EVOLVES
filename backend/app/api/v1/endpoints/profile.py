"""Profile overview, editing, and private encrypted photo management endpoints."""

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.user_repository import UserRepository
from app.schemas.kyc import CombinedProfileOut, CombinedProfileUpdateRequest
from app.schemas.user import UserProfileOut
from app.services.kyc.document_storage import (
    delete_private_file,
    read_private_encrypted_file,
    store_private_encrypted_file,
    validate_upload_bytes,
)
from app.services.users.user_service import to_user_out

router = APIRouter(prefix="/profile", tags=["Profile"])


def _build_combined_profile(user: User, user_repo: UserRepository) -> CombinedProfileOut:
    profile = user_repo.get_or_create_profile(user)
    user_repo.db.commit()
    photo_endpoint = (
        "/api/v1/profile/photo"
        if profile.profile_photo_reference
        else None
    )
    kyc_status = getattr(user, "kyc_status", "NOT_STARTED")
    if kyc_status == "APPROVED":
        level = "TIER_2_KYC_VERIFIED"
    elif user.email_verified:
        level = "TIER_1_EMAIL_VERIFIED"
    else:
        level = "UNVERIFIED"
    return CombinedProfileOut(
        user=to_user_out(user),
        profile=UserProfileOut.model_validate(profile),
        photo_endpoint=photo_endpoint,
        verification_level=level,
    )


@router.get("/me", response_model=CombinedProfileOut)
def get_profile_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CombinedProfileOut:
    """Retrieve combined user & extended profile details."""
    return _build_combined_profile(current_user, UserRepository(db))


@router.patch("/me", response_model=CombinedProfileOut)
def update_profile_me(
    payload: CombinedProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CombinedProfileOut:
    """Update permitted personal & contact fields with sensitive change tracking."""
    user_repo = UserRepository(db)
    audit_repo = AuditRepository(db)
    profile = user_repo.get_or_create_profile(current_user)
    data = payload.model_dump(exclude_unset=True)
    updated_fields: list[str] = []

    if "full_name" in data and data["full_name"] is not None:
        current_user.full_name = data["full_name"].strip()
        updated_fields.append("full_name")
    if "country" in data and data["country"] is not None:
        current_user.country = data["country"].strip()
        updated_fields.append("country")
    if "phone" in data:
        cleaned_phone = data["phone"].strip() if data["phone"] else None
        if cleaned_phone != current_user.phone:
            current_user.phone = cleaned_phone
            current_user.phone_verified = False
            updated_fields.append("phone")

    profile_fields = (
        "first_name",
        "last_name",
        "display_name",
        "date_of_birth",
        "country_code",
        "nationality",
        "state",
        "city",
        "postal_code",
        "residential_address",
    )
    for field in profile_fields:
        if field in data:
            val = data[field]
            if isinstance(val, str):
                val = val.strip() or None
            setattr(profile, field, val)
            updated_fields.append(field)

    if updated_fields:
        audit_repo.log(
            actor_user_id=current_user.id,
            action="PROFILE_UPDATED",
            resource_type="user_profile",
            resource_id=str(current_user.id),
            ip_address=request.client.host if request.client else None,
            details={"fields": updated_fields},
        )
        db.commit()

    return _build_combined_profile(current_user, user_repo)


@router.post("/photo", response_model=CombinedProfileOut)
async def upload_profile_photo(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CombinedProfileOut:
    """Validate, encrypt, and privately store user's profile photo."""
    settings = get_settings()
    raw = await file.read()
    _safe_name, _mime = validate_upload_bytes(
        data=raw,
        filename=file.filename or "avatar.png",
        declared_mime=file.content_type,
        max_bytes=settings.profile_photo_max_bytes,
        allow_pdf=False,
    )

    user_repo = UserRepository(db)
    audit_repo = AuditRepository(db)
    profile = user_repo.get_or_create_profile(current_user)
    old_ref = profile.profile_photo_reference

    new_ref = store_private_encrypted_file(bucket="photos", data=raw)
    profile.profile_photo_reference = new_ref
    profile.avatar_url = "/api/v1/profile/photo"
    if old_ref:
        delete_private_file(bucket="photos", storage_ref=old_ref)

    audit_repo.log(
        actor_user_id=current_user.id,
        action="PROFILE_PHOTO_UPDATED",
        resource_type="user_profile",
        resource_id=str(current_user.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _build_combined_profile(current_user, user_repo)


@router.get("/photo")
def get_my_profile_photo(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Stream decrypted profile photo for authenticated owner only."""
    user_repo = UserRepository(db)
    profile = user_repo.get_or_create_profile(current_user)
    if not profile.profile_photo_reference:
        raise NotFoundException("Profile photo not found.")

    raw = read_private_encrypted_file(
        bucket="photos", storage_ref=profile.profile_photo_reference
    )
    media_type = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
    return Response(content=raw, media_type=media_type)


@router.delete("/photo", response_model=CombinedProfileOut)
def delete_my_profile_photo(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CombinedProfileOut:
    """Remove stored profile photo and revert to initials."""
    user_repo = UserRepository(db)
    audit_repo = AuditRepository(db)
    profile = user_repo.get_or_create_profile(current_user)
    if profile.profile_photo_reference:
        delete_private_file(bucket="photos", storage_ref=profile.profile_photo_reference)
        profile.profile_photo_reference = None
        profile.avatar_url = None
        audit_repo.log(
            actor_user_id=current_user.id,
            action="PROFILE_PHOTO_REMOVED",
            resource_type="user_profile",
            resource_id=str(current_user.id),
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
    return _build_combined_profile(current_user, user_repo)
