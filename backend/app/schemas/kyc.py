"""Schemas for extended user profile, photo management, KYC workflow, and notifications."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserOut, UserProfileOut


class CombinedProfileOut(BaseModel):
    user: UserOut
    profile: UserProfileOut
    photo_endpoint: str | None = None
    verification_level: str


class CombinedProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=32)
    country: str | None = Field(default=None, min_length=2, max_length=64)
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    display_name: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    country_code: str | None = Field(default=None, max_length=8)
    nationality: str | None = Field(default=None, max_length=64)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=32)
    residential_address: str | None = Field(default=None, max_length=255)

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, value: date | None) -> date | None:
        if value is not None and value >= date.today():
            raise ValueError("Date of birth cannot be today or in the future.")
        return value


class IdentityDocumentRequirementOut(BaseModel):
    code: str
    label: str
    requires_front: bool
    requires_back: bool
    requires_expiry: bool
    requires_number: bool


class AddressDocumentRequirementOut(BaseModel):
    code: str
    label: str
    max_age_days: int


class KycRequirementsOut(BaseModel):
    country: str
    supported: bool
    restricted_reason: str | None = None
    nationality_required: bool
    postal_code_required: bool
    address_max_age_days: int
    real_money_authorized: bool
    identity_documents: list[IdentityDocumentRequirementOut]
    address_documents: list[AddressDocumentRequirementOut]


class KycPersonalDetailsRequest(BaseModel):
    legal_first_name: str = Field(min_length=1, max_length=100)
    legal_last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date
    country: str = Field(min_length=2, max_length=64)
    nationality: str | None = Field(default=None, max_length=64)
    state: str | None = Field(default=None, max_length=100)
    city: str = Field(min_length=1, max_length=100)
    postal_code: str | None = Field(default=None, max_length=32)
    residential_address: str = Field(min_length=4, max_length=255)

    @field_validator("date_of_birth")
    @classmethod
    def validate_past_dob(cls, value: date) -> date:
        if value >= date.today():
            raise ValueError("Date of birth must be in the past.")
        return value


class KycDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    submission_id: int
    document_type: str
    document_category: str
    original_filename: str
    mime_type: str
    file_size: int
    document_expiry_date: date | None = None
    document_issue_date: date | None = None
    document_status: str
    uploaded_at: datetime
    download_url: str


class KycReviewHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    previous_status: str
    new_status: str
    review_reason: str | None = None
    created_at: datetime


class KycSubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    submission_reference: str
    verification_status: str
    identity_status: str
    address_status: str
    personal_details_json: dict[str, Any] | None = None
    document_metadata_json: dict[str, Any] | None = None
    review_reason: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class KycTimelineStepOut(BaseModel):
    key: str
    label: str
    completed: bool
    current: bool
    timestamp: datetime | None = None


class KycStatusOut(BaseModel):
    overall_status: str
    identity_status: str
    address_status: str
    documents_submitted_count: int
    last_updated_at: datetime | None = None
    required_next_action: str
    review_reason: str | None = None
    active_submission: KycSubmissionOut | None = None
    documents: list[KycDocumentOut] = []
    timeline: list[KycTimelineStepOut] = []
    review_history: list[KycReviewHistoryOut] = []


class KycSubmitRequest(BaseModel):
    consent_accepted: bool
    identity_document_type: str = Field(min_length=2, max_length=64)
    address_document_type: str = Field(min_length=2, max_length=64)


class KycAdminReviewRequest(BaseModel):
    new_status: Literal[
        "UNDER_REVIEW",
        "APPROVED",
        "REJECTED",
        "RESUBMISSION_REQUIRED",
    ]
    review_reason: str | None = Field(default=None, max_length=500)


class UserNotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    title: str
    message: str
    tone: str
    is_read: bool
    created_at: datetime
