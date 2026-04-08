"""Initial schema + seed data

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-08
"""
from decimal import Decimal

import bcrypt
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

# ─── Default credentials ────────────────────────────────────────────────────
DEFAULT_USER_EMAIL = "user@example.com"
DEFAULT_USER_PASSWORD = "user1234"
DEFAULT_USER_FULL_NAME = "Test User"

DEFAULT_ADMIN_EMAIL = "admin@example.com"
DEFAULT_ADMIN_PASSWORD = "admin1234"
DEFAULT_ADMIN_FULL_NAME = "Test Admin"


def _hash(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def upgrade() -> None:
    # ── Create tables ──────────────────────────────────────────────────────
    users_table = op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("full_name", sa.String(500), nullable=False),
        sa.Column("hashed_password", sa.Text(), nullable=False),
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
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
    )
    op.create_index("ix_users_email", "users", ["email"])

    accounts_table = op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "balance",
            sa.Numeric(precision=18, scale=2),
            nullable=False,
            server_default="0.00",
        ),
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
    op.create_index("ix_accounts_user_id", "accounts", ["user_id"])

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("transaction_id", sa.String(255), unique=True, nullable=False),
        sa.Column(
            "account_id",
            sa.Integer(),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_payments_transaction_id", "payments", ["transaction_id"])
    op.create_index("ix_payments_account_id", "payments", ["account_id"])
    op.create_index("ix_payments_user_id", "payments", ["user_id"])

    # ── Seed data ──────────────────────────────────────────────────────────
    # Insert test user
    op.bulk_insert(
        users_table,
        [
            {
                "email": DEFAULT_USER_EMAIL,
                "full_name": DEFAULT_USER_FULL_NAME,
                "hashed_password": _hash(DEFAULT_USER_PASSWORD),
                "is_admin": False,
                "is_active": True,
            },
            {
                "email": DEFAULT_ADMIN_EMAIL,
                "full_name": DEFAULT_ADMIN_FULL_NAME,
                "hashed_password": _hash(DEFAULT_ADMIN_PASSWORD),
                "is_admin": True,
                "is_active": True,
            },
        ],
    )

    # Insert a seed account for the test user (user id=1)
    op.execute(
        "INSERT INTO accounts (user_id, balance) VALUES (1, 0.00)"
    )


def downgrade() -> None:
    op.drop_table("payments")
    op.drop_table("accounts")
    op.drop_table("users")
