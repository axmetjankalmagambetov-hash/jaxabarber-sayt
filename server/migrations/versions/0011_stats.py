"""Stage 7 part B (statistics): time indexes for the period queries (orders, events by kind, course applications).

Revision ID: 0011_stats
Revises: 0010_admin
Create Date: 2026-12-17
"""
from alembic import op

revision = "0011_stats"
down_revision = "0010_admin"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_orders_created_at", "orders", ["created_at"])
    op.create_index("ix_events_kind_created_at", "events", ["kind", "created_at"])
    op.create_index("ix_course_applications_created_at", "course_applications", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_course_applications_created_at", table_name="course_applications")
    op.drop_index("ix_events_kind_created_at", table_name="events")
    op.drop_index("ix_orders_created_at", table_name="orders")
