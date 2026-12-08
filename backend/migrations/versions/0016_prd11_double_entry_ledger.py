"""Add PRD 11 double-entry ledger, currency configs, and wallet audit logs.

Revision ID: 0016_prd11_double_entry_ledger
Revises: 0015_prd10_provider_architecture
Create Date: 2026-12-08 15:35:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0016_prd11_double_entry_ledger"
down_revision: Union[str, None] = "0015_prd10_provider_architecture"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "currency_configs",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("code", sa.String(16), unique=True, nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("symbol", sa.String(8), nullable=False),
        sa.Column("decimal_precision", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "wallet_accounts",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "wallet_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("demo_wallets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("account_code", sa.String(48), nullable=False),
        sa.Column("account_name", sa.String(120), nullable=False),
        sa.Column("account_type", sa.String(32), nullable=False),
        sa.Column("normal_balance", sa.String(16), nullable=False),
        sa.Column("currency_code", sa.String(16), nullable=False, server_default="USD"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("wallet_id", "account_code", name="uq_wallet_account_code"),
    )
    op.create_index("ix_wallet_accounts_wallet", "wallet_accounts", ["wallet_id"])

    op.create_table(
        "ledger_journals",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("journal_reference", sa.String(64), unique=True, nullable=False),
        sa.Column("transaction_reference", sa.String(64), nullable=False),
        sa.Column("transaction_type", sa.String(48), nullable=False),
        sa.Column(
            "wallet_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("demo_wallets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="POSTED"),
        sa.Column("idempotency_key", sa.String(128), unique=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_ledger_journals_wallet_created",
        "ledger_journals",
        ["wallet_id", "created_at"],
    )
    op.create_index(
        "ix_ledger_journals_tx_ref",
        "ledger_journals",
        ["transaction_reference"],
    )

    op.create_table(
        "ledger_entries",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "journal_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("ledger_journals.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "wallet_account_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("wallet_accounts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("debit_amount", sa.Numeric(18, 8), nullable=False, server_default="0"),
        sa.Column("credit_amount", sa.Numeric(18, 8), nullable=False, server_default="0"),
        sa.Column("currency_code", sa.String(16), nullable=False, server_default="USD"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ledger_entries_journal", "ledger_entries", ["journal_id"])
    op.create_index("ix_ledger_entries_account", "ledger_entries", ["wallet_account_id"])

    op.create_table(
        "wallet_audit_logs",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "wallet_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("demo_wallets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("old_value_json", sa.JSON(), nullable=True),
        sa.Column("new_value_json", sa.JSON(), nullable=True),
        sa.Column(
            "performed_by",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_wallet_audit_logs_wallet_ts",
        "wallet_audit_logs",
        ["wallet_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_wallet_audit_logs_wallet_ts", table_name="wallet_audit_logs")
    op.drop_table("wallet_audit_logs")
    op.drop_index("ix_ledger_entries_account", table_name="ledger_entries")
    op.drop_index("ix_ledger_entries_journal", table_name="ledger_entries")
    op.drop_table("ledger_entries")
    op.drop_index("ix_ledger_journals_tx_ref", table_name="ledger_journals")
    op.drop_index("ix_ledger_journals_wallet_created", table_name="ledger_journals")
    op.drop_table("ledger_journals")
    op.drop_index("ix_wallet_accounts_wallet", table_name="wallet_accounts")
    op.drop_table("wallet_accounts")
    op.drop_table("currency_configs")
