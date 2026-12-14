"""initial schema: every table of stages 1-10

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-14

Generated from jaxa_api/models.py (alembic ops render), then checked by hand. Later changes go in new revisions.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy import Text
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('bundles',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('sample', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('discount_pct', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('tint', sa.Text(), nullable=True),
    sa.Column('title', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('subtitle', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('discount_pct >= 0 and discount_pct <= 90', name=op.f('ck_bundles_discount_pct')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_bundles')),
    sa.UniqueConstraint('slug', name=op.f('uq_bundles_slug'))
    )
    op.create_table('categories',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('name', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('tint', sa.Text(), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('product','work')", name=op.f('ck_categories_kind')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_categories')),
    sa.UniqueConstraint('kind', 'slug', name=op.f('uq_categories_kind_slug'))
    )
    op.create_table('customers',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('tg_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=True),
    sa.Column('phone', sa.Text(), nullable=True),
    sa.Column('lang', sa.Text(), nullable=True),
    sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_customers')),
    sa.UniqueConstraint('tg_id', name=op.f('uq_customers_tg_id'))
    )
    op.create_table('masters',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('sample', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('badge_type', sa.Text(), nullable=True),
    sa.Column('experience_years', sa.Integer(), nullable=True),
    sa.Column('rating', sa.Numeric(precision=2, scale=1), nullable=True),
    sa.Column('avatar', sa.Text(), nullable=True),
    sa.Column('monogram', sa.Text(), nullable=True),
    sa.Column('tint', sa.Text(), nullable=True),
    sa.Column('schedule', sa.Text(), nullable=True),
    sa.Column('role', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('bio', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('specialties', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('bot_slug', sa.Text(), nullable=True),
    sa.Column('starting_price', sa.Integer(), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('experience_years is null or experience_years >= 0', name=op.f('ck_masters_experience_years')),
    sa.CheckConstraint('rating is null or (rating >= 0 and rating <= 5)', name=op.f('ck_masters_rating')),
    sa.CheckConstraint('starting_price is null or starting_price >= 0', name=op.f('ck_masters_starting_price')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_masters')),
    sa.UniqueConstraint('slug', name=op.f('uq_masters_slug'))
    )
    op.create_table('addresses',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('customer_id', sa.BigInteger(), nullable=False),
    sa.Column('label', sa.Text(), nullable=True),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], name=op.f('fk_addresses_customer_id_customers'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_addresses'))
    )
    op.create_index(op.f('ix_addresses_customer_id'), 'addresses', ['customer_id'], unique=False)
    op.create_table('courses',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('sample', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('mentor_master_id', sa.BigInteger(), nullable=True),
    sa.Column('price', sa.Integer(), nullable=False),
    sa.Column('old_price', sa.Integer(), nullable=True),
    sa.Column('lessons_count', sa.Integer(), nullable=True),
    sa.Column('duration', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('format', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('level', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('certificate', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('cover', sa.Text(), nullable=True),
    sa.Column('title', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('description', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('modules', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('lessons_count is null or lessons_count > 0', name=op.f('ck_courses_lessons_count')),
    sa.CheckConstraint('old_price is null or old_price >= 0', name=op.f('ck_courses_old_price')),
    sa.CheckConstraint('price >= 0', name=op.f('ck_courses_price')),
    sa.ForeignKeyConstraint(['mentor_master_id'], ['masters.id'], name=op.f('fk_courses_mentor_master_id_masters'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_courses')),
    sa.UniqueConstraint('slug', name=op.f('uq_courses_slug'))
    )
    op.create_index(op.f('ix_courses_mentor_master_id'), 'courses', ['mentor_master_id'], unique=False)
    op.create_table('master_services',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('master_id', sa.BigInteger(), nullable=False),
    sa.Column('name', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('minutes', sa.Integer(), nullable=False),
    sa.Column('price', sa.Integer(), nullable=False),
    sa.Column('bot_service_id', sa.BigInteger(), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('minutes > 0', name=op.f('ck_master_services_minutes')),
    sa.CheckConstraint('price >= 0', name=op.f('ck_master_services_price')),
    sa.ForeignKeyConstraint(['master_id'], ['masters.id'], name=op.f('fk_master_services_master_id_masters'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_master_services'))
    )
    op.create_index(op.f('ix_master_services_master_id'), 'master_services', ['master_id'], unique=False)
    op.execute("CREATE SEQUENCE order_number_seq START 1")
    op.create_table('orders',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('number', sa.Text(), server_default=sa.text("'JB-' || lpad(nextval('order_number_seq')::text, 5, '0')"), nullable=False),
    sa.Column('customer_id', sa.BigInteger(), nullable=True),
    sa.Column('status', sa.Text(), server_default=sa.text("'new'"), nullable=False),
    sa.Column('delivery_method', sa.Text(), nullable=False),
    sa.Column('subtotal', sa.Integer(), nullable=False),
    sa.Column('discount_total', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('delivery_fee', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('total', sa.Integer(), nullable=False),
    sa.Column('payment_method', sa.Text(), server_default=sa.text("'cash'"), nullable=False),
    sa.Column('payment_status', sa.Text(), server_default=sa.text("'unpaid'"), nullable=False),
    sa.Column('lang', sa.Text(), nullable=True),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('view_token_hash', sa.Text(), nullable=True),
    sa.Column('idempotency_key', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("delivery_method in ('pickup','delivery')", name=op.f('ck_orders_delivery_method')),
    sa.CheckConstraint("payment_method in ('cash','card_on_site','click','payme')", name=op.f('ck_orders_payment_method')),
    sa.CheckConstraint("payment_status in ('unpaid','paid','refunded','cancelled')", name=op.f('ck_orders_payment_status')),
    sa.CheckConstraint("status in ('new','preparing','ready','delivered','cancelled')", name=op.f('ck_orders_status')),
    sa.CheckConstraint('subtotal >= 0 and discount_total >= 0 and delivery_fee >= 0 and total >= 0', name=op.f('ck_orders_money')),
    sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], name=op.f('fk_orders_customer_id_customers'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_orders')),
    sa.UniqueConstraint('idempotency_key', name=op.f('uq_orders_idempotency_key')),
    sa.UniqueConstraint('number', name=op.f('uq_orders_number'))
    )
    op.create_index(op.f('ix_orders_customer_id'), 'orders', ['customer_id'], unique=False)
    op.create_table('products',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('collections', postgresql.ARRAY(Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('hair_types', postgresql.ARRAY(Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('sample', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('price', sa.Integer(), nullable=False),
    sa.Column('old_price', sa.Integer(), nullable=True),
    sa.Column('stock_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('volume', sa.Text(), nullable=True),
    sa.Column('tint', sa.Text(), nullable=True),
    sa.Column('image', sa.Text(), nullable=True),
    sa.Column('name', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('description', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('notes', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('mxik_code', sa.Text(), nullable=True),
    sa.Column('package_code', sa.Text(), nullable=True),
    sa.Column('vat_percent', sa.SmallInteger(), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("mxik_code is null or mxik_code ~ '^[0-9]{17}$'", name=op.f('ck_products_mxik_code')),
    sa.CheckConstraint('old_price is null or old_price >= 0', name=op.f('ck_products_old_price')),
    sa.CheckConstraint('price >= 0', name=op.f('ck_products_price')),
    sa.CheckConstraint('stock_count >= 0', name=op.f('ck_products_stock_count')),
    sa.CheckConstraint('vat_percent is null or (vat_percent >= 0 and vat_percent <= 100)', name=op.f('ck_products_vat_percent')),
    sa.ForeignKeyConstraint(['category_id'], ['categories.id'], name=op.f('fk_products_category_id_categories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_products')),
    sa.UniqueConstraint('slug', name=op.f('uq_products_slug'))
    )
    op.create_index(op.f('ix_products_category_id'), 'products', ['category_id'], unique=False)
    op.create_table('staff',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('tg_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('role', sa.Text(), nullable=False),
    sa.Column('master_id', sa.BigInteger(), nullable=True),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role <> 'master' or master_id is not null", name=op.f('ck_staff_master_needs_master_id')),
    sa.CheckConstraint("role in ('owner','manager','master')", name=op.f('ck_staff_role')),
    sa.ForeignKeyConstraint(['master_id'], ['masters.id'], name=op.f('fk_staff_master_id_masters'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_staff')),
    sa.UniqueConstraint('tg_id', name=op.f('uq_staff_tg_id'))
    )
    op.create_index(op.f('ix_staff_master_id'), 'staff', ['master_id'], unique=False)
    op.create_table('audit_log',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('staff_id', sa.BigInteger(), nullable=True),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('entity', sa.Text(), nullable=False),
    sa.Column('entity_id', sa.Text(), nullable=True),
    sa.Column('diff', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['staff_id'], ['staff.id'], name=op.f('fk_audit_log_staff_id_staff'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_log'))
    )
    op.create_index(op.f('ix_audit_log_staff_id'), 'audit_log', ['staff_id'], unique=False)
    op.create_table('bundle_items',
    sa.Column('bundle_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('qty', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.CheckConstraint('qty > 0', name=op.f('ck_bundle_items_qty')),
    sa.ForeignKeyConstraint(['bundle_id'], ['bundles.id'], name=op.f('fk_bundle_items_bundle_id_bundles'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_bundle_items_product_id_products'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('bundle_id', 'product_id', name=op.f('pk_bundle_items'))
    )
    op.create_index(op.f('ix_bundle_items_product_id'), 'bundle_items', ['product_id'], unique=False)
    op.create_table('course_applications',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('course_id', sa.BigInteger(), nullable=False),
    sa.Column('customer_id', sa.BigInteger(), nullable=True),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('phone', sa.Text(), nullable=False),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('lang', sa.Text(), nullable=True),
    sa.Column('status', sa.Text(), server_default=sa.text("'new'"), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('new','contacted','enrolled','rejected')", name=op.f('ck_course_applications_status')),
    sa.ForeignKeyConstraint(['course_id'], ['courses.id'], name=op.f('fk_course_applications_course_id_courses'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], name=op.f('fk_course_applications_customer_id_customers'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_course_applications'))
    )
    op.create_index(op.f('ix_course_applications_course_id'), 'course_applications', ['course_id'], unique=False)
    op.create_index(op.f('ix_course_applications_customer_id'), 'course_applications', ['customer_id'], unique=False)
    op.create_table('events',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('master_id', sa.BigInteger(), nullable=True),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('path', sa.Text(), nullable=True),
    sa.Column('lang', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['master_id'], ['masters.id'], name=op.f('fk_events_master_id_masters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_events_product_id_products'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_events'))
    )
    op.create_index(op.f('ix_events_master_id'), 'events', ['master_id'], unique=False)
    op.create_index(op.f('ix_events_product_id'), 'events', ['product_id'], unique=False)
    op.create_table('favorites',
    sa.Column('customer_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], name=op.f('fk_favorites_customer_id_customers'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_favorites_product_id_products'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('customer_id', 'product_id', name=op.f('pk_favorites'))
    )
    op.create_index(op.f('ix_favorites_product_id'), 'favorites', ['product_id'], unique=False)
    op.create_table('master_works',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('master_id', sa.BigInteger(), nullable=True),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('title', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('description', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('image', sa.Text(), nullable=True),
    sa.Column('duration_min', sa.Integer(), nullable=True),
    sa.Column('sample', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('duration_min is null or duration_min > 0', name=op.f('ck_master_works_duration_min')),
    sa.ForeignKeyConstraint(['category_id'], ['categories.id'], name=op.f('fk_master_works_category_id_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['master_id'], ['masters.id'], name=op.f('fk_master_works_master_id_masters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_master_works_product_id_products'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_master_works')),
    sa.UniqueConstraint('slug', name=op.f('uq_master_works_slug'))
    )
    op.create_index(op.f('ix_master_works_category_id'), 'master_works', ['category_id'], unique=False)
    op.create_index(op.f('ix_master_works_master_id'), 'master_works', ['master_id'], unique=False)
    op.create_index(op.f('ix_master_works_product_id'), 'master_works', ['product_id'], unique=False)
    op.create_table('order_contacts',
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('phone', sa.Text(), nullable=False),
    sa.Column('address', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_order_contacts_order_id_orders'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('order_id', name=op.f('pk_order_contacts'))
    )
    op.create_table('order_items',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('bundle_id', sa.BigInteger(), nullable=True),
    sa.Column('title', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('unit_price', sa.Integer(), nullable=False),
    sa.Column('qty', sa.Integer(), nullable=False),
    sa.Column('line_total', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(kind = 'product' and product_id is not null and bundle_id is null) or (kind = 'bundle' and bundle_id is not null and product_id is null)", name=op.f('ck_order_items_target')),
    sa.CheckConstraint("kind in ('product','bundle')", name=op.f('ck_order_items_kind')),
    sa.CheckConstraint('qty > 0 and unit_price >= 0 and line_total >= 0', name=op.f('ck_order_items_money')),
    sa.ForeignKeyConstraint(['bundle_id'], ['bundles.id'], name=op.f('fk_order_items_bundle_id_bundles'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_order_items_order_id_orders'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_order_items_product_id_products'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_order_items'))
    )
    op.create_index(op.f('ix_order_items_bundle_id'), 'order_items', ['bundle_id'], unique=False)
    op.create_index(op.f('ix_order_items_order_id'), 'order_items', ['order_id'], unique=False)
    op.create_index(op.f('ix_order_items_product_id'), 'order_items', ['product_id'], unique=False)
    op.create_table('payments',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('amount', sa.Integer(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'pending'"), nullable=False),
    sa.Column('provider_txn_id', sa.Text(), nullable=True),
    sa.Column('provider_state', sa.Integer(), nullable=True),
    sa.Column('payload', postgresql.JSONB(astext_type=Text()), nullable=True),
    sa.Column('performed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancel_reason', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("provider in ('cash','card_on_site','click','payme')", name=op.f('ck_payments_provider')),
    sa.CheckConstraint("status in ('pending','paid','cancelled','refunded')", name=op.f('ck_payments_status')),
    sa.CheckConstraint('amount >= 0', name=op.f('ck_payments_amount')),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_payments_order_id_orders'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_payments')),
    sa.UniqueConstraint('provider', 'provider_txn_id', name=op.f('uq_payments_provider_provider_txn_id'))
    )
    op.create_index(op.f('ix_payments_order_id'), 'payments', ['order_id'], unique=False)
    op.create_table('product_media',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('path', sa.Text(), nullable=False),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('front','back','gallery')", name=op.f('ck_product_media_kind')),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_product_media_product_id_products'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_product_media'))
    )
    op.create_index(op.f('ix_product_media_product_id'), 'product_media', ['product_id'], unique=False)
    op.create_table('reviews',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('customer_id', sa.BigInteger(), nullable=False),
    sa.Column('target_kind', sa.Text(), nullable=False),
    sa.Column('master_id', sa.BigInteger(), nullable=True),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('rating', sa.SmallInteger(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('reply', sa.Text(), nullable=True),
    sa.Column('replied_by', sa.BigInteger(), nullable=True),
    sa.Column('hidden', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(target_kind = 'master' and master_id is not null and product_id is null) or (target_kind = 'product' and product_id is not null and master_id is null)", name=op.f('ck_reviews_target')),
    sa.CheckConstraint("target_kind in ('master','product')", name=op.f('ck_reviews_target_kind')),
    sa.CheckConstraint('char_length(text) <= 1000', name=op.f('ck_reviews_text_length')),
    sa.CheckConstraint('rating between 1 and 5', name=op.f('ck_reviews_rating')),
    sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], name=op.f('fk_reviews_customer_id_customers'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['master_id'], ['masters.id'], name=op.f('fk_reviews_master_id_masters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_reviews_product_id_products'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['replied_by'], ['staff.id'], name=op.f('fk_reviews_replied_by_staff'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reviews'))
    )
    op.create_index(op.f('ix_reviews_customer_id'), 'reviews', ['customer_id'], unique=False)
    op.create_index(op.f('ix_reviews_master_id'), 'reviews', ['master_id'], unique=False)
    op.create_index(op.f('ix_reviews_product_id'), 'reviews', ['product_id'], unique=False)
    op.create_index(op.f('ix_reviews_replied_by'), 'reviews', ['replied_by'], unique=False)
    op.create_table('settings',
    sa.Column('key', sa.Text(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=Text()), nullable=False),
    sa.Column('updated_by', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['updated_by'], ['staff.id'], name=op.f('fk_settings_updated_by_staff'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_settings'))
    )
    op.create_index(op.f('ix_settings_updated_by'), 'settings', ['updated_by'], unique=False)
    op.create_table('master_portfolio',
    sa.Column('master_id', sa.BigInteger(), nullable=False),
    sa.Column('work_id', sa.BigInteger(), nullable=False),
    sa.Column('sort', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.ForeignKeyConstraint(['master_id'], ['masters.id'], name=op.f('fk_master_portfolio_master_id_masters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['work_id'], ['master_works.id'], name=op.f('fk_master_portfolio_work_id_master_works'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('master_id', 'work_id', name=op.f('pk_master_portfolio'))
    )
    op.create_index(op.f('ix_master_portfolio_work_id'), 'master_portfolio', ['work_id'], unique=False)
    


def downgrade() -> None:
    op.drop_table('master_portfolio')
    op.drop_table('settings')
    op.drop_table('reviews')
    op.drop_table('product_media')
    op.drop_table('payments')
    op.drop_table('order_items')
    op.drop_table('order_contacts')
    op.drop_table('master_works')
    op.drop_table('favorites')
    op.drop_table('events')
    op.drop_table('course_applications')
    op.drop_table('bundle_items')
    op.drop_table('audit_log')
    op.drop_table('staff')
    op.drop_table('products')
    op.drop_table('orders')
    op.drop_table('master_services')
    op.drop_table('courses')
    op.drop_table('addresses')
    op.drop_table('masters')
    op.drop_table('customers')
    op.drop_table('categories')
    op.drop_table('bundles')
    op.execute("DROP SEQUENCE IF EXISTS order_number_seq")
