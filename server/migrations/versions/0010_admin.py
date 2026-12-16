"""Stage 7 (admin): bundle composition snapshot per order line (cancel returns stock by it, even after the admin
edits the bundle), product_media kind 'spin' (360° frames), audit_log index by time (owner's log view).

Revision ID: 0010_admin
Revises: 0009_salon_bot_links
Create Date: 2026-12-16
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0010_admin"
down_revision = "0009_salon_bot_links"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("order_items", sa.Column("parts", JSONB(), nullable=True))
    # existing bundle lines: snapshot the composition they were reserved with (bundles were not editable before)
    op.execute("""update order_items oi set parts = sub.parts
                  from (select bundle_id, jsonb_agg(jsonb_build_array(product_id, qty) order by product_id) as parts
                        from bundle_items group by bundle_id) sub
                  where oi.kind = 'bundle' and oi.bundle_id = sub.bundle_id and oi.parts is null""")
    op.drop_constraint(op.f("ck_product_media_kind"), "product_media", type_="check")
    op.create_check_constraint(op.f("ck_product_media_kind"), "product_media", "kind in ('front','back','gallery','spin')")
    op.create_index("ix_audit_log_created_at", "audit_log", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_audit_log_created_at", table_name="audit_log")
    op.execute("delete from product_media where kind = 'spin'")
    op.drop_constraint(op.f("ck_product_media_kind"), "product_media", type_="check")
    op.create_check_constraint(op.f("ck_product_media_kind"), "product_media", "kind in ('front','back','gallery')")
    op.drop_column("order_items", "parts")
