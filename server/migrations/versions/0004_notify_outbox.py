"""notify_outbox (Telegram notifications, delivered from stage 6), idempotency columns for orders and applications,
orders.free_delivery (free delivery once per customer, by phone)

Revision ID: 0004_notify_outbox
Revises: 0003_rate_limits
Create Date: 2026-12-15

The outbox payload holds ids and numbers only (no names or phones): contacts are read at send time.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004_notify_outbox"
down_revision = "0003_rate_limits"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "notify_outbox",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.Text(), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("tries", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("next_try_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind in ('order_new','course_application','order_status')", name=op.f("ck_notify_outbox_kind")),
        sa.CheckConstraint("status in ('pending','sent','failed')", name=op.f("ck_notify_outbox_status")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notify_outbox")),
    )
    op.create_index(op.f("ix_notify_outbox_status_next_try_at"), "notify_outbox", ["status", "next_try_at"])
    op.add_column("orders", sa.Column("request_hash", sa.Text(), nullable=True))
    op.add_column("orders", sa.Column("free_delivery", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.create_index(op.f("ix_order_contacts_phone"), "order_contacts", ["phone"])
    op.add_column("course_applications", sa.Column("idempotency_key", sa.Text(), nullable=True))
    op.add_column("course_applications", sa.Column("request_hash", sa.Text(), nullable=True))
    op.create_unique_constraint(
        op.f("uq_course_applications_idempotency_key"), "course_applications", ["idempotency_key"]
    )


def downgrade() -> None:
    op.drop_constraint(op.f("uq_course_applications_idempotency_key"), "course_applications", type_="unique")
    op.drop_column("course_applications", "request_hash")
    op.drop_column("course_applications", "idempotency_key")
    op.drop_index(op.f("ix_order_contacts_phone"), table_name="order_contacts")
    op.drop_column("orders", "free_delivery")
    op.drop_column("orders", "request_hash")
    op.drop_index(op.f("ix_notify_outbox_status_next_try_at"), table_name="notify_outbox")
    op.drop_table("notify_outbox")
