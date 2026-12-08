"""KYC verification workflow, document validation, status tracking, and review foundation."""

from datetime import date, datetime, timezone
from secrets import token_hex

from app.core.config import get_settings
from app.core.exceptions import (
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.models.kyc import KycDocument, KycSubmission
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.kyc_repository import KycRepository
from app.repositories.user_repository import UserRepository
from app.schemas.kyc import (
    AddressDocumentRequirementOut,
    IdentityDocumentRequirementOut,
    KycAdminReviewRequest,
    KycDocumentOut,
    KycPersonalDetailsRequest,
    KycRequirementsOut,
    KycReviewHistoryOut,
    KycStatusOut,
    KycSubmissionOut,
    KycSubmitRequest,
    KycTimelineStepOut,
)
from app.services.authentication.email_delivery import send_auth_email
from app.services.kyc.document_storage import (
    create_signed_file_token,
    delete_private_file,
    read_private_encrypted_file,
    store_private_encrypted_file,
    validate_upload_bytes,
)
from app.services.kyc.jurisdiction_policy import get_jurisdiction_policy

ALLOWED_REVIEW_TRANSITIONS: dict[str, set[str]] = {
    "PENDING_REVIEW": {
        "UNDER_REVIEW",
        "APPROVED",
        "REJECTED",
        "RESUBMISSION_REQUIRED",
    },
    "UNDER_REVIEW": {
        "APPROVED",
        "REJECTED",
        "RESUBMISSION_REQUIRED",
    },
}

MASK_VISIBLE_CHARS = 4


def _mask_doc_number(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = raw.strip()
    if len(cleaned) <= MASK_VISIBLE_CHARS:
        return "*" * len(cleaned)
    return ("*" * (len(cleaned) - MASK_VISIBLE_CHARS)) + cleaned[-MASK_VISIBLE_CHARS:]


def _to_doc_out(doc: KycDocument, user_id: int) -> KycDocumentOut:
    sig = create_signed_file_token(
        user_id=user_id, resource_id=doc.id, scope="kyc_doc"
    )
    return KycDocumentOut(
        id=doc.id,
        submission_id=doc.submission_id,
        document_type=doc.document_type,
        document_category=doc.document_category,
        original_filename=doc.original_filename,
        mime_type=doc.mime_type,
        file_size=doc.file_size,
        document_expiry_date=doc.document_expiry_date,
        document_issue_date=doc.document_issue_date,
        document_status=doc.document_status,
        uploaded_at=doc.uploaded_at,
        download_url=f"/api/v1/kyc/documents/{doc.id}/download?sig={sig}",
    )


class KycService:
    """Manages KYC submission lifecycle, encrypted uploads, and review transitions."""

    def __init__(
        self,
        kyc_repo: KycRepository,
        user_repo: UserRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self.kyc_repo = kyc_repo
        self.user_repo = user_repo
        self.audit_repo = audit_repo

    def _get_or_create_editable_submission(self, user: User) -> KycSubmission:
        latest = self.kyc_repo.get_latest_submission(user.id)
        if latest is not None:
            if latest.verification_status in {"PENDING_REVIEW", "UNDER_REVIEW"}:
                raise ValidationException(
                    "Your KYC submission is currently under review and cannot be edited."
                )
            if latest.verification_status == "APPROVED":
                raise ValidationException("Your identity verification is already approved.")
            if latest.verification_status == "INCOMPLETE":
                return latest

        # Create a fresh submission while preserving prior REJECTED / RESUBMISSION_REQUIRED / EXPIRED history
        new_sub = self.kyc_repo.create_submission(
            user_id=user.id,
            submission_reference=f"KYC-{token_hex(6).upper()}",
            verification_status="INCOMPLETE",
        )
        if latest is not None and latest.personal_details_json:
            new_sub.personal_details_json = dict(latest.personal_details_json)
            new_sub.document_metadata_json = (
                dict(latest.document_metadata_json)
                if latest.document_metadata_json
                else None
            )
        return new_sub

    def get_requirements(
        self, user: User, country: str | None = None
    ) -> KycRequirementsOut:
        target_country = country or user.country or "United Kingdom"
        policy = get_jurisdiction_policy(target_country)
        return KycRequirementsOut(
            country=policy.country,
            supported=policy.supported,
            restricted_reason=policy.restricted_reason,
            nationality_required=policy.nationality_required,
            postal_code_required=policy.postal_code_required,
            address_max_age_days=policy.address_max_age_days,
            real_money_authorized=policy.real_money_authorized,
            identity_documents=[
                IdentityDocumentRequirementOut(
                    code=d.code,
                    label=d.label,
                    requires_front=d.requires_front,
                    requires_back=d.requires_back,
                    requires_expiry=d.requires_expiry,
                    requires_number=d.requires_number,
                )
                for d in policy.identity_documents
            ],
            address_documents=[
                AddressDocumentRequirementOut(
                    code=a.code,
                    label=a.label,
                    max_age_days=a.max_age_days,
                )
                for a in policy.address_documents
            ],
        )

    def _build_timeline(
        self, sub: KycSubmission | None, docs: list[KycDocument]
    ) -> list[KycTimelineStepOut]:
        has_personal = bool(sub and sub.personal_details_json)
        has_identity = any(
            d.document_category in {"IDENTITY_FRONT", "IDENTITY_BACK"} for d in docs
        )
        has_address = any(d.document_category == "ADDRESS_PROOF" for d in docs)
        is_submitted = bool(sub and sub.submitted_at is not None)
        status = sub.verification_status if sub else "NOT_STARTED"
        is_under_review = status in {"UNDER_REVIEW", "APPROVED", "REJECTED", "RESUBMISSION_REQUIRED"}
        is_decided = status in {"APPROVED", "REJECTED", "RESUBMISSION_REQUIRED"}

        identity_ts = max(
            (
                d.uploaded_at
                for d in docs
                if d.document_category in {"IDENTITY_FRONT", "IDENTITY_BACK"}
            ),
            default=None,
        )
        address_ts = max(
            (d.uploaded_at for d in docs if d.document_category == "ADDRESS_PROOF"),
            default=None,
        )

        return [
            KycTimelineStepOut(
                key="personal_details",
                label="Personal information completed",
                completed=has_personal,
                current=not has_personal,
                timestamp=sub.created_at if has_personal and sub else None,
            ),
            KycTimelineStepOut(
                key="identity_documents",
                label="Identity documents uploaded",
                completed=has_identity,
                current=has_personal and not has_identity,
                timestamp=identity_ts,
            ),
            KycTimelineStepOut(
                key="address_documents",
                label="Address documents uploaded",
                completed=has_address,
                current=has_personal and has_identity and not has_address,
                timestamp=address_ts,
            ),
            KycTimelineStepOut(
                key="submitted",
                label="Verification submitted",
                completed=is_submitted,
                current=has_personal and has_identity and has_address and not is_submitted,
                timestamp=sub.submitted_at if sub else None,
            ),
            KycTimelineStepOut(
                key="under_review",
                label="Under review",
                completed=is_decided,
                current=status in {"PENDING_REVIEW", "UNDER_REVIEW"},
                timestamp=sub.reviewed_at if is_under_review and sub else None,
            ),
            KycTimelineStepOut(
                key="decision",
                label="Approved or resubmission required",
                completed=status == "APPROVED",
                current=is_decided,
                timestamp=sub.reviewed_at if is_decided and sub else None,
            ),
        ]

    def _next_action_text(
        self, status: str, sub: KycSubmission | None, docs: list[KycDocument]
    ) -> str:
        if status == "APPROVED":
            return "Identity and address verified."
        if status == "PENDING_REVIEW":
            return "Your submission is queued for compliance review."
        if status == "UNDER_REVIEW":
            return "Compliance review is currently in progress."
        if status in {"REJECTED", "RESUBMISSION_REQUIRED"}:
            return "Review the feedback and submit updated verification documents."
        if status == "EXPIRED":
            return "Previous verification expired. Submit fresh documents."
        if not sub or not sub.personal_details_json:
            return "Complete Step 1: Personal Details."
        if not any(d.document_category == "IDENTITY_FRONT" for d in docs):
            return "Complete Step 2: Upload your identity document."
        if not any(d.document_category == "ADDRESS_PROOF" for d in docs):
            return "Complete Step 3: Upload proof of address."
        return "Complete Step 4 & 5: Review and submit your verification."

    def get_status(self, user: User) -> KycStatusOut:
        latest = self.kyc_repo.get_latest_submission(user.id)
        docs = (
            self.kyc_repo.list_documents_for_submission(latest.id)
            if latest is not None
            else []
        )
        overall_status = latest.verification_status if latest else "NOT_STARTED"
        identity_status = latest.identity_status if latest else "NOT_STARTED"
        address_status = latest.address_status if latest else "NOT_STARTED"

        all_reviews = []
        for sub in self.kyc_repo.list_submissions(user.id):
            all_reviews.extend(sub.reviews)
        all_reviews.sort(key=lambda r: r.id, reverse=True)

        return KycStatusOut(
            overall_status=overall_status,
            identity_status=identity_status,
            address_status=address_status,
            documents_submitted_count=len(docs),
            last_updated_at=latest.updated_at if latest else None,
            required_next_action=self._next_action_text(overall_status, latest, docs),
            review_reason=latest.review_reason if latest else None,
            active_submission=(
                KycSubmissionOut.model_validate(latest) if latest else None
            ),
            documents=[_to_doc_out(d, user.id) for d in docs],
            timeline=self._build_timeline(latest, docs),
            review_history=[
                KycReviewHistoryOut.model_validate(r) for r in all_reviews
            ],
        )

    def save_personal_details(
        self,
        user: User,
        payload: KycPersonalDetailsRequest,
        *,
        ip_address: str | None = None,
    ) -> KycStatusOut:
        policy = get_jurisdiction_policy(payload.country)
        if not policy.supported:
            raise ValidationException(
                policy.restricted_reason
                or "Verification is not supported for the selected country."
            )
        if policy.nationality_required and not (payload.nationality or "").strip():
            raise ValidationException("Nationality is required for your jurisdiction.")
        if policy.postal_code_required and not (payload.postal_code or "").strip():
            raise ValidationException("Postal code is required for your jurisdiction.")

        sub = self._get_or_create_editable_submission(user)
        sub.personal_details_json = {
            "legal_first_name": payload.legal_first_name.strip(),
            "legal_last_name": payload.legal_last_name.strip(),
            "date_of_birth": payload.date_of_birth.isoformat(),
            "country": payload.country.strip(),
            "nationality": (payload.nationality or "").strip() or None,
            "state": (payload.state or "").strip() or None,
            "city": payload.city.strip(),
            "postal_code": (payload.postal_code or "").strip() or None,
            "residential_address": payload.residential_address.strip(),
        }

        profile = self.user_repo.get_or_create_profile(user)
        profile.first_name = payload.legal_first_name.strip()
        profile.last_name = payload.legal_last_name.strip()
        profile.date_of_birth = payload.date_of_birth
        profile.nationality = (payload.nationality or "").strip() or None
        profile.state = (payload.state or "").strip() or None
        profile.city = payload.city.strip()
        profile.postal_code = (payload.postal_code or "").strip() or None
        profile.residential_address = payload.residential_address.strip()
        user.country = payload.country.strip()
        user.kyc_status = sub.verification_status

        self.audit_repo.log(
            actor_user_id=user.id,
            action="KYC_PERSONAL_DETAILS_SAVED",
            resource_type="kyc_submission",
            resource_id=sub.submission_reference,
            ip_address=ip_address,
        )
        self.kyc_repo.db.commit()
        return self.get_status(user)

    def upload_document(
        self,
        user: User,
        *,
        file_bytes: bytes,
        filename: str,
        declared_mime: str | None,
        document_type: str,
        document_category: str,
        document_expiry_date: date | None = None,
        document_issue_date: date | None = None,
        issuing_country: str | None = None,
        document_number: str | None = None,
        ip_address: str | None = None,
    ) -> KycDocumentOut:
        settings = get_settings()
        valid_categories = {"IDENTITY_FRONT", "IDENTITY_BACK", "ADDRESS_PROOF"}
        if document_category not in valid_categories:
            raise ValidationException("Invalid document category.")

        policy = get_jurisdiction_policy(user.country)
        if not policy.supported:
            raise ValidationException(
                policy.restricted_reason
                or "Document uploads are restricted for your jurisdiction."
            )

        if document_category in {"IDENTITY_FRONT", "IDENTITY_BACK"}:
            allowed_types = {d.code: d for d in policy.identity_documents}
            doc_rule = allowed_types.get(document_type)
            if doc_rule is None:
                raise ValidationException(
                    "Selected identity document type is not supported in your jurisdiction."
                )
            if document_category == "IDENTITY_BACK" and not doc_rule.requires_back:
                raise ValidationException(
                    f"{doc_rule.label} does not require a back-side upload."
                )
            if (
                document_category == "IDENTITY_FRONT"
                and doc_rule.requires_expiry
                and document_expiry_date is None
            ):
                raise ValidationException("Document expiration date is required.")
            if document_expiry_date is not None and document_expiry_date <= date.today():
                raise ValidationException(
                    "Document is expired. Upload an unexpired identity document."
                )
            if (
                document_category == "IDENTITY_FRONT"
                and doc_rule.requires_number
                and not (document_number or "").strip()
            ):
                raise ValidationException("Document number is required.")
        else:
            allowed_addr = {a.code: a for a in policy.address_documents}
            addr_rule = allowed_addr.get(document_type)
            if addr_rule is None:
                raise ValidationException(
                    "Selected address proof document type is not supported."
                )
            if document_issue_date is None:
                raise ValidationException("Address document issue date is required.")
            if document_issue_date > date.today():
                raise ValidationException(
                    "Address document issue date cannot be in the future."
                )
            age_days = (date.today() - document_issue_date).days
            if age_days > addr_rule.max_age_days:
                raise ValidationException(
                    f"Proof of address must be issued within the last {addr_rule.max_age_days} days."
                )

        safe_name, verified_mime = validate_upload_bytes(
            data=file_bytes,
            filename=filename,
            declared_mime=declared_mime,
            max_bytes=settings.kyc_document_max_bytes,
            allow_pdf=True,
        )

        sub = self._get_or_create_editable_submission(user)

        # Replace prior unsubmitted document for the same category in this submission
        existing_docs = self.kyc_repo.list_documents_for_submission(sub.id)
        for existing in existing_docs:
            if existing.document_category == document_category:
                existing.document_status = "REMOVED"
                delete_private_file(bucket="kyc", storage_ref=existing.storage_reference)

        storage_ref = store_private_encrypted_file(bucket="kyc", data=file_bytes)
        now = datetime.now(timezone.utc)
        doc = self.kyc_repo.create_document(
            submission_id=sub.id,
            user_id=user.id,
            document_type=document_type,
            document_category=document_category,
            storage_reference=storage_ref,
            original_filename=safe_name,
            mime_type=verified_mime,
            file_size=len(file_bytes),
            document_expiry_date=document_expiry_date,
            document_issue_date=document_issue_date,
            uploaded_at=now,
        )

        metadata = dict(sub.document_metadata_json or {})
        if document_category in {"IDENTITY_FRONT", "IDENTITY_BACK"}:
            sub.identity_status = "UPLOADED"
            metadata["identity_document_type"] = document_type
            if issuing_country:
                metadata["issuing_country"] = issuing_country.strip()
            if document_number:
                metadata["document_number_masked"] = _mask_doc_number(document_number)
            if document_expiry_date:
                metadata["document_expiry_date"] = document_expiry_date.isoformat()
        else:
            sub.address_status = "UPLOADED"
            metadata["address_document_type"] = document_type
            if document_issue_date:
                metadata["address_issue_date"] = document_issue_date.isoformat()
        sub.document_metadata_json = metadata
        user.kyc_status = sub.verification_status

        self.audit_repo.log(
            actor_user_id=user.id,
            action="KYC_DOCUMENT_UPLOADED",
            resource_type="kyc_document",
            resource_id=str(doc.id),
            ip_address=ip_address,
            details={
                "document_type": document_type,
                "document_category": document_category,
                "file_size": len(file_bytes),
            },
        )
        self.kyc_repo.db.commit()
        return _to_doc_out(doc, user.id)

    def list_documents(self, user: User) -> list[KycDocumentOut]:
        docs = self.kyc_repo.list_documents_for_user(user.id)
        return [_to_doc_out(d, user.id) for d in docs]

    def download_document(
        self,
        actor: User,
        document_id: int,
        *,
        ip_address: str | None = None,
    ) -> tuple[bytes, str, str]:
        doc = self.kyc_repo.get_document_by_id(document_id)
        if doc is None or doc.document_status == "REMOVED":
            raise NotFoundException("Document not found.")

        roles = {r.role_name for r in actor.roles if r.status == "ACTIVE"}
        is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
        if doc.user_id != actor.id and not is_admin:
            raise ForbiddenException("You are not authorized to access this document.")

        content = read_private_encrypted_file(
            bucket="kyc", storage_ref=doc.storage_reference
        )
        self.audit_repo.log(
            actor_user_id=actor.id,
            action="KYC_DOCUMENT_ACCESSED",
            resource_type="kyc_document",
            resource_id=str(doc.id),
            ip_address=ip_address,
        )
        self.kyc_repo.db.commit()
        return content, doc.mime_type, doc.original_filename

    def delete_document(
        self,
        user: User,
        document_id: int,
        *,
        ip_address: str | None = None,
    ) -> None:
        doc = self.kyc_repo.get_document_by_id(document_id)
        if doc is None or doc.document_status == "REMOVED":
            raise NotFoundException("Document not found.")
        if doc.user_id != user.id:
            raise ForbiddenException("You are not authorized to delete this document.")

        sub = self.kyc_repo.get_submission_by_id(doc.submission_id)
        if sub is None or sub.verification_status not in {
            "INCOMPLETE",
            "RESUBMISSION_REQUIRED",
        }:
            raise ValidationException(
                "Submitted or approved documents cannot be deleted."
            )

        doc.document_status = "REMOVED"
        delete_private_file(bucket="kyc", storage_ref=doc.storage_reference)

        self.audit_repo.log(
            actor_user_id=user.id,
            action="KYC_DOCUMENT_REMOVED",
            resource_type="kyc_document",
            resource_id=str(doc.id),
            ip_address=ip_address,
        )
        self.kyc_repo.db.commit()

    def submit_verification(
        self,
        user: User,
        payload: KycSubmitRequest,
        *,
        ip_address: str | None = None,
    ) -> KycStatusOut:
        if not payload.consent_accepted:
            raise ValidationException(
                "You must confirm the accuracy declaration before submitting."
            )

        sub = self.kyc_repo.get_latest_submission(user.id)
        if sub is None or not sub.personal_details_json:
            raise ValidationException(
                "Complete your personal details before submitting KYC."
            )
        if sub.verification_status != "INCOMPLETE":
            raise ValidationException(
                f"Cannot submit KYC from status {sub.verification_status}."
            )

        country = sub.personal_details_json.get("country") or user.country
        policy = get_jurisdiction_policy(country)
        if not policy.supported:
            raise ValidationException(
                policy.restricted_reason
                or "Verification is restricted in this jurisdiction."
            )

        id_rule = next(
            (d for d in policy.identity_documents if d.code == payload.identity_document_type),
            None,
        )
        if id_rule is None:
            raise ValidationException("Selected identity document type is invalid.")

        docs = self.kyc_repo.list_documents_for_submission(sub.id)
        front_doc = next(
            (
                d
                for d in docs
                if d.document_category == "IDENTITY_FRONT"
                and d.document_type == payload.identity_document_type
            ),
            None,
        )
        if id_rule.requires_front and front_doc is None:
            raise ValidationException(
                f"Front image of your {id_rule.label} is required."
            )

        back_doc = next(
            (
                d
                for d in docs
                if d.document_category == "IDENTITY_BACK"
                and d.document_type == payload.identity_document_type
            ),
            None,
        )
        if id_rule.requires_back and back_doc is None:
            raise ValidationException(
                f"Back image of your {id_rule.label} is required."
            )

        address_doc = next(
            (
                d
                for d in docs
                if d.document_category == "ADDRESS_PROOF"
                and d.document_type == payload.address_document_type
            ),
            None,
        )
        if address_doc is None:
            raise ValidationException("Proof of address document is required.")

        now = datetime.now(timezone.utc)
        prev_status = sub.verification_status
        sub.verification_status = "PENDING_REVIEW"
        sub.identity_status = "PENDING_REVIEW"
        sub.address_status = "PENDING_REVIEW"
        sub.submitted_at = now
        for d in docs:
            d.document_status = "PENDING_REVIEW"
        user.kyc_status = "PENDING_REVIEW"

        self.kyc_repo.add_review_history(
            submission_id=sub.id,
            reviewer_id=None,
            previous_status=prev_status,
            new_status="PENDING_REVIEW",
            review_reason="Submitted by user for compliance review.",
        )

        self.kyc_repo.create_notification_once(
            user_id=user.id,
            event_key=f"kyc:{sub.submission_reference}:PENDING_REVIEW",
            category="KYC",
            title="KYC Submission Received",
            message=f"Verification reference {sub.submission_reference} has been received and is pending review.",
            tone="gold",
        )
        send_auth_email(
            to_email=user.email,
            subject="PRIME EVOLVES — KYC Submission Received",
            body=(
                f"Your identity verification submission ({sub.submission_reference}) "
                "has been received and is pending review."
            ),
        )

        self.audit_repo.log(
            actor_user_id=user.id,
            action="KYC_SUBMITTED",
            resource_type="kyc_submission",
            resource_id=sub.submission_reference,
            ip_address=ip_address,
        )
        self.kyc_repo.db.commit()
        return self.get_status(user)

    def list_submissions(self, user: User) -> list[KycSubmissionOut]:
        subs = self.kyc_repo.list_submissions(user.id)
        return [KycSubmissionOut.model_validate(s) for s in subs]

    def review_submission(
        self,
        reviewer: User,
        submission_id: int,
        payload: KycAdminReviewRequest,
        *,
        ip_address: str | None = None,
    ) -> KycSubmissionOut:
        """Admin-only transition foundation for PRD 03 & PRD 17."""
        sub = self.kyc_repo.get_submission_by_id(submission_id)
        if sub is None:
            raise NotFoundException("KYC submission not found.")

        allowed = ALLOWED_REVIEW_TRANSITIONS.get(sub.verification_status, set())
        if payload.new_status not in allowed:
            raise ValidationException(
                f"Invalid KYC status transition from {sub.verification_status} to {payload.new_status}."
            )

        if payload.new_status in {"REJECTED", "RESUBMISSION_REQUIRED"} and not (
            payload.review_reason or ""
        ).strip():
            raise ValidationException(
                "A clear review reason is required when rejecting or requesting resubmission."
            )

        now = datetime.now(timezone.utc)
        prev_status = sub.verification_status
        sub.verification_status = payload.new_status
        sub.identity_status = payload.new_status
        sub.address_status = payload.new_status
        sub.review_reason = (payload.review_reason or "").strip() or None
        sub.reviewed_at = now

        docs = self.kyc_repo.list_documents_for_submission(sub.id)
        for d in docs:
            d.document_status = payload.new_status

        target_user = self.user_repo.get_by_id(sub.user_id)
        if target_user is not None:
            target_user.kyc_status = payload.new_status

            notif_copy = {
                "UNDER_REVIEW": (
                    "KYC Under Review",
                    f"Verification {sub.submission_reference} is currently under review.",
                    "gold",
                ),
                "APPROVED": (
                    "KYC Verification Approved",
                    f"Verification {sub.submission_reference} has been approved.",
                    "success",
                ),
                "REJECTED": (
                    "KYC Verification Rejected",
                    f"Verification {sub.submission_reference} was rejected. Check your Verification Center for details.",
                    "danger",
                ),
                "RESUBMISSION_REQUIRED": (
                    "KYC Resubmission Requested",
                    f"Updated documents are requested for {sub.submission_reference}.",
                    "warning",
                ),
            }
            title, message, tone = notif_copy[payload.new_status]
            self.kyc_repo.create_notification_once(
                user_id=target_user.id,
                event_key=f"kyc:{sub.submission_reference}:{payload.new_status}",
                category="KYC",
                title=title,
                message=message,
                tone=tone,
            )
            send_auth_email(
                to_email=target_user.email,
                subject=f"PRIME EVOLVES — {title}",
                body=message,
            )

        self.kyc_repo.add_review_history(
            submission_id=sub.id,
            reviewer_id=reviewer.id,
            previous_status=prev_status,
            new_status=payload.new_status,
            review_reason=sub.review_reason,
        )

        self.audit_repo.log(
            actor_user_id=reviewer.id,
            action="KYC_REVIEWED",
            resource_type="kyc_submission",
            resource_id=sub.submission_reference,
            ip_address=ip_address,
            details={
                "previous_status": prev_status,
                "new_status": payload.new_status,
            },
        )
        self.kyc_repo.db.commit()
        return KycSubmissionOut.model_validate(sub)
