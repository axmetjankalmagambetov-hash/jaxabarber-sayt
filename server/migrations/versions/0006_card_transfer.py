"""Card transfer payment with a receipt (stage 5b): provider 'card_transfer', order payment status 'checking',
tg_messages kind 'receipt', table payment_receipts (the JPEG lives here only until every staff chat has it; then
only Telegram's file_id stays).

Revision ID: 0006_card_transfer
Revises: 0005_sales_bot
Create Date: 2026-12-16
"""
import sqlalchemy as sa
from alembic import op

revision = "0006_card_transfer"
down_revision = "0005_sales_bot"
branch_labels = None
depends_on = None

OLD_PROVIDERS = "('cash','card_on_site','click','payme')"
NEW_PROVIDERS = "('cash','card_on_site','card_transfer','click','payme')"


def _checks(providers: str, pay_status: str, tg_kinds: str) -> None:
    for table, name, expr in (
        ("orders", "ck_orders_payment_method", f"payment_method in {providers}"),
        ("payments", "ck_payments_provider", f"provider in {providers}"),
        ("orders", "ck_orders_payment_status", f"payment_status in {pay_status}"),
        ("tg_messages", "ck_tg_messages_kind", f"kind in {tg_kinds}"),
    ):
        op.drop_constraint(op.f(name), table, type_="check")
        op.create_check_constraint(op.f(name), table, expr)


def upgrade() -> None:
    _checks(NEW_PROVIDERS, "('unpaid','checking','paid','refunded','cancelled')",
            "('order','course_application','receipt')")
    op.create_table(
        "payment_receipts",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("image", sa.LargeBinary(), nullable=True),
        sa.Column("mime", sa.Text(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("tg_file_id", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("size >= 0", name=op.f("ck_payment_receipts_size")),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], name=op.f("fk_payment_receipts_order_id_orders"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_payment_receipts")),
        sa.UniqueConstraint("order_id", name=op.f("uq_payment_receipts_order_id")),
    )


def downgrade() -> None:
    op.drop_table("payment_receipts")
    _checks(OLD_PROVIDERS, "('unpaid','paid','refunded','cancelled')", "('order','course_application')")
