"""rate_limits: per-key request counters for the write endpoints (stage 3 on)

Revision ID: 0003_rate_limits
Revises: 0002_readonly_role
Create Date: 2026-12-14
"""
import sqlalchemy as sa
from alembic import op

revision = "0003_rate_limits"
down_revision = "0002_readonly_role"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rate_limits",
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.PrimaryKeyConstraint("key", "window_start", name=op.f("pk_rate_limits")),
    )


def downgrade() -> None:
    op.drop_table("rate_limits")
