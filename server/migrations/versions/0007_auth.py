"""Login through the sales bot (stage 6A): login_requests (a link opened in the bot, bound to the browser that asked),
login_codes (6-digit codes from /kod, only an HMAC stored), sessions (only sha256 of the cookie token stored);
one review per customer and target.

Revision ID: 0007_auth
Revises: 0006_card_transfer
Create Date: 2026-12-16
"""
import sqlalchemy as sa
from alembic import op

revision = "0007_auth"
down_revision = "0006_card_transfer"
branch_labels = None
depends_on = None


def _ts(name: str, nullable: bool = False, default: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable,
                     server_default=sa.text("now()") if default else None)


def _customer_fk(table: str, nullable: bool) -> list:
    return [sa.Column("customer_id", sa.BigInteger(), nullable=nullable),
            sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], name=op.f(f"fk_{table}_customer_id_customers"),
                                    ondelete="CASCADE")]


def upgrade() -> None:
    op.create_table(
        "login_requests",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("browser_hash", sa.Text(), nullable=False),
        sa.Column("tg_id", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.Text(), server_default=sa.text("'pending'"), nullable=False),
        *_customer_fk("login_requests", True),
        _ts("created_at", default=True),
        _ts("expires_at"),
        sa.CheckConstraint("status in ('pending','confirmed','used','expired')", name=op.f("ck_login_requests_status")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_login_requests")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_login_requests_token_hash")),
    )
    op.create_index(op.f("ix_login_requests_browser_hash"), "login_requests", ["browser_hash"])
    op.create_index(op.f("ix_login_requests_tg_id"), "login_requests", ["tg_id"])
    op.create_index(op.f("ix_login_requests_expires_at"), "login_requests", ["expires_at"])
    op.create_table(
        "login_codes",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        *_customer_fk("login_codes", False),
        sa.Column("code_hash", sa.Text(), nullable=False),
        sa.Column("tries", sa.Integer(), server_default=sa.text("0"), nullable=False),
        _ts("created_at", default=True),
        _ts("expires_at"),
        _ts("used_at", nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_login_codes")),
    )
    op.create_index(op.f("ix_login_codes_code_hash"), "login_codes", ["code_hash"])
    op.create_index(op.f("ix_login_codes_customer_id"), "login_codes", ["customer_id"])
    op.create_index(op.f("ix_login_codes_expires_at"), "login_codes", ["expires_at"])
    op.create_table(
        "sessions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        *_customer_fk("sessions", False),
        _ts("created_at", default=True),
        _ts("expires_at"),
        _ts("last_seen_at", default=True),
        _ts("revoked_at", nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessions")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sessions_token_hash")),
    )
    op.create_index(op.f("ix_sessions_customer_id"), "sessions", ["customer_id"])
    op.create_index("uq_reviews_customer_product", "reviews", ["customer_id", "product_id"], unique=True,
                    postgresql_where=sa.text("target_kind = 'product'"))
    op.create_index("uq_reviews_customer_master", "reviews", ["customer_id", "master_id"], unique=True,
                    postgresql_where=sa.text("target_kind = 'master'"))


def downgrade() -> None:
    op.drop_index("uq_reviews_customer_master", table_name="reviews")
    op.drop_index("uq_reviews_customer_product", table_name="reviews")
    op.drop_table("sessions")
    op.drop_table("login_codes")
    op.drop_table("login_requests")
