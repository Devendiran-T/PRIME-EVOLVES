"""PRD 16 notification preferences, delivery logs, support tickets, chat, and FAQs."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0021_prd16_notifications_support"
down_revision: str | None = "0020_prd15_history_exports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PK = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "notification_preferences",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("channel", sa.String(length=24), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "channel", "category", name="uq_notif_pref_user_channel_cat"),
    )
    op.create_index("ix_notification_preferences_user_id", "notification_preferences", ["user_id"])

    op.create_table(
        "notification_delivery_logs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("notification_id", PK, sa.ForeignKey("user_notifications.id", ondelete="SET NULL"), nullable=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("email_reference", sa.String(length=64), nullable=True),
        sa.Column("channel", sa.String(length=24), nullable=False),
        sa.Column("template_name", sa.String(length=64), nullable=True),
        sa.Column("recipient", sa.String(length=255), nullable=True),
        sa.Column("provider_reference", sa.String(length=120), nullable=True),
        sa.Column("delivery_status", sa.String(length=32), nullable=False, server_default="QUEUED"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failure_reason", sa.String(length=500), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_notif_delivery_user_channel", "notification_delivery_logs", ["user_id", "channel"])

    op.create_table(
        "support_tickets",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("ticket_reference", sa.String(length=40), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False, server_default="NORMAL"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
        sa.Column("assigned_agent_id", PK, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("related_reference", sa.String(length=80), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("ticket_reference", name="uq_support_tickets_ref"),
    )
    op.create_index("ix_support_tickets_user_id", "support_tickets", ["user_id"])
    op.create_index("ix_support_tickets_user_status", "support_tickets", ["user_id", "status"])

    op.create_table(
        "support_conversations",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("conversation_reference", sa.String(length=48), nullable=False),
        sa.Column("assigned_agent_id", PK, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED"),
        sa.Column("queue_position", sa.Integer(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("conversation_reference", name="uq_support_conv_ref"),
    )
    op.create_index("ix_support_conv_user_status", "support_conversations", ["user_id", "status"])

    op.create_table(
        "support_messages",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("ticket_id", PK, sa.ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=True),
        sa.Column("conversation_id", PK, sa.ForeignKey("support_conversations.id", ondelete="CASCADE"), nullable=True),
        sa.Column("sender_user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sender_type", sa.String(length=24), nullable=False, server_default="USER"),
        sa.Column("message_content", sa.Text(), nullable=False),
        sa.Column("is_internal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_support_messages_ticket_created", "support_messages", ["ticket_id", "created_at"])

    op.create_table(
        "support_attachments",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("ticket_id", PK, sa.ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message_id", PK, sa.ForeignKey("support_messages.id", ondelete="SET NULL"), nullable=True),
        sa.Column("file_reference", sa.String(length=120), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("uploaded_by", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("file_reference", name="uq_support_attachments_ref"),
    )
    op.create_index("ix_support_attachments_ticket_id", "support_attachments", ["ticket_id"])

    op.create_table(
        "support_faq_articles",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("summary", sa.String(length=400), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("helpful_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("not_helpful_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("publication_status", sa.String(length=24), nullable=False, server_default="PUBLISHED"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_support_faq_cat_pub", "support_faq_articles", ["category", "publication_status"])

    op.create_table(
        "support_ticket_status_history",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("ticket_id", PK, sa.ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("changed_by", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_support_ticket_hist_tid", "support_ticket_status_history", ["ticket_id"])


def downgrade() -> None:
    op.drop_index("ix_support_ticket_hist_tid", table_name="support_ticket_status_history")
    op.drop_table("support_ticket_status_history")
    op.drop_index("ix_support_faq_cat_pub", table_name="support_faq_articles")
    op.drop_table("support_faq_articles")
    op.drop_index("ix_support_attachments_ticket_id", table_name="support_attachments")
    op.drop_table("support_attachments")
    op.drop_index("ix_support_messages_ticket_created", table_name="support_messages")
    op.drop_table("support_messages")
    op.drop_index("ix_support_conv_user_status", table_name="support_conversations")
    op.drop_table("support_conversations")
    op.drop_index("ix_support_tickets_user_status", table_name="support_tickets")
    op.drop_index("ix_support_tickets_user_id", table_name="support_tickets")
    op.drop_table("support_tickets")
    op.drop_index("ix_notif_delivery_user_channel", table_name="notification_delivery_logs")
    op.drop_table("notification_delivery_logs")
    op.drop_index("ix_notification_preferences_user_id", table_name="notification_preferences")
    op.drop_table("notification_preferences")
