"""Add extended user profile fields, KYC tables, and user notifications.

Revision ID: 0008_prd03_profile_and_kyc
Revises: 0007_prd02_auth_otp_and_oauth
Create Date: 2026-12-08 12:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from app.models.base import PKType

revision: str = "0008_prd03_profile_and_kyc"
down_revision: Union[str, None] = "0007_prd02_auth_otp_and_oauth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE_KWARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
}


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "phone_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "kyc_status",
            sa.String(length=32),
            nullable=False,
            server_default="NOT_STARTED",
        ),
    )

    op.add_column(
        "user_profiles", sa.Column("date_of_birth", sa.Date(), nullable=True)
    )
    op.add_column(
        "user_profiles", sa.Column("nationality", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "user_profiles", sa.Column("state", sa.String(length=100), nullable=True)
    )
    op.add_column(
        "user_profiles", sa.Column("city", sa.String(length=100), nullable=True)
    )
    op.add_column(
        "user_profiles", sa.Column("postal_code", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "user_profiles",
        sa.Column("residential_address", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "user_profiles",
        sa.Column("profile_photo_reference", sa.String(length=255), nullable=True),
    )

    op.create_table(
        "kyc_submissions",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("user_id", PKType, nullable=False),
        sa.Column("submission_reference", sa.String(length=40), nullable=False),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default="INCOMPLETE",
        ),
        sa.Column(
            "identity_status",
            sa.String(length=32),
            nullable=False,
            server_default="NOT_STARTED",
        ),
        sa.Column(
            "address_status",
            sa.String(length=32),
            nullable=False,
            server_default="NOT_STARTED",
        ),
        sa.Column("personal_details_json", sa.JSON(), nullable=True),
        sa.Column("document_metadata_json", sa.JSON(), nullable=True),
        sa.Column("review_reason", sa.String(length=500), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("submission_reference"),
        **TABLE_KWARGS,
    )
    op.create_index(
        "ix_kyc_submissions_user_status",
        "kyc_submissions",
        ["user_id", "verification_status"],
    )

    op.create_table(
        "kyc_documents",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("submission_id", PKType, nullable=False),
        sa.Column("user_id", PKType, nullable=False),
        sa.Column("document_type", sa.String(length=64), nullable=False),
        sa.Column("document_category", sa.String(length=32), nullable=False),
        sa.Column("storage_reference", sa.String(length=255), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("document_expiry_date", sa.Date(), nullable=True),
        sa.Column("document_issue_date", sa.Date(), nullable=True),
        sa.Column(
            "document_status",
            sa.String(length=32),
            nullable=False,
            server_default="UPLOADED",
        ),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["submission_id"], ["kyc_submissions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_reference"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_kyc_documents_user_id", "kyc_documents", ["user_id"])
    op.create_index(
        "ix_kyc_documents_submission_id", "kyc_documents", ["submission_id"]
    )

    op.create_table(
        "kyc_review_history",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("submission_id", PKType, nullable=False),
        sa.Column("reviewer_id", PKType, nullable=True),
        sa.Column("previous_status", sa.String(length=32), nullable=False),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("review_reason", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["submission_id"], ["kyc_submissions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        **TABLE_KWARGS,
    )
    op.create_index(
        "ix_kyc_review_history_submission", "kyc_review_history", ["submission_id"]
    )

    op.create_table(
        "user_notifications",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("user_id", PKType, nullable=False),
        sa.Column("event_key", sa.String(length=128), nullable=False),
        sa.Column(
            "category", sa.String(length=32), nullable=False, server_default="KYC"
        ),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("tone", sa.String(length=24), nullable=False, server_default="gold"),
        sa.Column(
            "is_read", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "event_key", name="uq_user_notifications_event_key"
        ),
        **TABLE_KWARGS,
    )
    op.create_index(
        "ix_user_notifications_user_read", "user_notifications", ["user_id", "is_read"]
    )


def downgrade() -> None:
    op.drop_index("ix_user_notifications_user_read", table_name="user_notifications")
    op.drop_table("user_notifications")
    op.drop_index("ix_kyc_review_history_submission", table_name="kyc_review_history")
    op.drop_table("kyc_review_history")
    op.drop_index("ix_kyc_documents_submission_id", table_name="kyc_documents")
    op.drop_index("ix_kyc_documents_user_id", table_name="kyc_documents")
    op.drop_table("kyc_documents")
    op.drop_index("ix_kyc_submissions_user_status", table_name="kyc_submissions")
    op.drop_table("kyc_submissions")
    op.drop_column("user_profiles", "profile_photo_reference")
    op.drop_column("user_profiles", "residential_address")
    op.drop_column("user_profiles", "postal_code")
    op.drop_column("user_profiles", "city")
    op.drop_column("user_profiles", "state")
    op.drop_column("user_profiles", "nationality")
    op.drop_column("user_profiles", "date_of_birth")
    op.drop_column("users", "kyc_status")
    op.drop_column("users", "phone_verified")
