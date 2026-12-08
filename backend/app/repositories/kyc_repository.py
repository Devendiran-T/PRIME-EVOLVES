"""Data access repository for KYC submissions, documents, reviews, and notifications."""

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.models.kyc import (
    KycDocument,
    KycReviewHistory,
    KycSubmission,
    UserNotification,
)


class KycRepository:
    """Queries and mutations for user-owned KYC workflows and notifications."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_latest_submission(self, user_id: int) -> KycSubmission | None:
        stmt = (
            select(KycSubmission)
            .options(
                selectinload(KycSubmission.documents),
                selectinload(KycSubmission.reviews),
            )
            .where(KycSubmission.user_id == user_id)
            .order_by(KycSubmission.id.desc())
        )
        return self.db.scalar(stmt)

    def get_submission_by_id(self, submission_id: int) -> KycSubmission | None:
        stmt = (
            select(KycSubmission)
            .options(
                selectinload(KycSubmission.documents),
                selectinload(KycSubmission.reviews),
            )
            .where(KycSubmission.id == submission_id)
        )
        return self.db.scalar(stmt)

    def list_submissions(self, user_id: int) -> list[KycSubmission]:
        stmt = (
            select(KycSubmission)
            .options(selectinload(KycSubmission.reviews))
            .where(KycSubmission.user_id == user_id)
            .order_by(KycSubmission.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def create_submission(
        self,
        *,
        user_id: int,
        submission_reference: str,
        verification_status: str = "INCOMPLETE",
    ) -> KycSubmission:
        record = KycSubmission(
            user_id=user_id,
            submission_reference=submission_reference,
            verification_status=verification_status,
            identity_status="NOT_STARTED",
            address_status="NOT_STARTED",
        )
        self.db.add(record)
        self.db.flush()
        return record

    def list_documents_for_submission(self, submission_id: int) -> list[KycDocument]:
        stmt = (
            select(KycDocument)
            .where(
                KycDocument.submission_id == submission_id,
                KycDocument.document_status != "REMOVED",
            )
            .order_by(KycDocument.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_documents_for_user(self, user_id: int) -> list[KycDocument]:
        stmt = (
            select(KycDocument)
            .where(
                KycDocument.user_id == user_id,
                KycDocument.document_status != "REMOVED",
            )
            .order_by(KycDocument.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_document_by_id(self, document_id: int) -> KycDocument | None:
        stmt = select(KycDocument).where(KycDocument.id == document_id)
        return self.db.scalar(stmt)

    def create_document(
        self,
        *,
        submission_id: int,
        user_id: int,
        document_type: str,
        document_category: str,
        storage_reference: str,
        original_filename: str,
        mime_type: str,
        file_size: int,
        document_expiry_date,
        document_issue_date,
        uploaded_at: datetime,
    ) -> KycDocument:
        doc = KycDocument(
            submission_id=submission_id,
            user_id=user_id,
            document_type=document_type,
            document_category=document_category,
            storage_reference=storage_reference,
            original_filename=original_filename,
            mime_type=mime_type,
            file_size=file_size,
            document_expiry_date=document_expiry_date,
            document_issue_date=document_issue_date,
            document_status="UPLOADED",
            uploaded_at=uploaded_at,
        )
        self.db.add(doc)
        self.db.flush()
        return doc

    def add_review_history(
        self,
        *,
        submission_id: int,
        reviewer_id: int | None,
        previous_status: str,
        new_status: str,
        review_reason: str | None,
    ) -> KycReviewHistory:
        record = KycReviewHistory(
            submission_id=submission_id,
            reviewer_id=reviewer_id,
            previous_status=previous_status,
            new_status=new_status,
            review_reason=review_reason,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(record)
        self.db.flush()
        return record

    def create_notification_once(
        self,
        *,
        user_id: int,
        event_key: str,
        category: str,
        title: str,
        message: str,
        tone: str = "gold",
    ) -> UserNotification | None:
        existing = self.db.scalar(
            select(UserNotification).where(
                UserNotification.user_id == user_id,
                UserNotification.event_key == event_key,
            )
        )
        if existing is not None:
            return None
        record = UserNotification(
            user_id=user_id,
            event_key=event_key,
            category=category,
            title=title,
            message=message,
            tone=tone,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def list_notifications(self, user_id: int, limit: int = 50) -> list[UserNotification]:
        stmt = (
            select(UserNotification)
            .where(UserNotification.user_id == user_id)
            .order_by(UserNotification.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def mark_all_notifications_read(self, user_id: int) -> None:
        stmt = (
            update(UserNotification)
            .where(UserNotification.user_id == user_id, UserNotification.is_read.is_(False))
            .values(is_read=True)
        )
        self.db.execute(stmt)

    def mark_notification_read(self, user_id: int, notification_id: int) -> bool:
        notif = self.db.scalar(
            select(UserNotification).where(
                UserNotification.id == notification_id,
                UserNotification.user_id == user_id,
            )
        )
        if notif is None:
            return False
        notif.is_read = True
        self.db.flush()
        return True

    def delete_notification(self, user_id: int, notification_id: int) -> bool:
        notif = self.db.scalar(
            select(UserNotification).where(
                UserNotification.id == notification_id,
                UserNotification.user_id == user_id,
            )
        )
        if notif is None:
            return False
        self.db.delete(notif)
        self.db.flush()
        return True
