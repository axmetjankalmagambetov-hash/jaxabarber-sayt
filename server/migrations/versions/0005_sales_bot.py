"""Sales bot (stage 5): staff copies of notifications, staff invites, order follow tokens, handled Telegram updates,
status_changed_at on orders and course applications.

Revision ID: 0005_sales_bot
Revises: 0004_notify_outbox
Create Date: 2026-12-15

Tokens are stored as sha256 only. No personal data in these tables apart from Telegram chat ids.
"""
import sqlalchemy as sa
from alembic import op

revision = "0005_sales_bot"
down_revision = "0004_notify_outbox"
branch_labels = None
depends_on = None


def _id() -> sa.Column:
    return sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False)


def _created(name: str = "created_at") -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False)


def upgrade() -> None:
    op.create_table(
        "tg_messages",
        _id(),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("ref_id", sa.BigInteger(), nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("message_id", sa.BigInteger(), nullable=False),
        _created(),
        sa.CheckConstraint("kind in ('order','course_application')", name=op.f("ck_tg_messages_kind")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tg_messages")),
        sa.UniqueConstraint("kind", "ref_id", "chat_id", name=op.f("uq_tg_messages_kind_ref_id_chat_id")),
    )
    op.create_table(
        "staff_invites",
        _id(),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("created_by", sa.BigInteger(), nullable=False),
        _created(),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role in ('manager','owner')", name=op.f("ck_staff_invites_role")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_staff_invites")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_staff_invites_token_hash")),
    )
    op.create_table(
        "order_follows",
        _id(),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        _created(),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], name=op.f("fk_order_follows_order_id_orders"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_order_follows")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_order_follows_token_hash")),
    )
    op.create_index(op.f("ix_order_follows_order_id"), "order_follows", ["order_id"])
    op.create_table(
        "tg_updates",
        sa.Column("update_id", sa.BigInteger(), autoincrement=False, nullable=False),
        _created("seen_at"),
        sa.PrimaryKeyConstraint("update_id", name=op.f("pk_tg_updates")),
    )
    op.add_column("orders", sa.Column("status_changed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("course_applications", sa.Column("status_changed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("course_applications", "status_changed_at")
    op.drop_column("orders", "status_changed_at")
    op.drop_table("tg_updates")
    op.drop_index(op.f("ix_order_follows_order_id"), table_name="order_follows")
    op.drop_table("order_follows")
    op.drop_table("staff_invites")
    op.drop_table("tg_messages")
