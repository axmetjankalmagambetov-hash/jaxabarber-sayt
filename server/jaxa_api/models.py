"""All tables of the Jaxa Barber database (stage 1 creates every table later stages need).

Conventions (supabase-postgres-best-practices):
- ids: bigint generated always as identity; lowercase snake_case names.
- money: integer so'm, CHECK (>= 0). Time: timestamptz, UTC, default now().
- statuses and kinds: text + CHECK (no Postgres enums: easier migrations).
- multilingual text: jsonb {"qq","uz","ru","en"} (T below). Lists per language: jsonb {"qq": [..], ...}.
- an index on every foreign key column that does not lead a primary key or unique constraint.
- personal data (names, phones, addresses) only in customers, order_contacts, addresses, course_applications, staff.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Identity,
    Integer,
    LargeBinary,
    MetaData,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text as sql_text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

LANGS = ("qq", "uz", "ru", "en")
PROVIDERS = "('cash','card_on_site','card_transfer','click','payme')"


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)
    type_annotation_map = {dict[str, Any]: JSONB, datetime: DateTime(timezone=True)}


T = dict[str, Any]  # multilingual jsonb


def pk() -> Mapped[int]:
    return mapped_column(BigInteger, Identity(always=True), primary_key=True)


def fk(target: str, *, nullable: bool = False, ondelete: str = "RESTRICT", index: bool = True) -> Mapped[Any]:
    return mapped_column(BigInteger, ForeignKey(target, ondelete=ondelete), nullable=nullable, index=index)


def created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


def updated() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


def sort_col() -> Mapped[int]:
    return mapped_column(Integer, server_default=sql_text("0"), nullable=False)


def active_col() -> Mapped[bool]:
    return mapped_column(Boolean, server_default=sql_text("true"), nullable=False)


def sample_col() -> Mapped[bool]:
    return mapped_column(Boolean, server_default=sql_text("false"), nullable=False)


def money(nullable: bool = False) -> Mapped[Any]:
    return mapped_column(Integer, nullable=nullable)


# --------------------------------------------------------------------------- people

class Staff(Base):
    __tablename__ = "staff"
    __table_args__ = (
        CheckConstraint("role in ('owner','manager','master')", name="role"),
        CheckConstraint("role <> 'master' or master_id is not null", name="master_needs_master_id"),
    )
    id: Mapped[int] = pk()
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    master_id: Mapped[Optional[int]] = fk("masters.id", nullable=True, ondelete="SET NULL")
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = pk()
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    name: Mapped[Optional[str]] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(Text)
    lang: Mapped[Optional[str]] = mapped_column(Text)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


# --------------------------------------------------------------------------- catalog

class Master(Base):
    __tablename__ = "masters"
    __table_args__ = (
        CheckConstraint("rating is null or (rating >= 0 and rating <= 5)", name="rating"),
        CheckConstraint("experience_years is null or experience_years >= 0", name="experience_years"),
        CheckConstraint("starting_price is null or starting_price >= 0", name="starting_price"),
    )
    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    sample: Mapped[bool] = sample_col()
    badge_type: Mapped[Optional[str]] = mapped_column(Text)
    experience_years: Mapped[Optional[int]] = mapped_column(Integer)
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(2, 1))
    avatar: Mapped[Optional[str]] = mapped_column(Text)
    monogram: Mapped[Optional[str]] = mapped_column(Text)
    tint: Mapped[Optional[str]] = mapped_column(Text)
    schedule: Mapped[Optional[str]] = mapped_column(Text)
    role: Mapped[Optional[T]] = mapped_column(JSONB)
    bio: Mapped[Optional[T]] = mapped_column(JSONB)
    specialties: Mapped[Optional[T]] = mapped_column(JSONB)
    bot_slug: Mapped[Optional[str]] = mapped_column(Text)
    starting_price: Mapped[Optional[int]] = money(nullable=True)
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class MasterService(Base):
    __tablename__ = "master_services"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price"),
        CheckConstraint("minutes > 0", name="minutes"),
    )
    id: Mapped[int] = pk()
    master_id: Mapped[int] = fk("masters.id", ondelete="CASCADE")
    name: Mapped[T] = mapped_column(JSONB, nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[int] = money()
    bot_service_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Category(Base):
    """Shop and portfolio filter chips. The 'all' chip is a row too, so the site's order and tints come from here."""
    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("kind in ('product','work')", name="kind"),
        UniqueConstraint("kind", "slug"),
    )
    id: Mapped[int] = pk()
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[Optional[T]] = mapped_column(JSONB)  # null = the site's i18n.js label
    tint: Mapped[Optional[str]] = mapped_column(Text)
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price"),
        CheckConstraint("old_price is null or old_price >= 0", name="old_price"),
        CheckConstraint("stock_count >= 0", name="stock_count"),
        CheckConstraint("mxik_code is null or mxik_code ~ '^[0-9]{17}$'", name="mxik_code"),
        CheckConstraint("vat_percent is null or (vat_percent >= 0 and vat_percent <= 100)", name="vat_percent"),
    )
    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    category_id: Mapped[int] = fk("categories.id")
    collections: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=sql_text("'{}'"), nullable=False)
    hair_types: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=sql_text("'{}'"), nullable=False)
    sample: Mapped[bool] = sample_col()
    price: Mapped[int] = money()
    old_price: Mapped[Optional[int]] = money(nullable=True)
    stock_count: Mapped[int] = mapped_column(Integer, server_default=sql_text("0"), nullable=False)
    volume: Mapped[Optional[str]] = mapped_column(Text)
    tint: Mapped[Optional[str]] = mapped_column(Text)
    image: Mapped[Optional[str]] = mapped_column(Text)
    name: Mapped[T] = mapped_column(JSONB, nullable=False)
    description: Mapped[Optional[T]] = mapped_column(JSONB)
    notes: Mapped[Optional[T]] = mapped_column(JSONB)
    mxik_code: Mapped[Optional[str]] = mapped_column(Text)  # 17-digit tax catalog code (Click/Payme receipts)
    package_code: Mapped[Optional[str]] = mapped_column(Text)
    vat_percent: Mapped[Optional[int]] = mapped_column(SmallInteger)
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class ProductMedia(Base):
    __tablename__ = "product_media"
    __table_args__ = (CheckConstraint("kind in ('front','back','gallery','spin')", name="kind"),)
    id: Mapped[int] = pk()
    product_id: Mapped[int] = fk("products.id", ondelete="CASCADE")
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    path: Mapped[str] = mapped_column(Text, nullable=False)
    sort: Mapped[int] = sort_col()
    created_at: Mapped[datetime] = created()


class MasterWork(Base):
    __tablename__ = "master_works"
    __table_args__ = (CheckConstraint("duration_min is null or duration_min > 0", name="duration_min"),)
    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    master_id: Mapped[Optional[int]] = fk("masters.id", nullable=True, ondelete="SET NULL")
    category_id: Mapped[int] = fk("categories.id")
    product_id: Mapped[Optional[int]] = fk("products.id", nullable=True, ondelete="SET NULL")  # shoppable tag
    title: Mapped[T] = mapped_column(JSONB, nullable=False)
    description: Mapped[Optional[T]] = mapped_column(JSONB)
    image: Mapped[Optional[str]] = mapped_column(Text)
    duration_min: Mapped[Optional[int]] = mapped_column(Integer)
    sample: Mapped[bool] = sample_col()
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class MasterPortfolio(Base):
    """Works shown on a master's card (the site's workIds). Not always the work's author: the site shows a
    salon work on several cards."""
    __tablename__ = "master_portfolio"
    master_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("masters.id", ondelete="CASCADE"), primary_key=True)
    work_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("master_works.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    sort: Mapped[int] = sort_col()


class Bundle(Base):
    """Price is never stored: computed from items (serializers.bundle_prices)."""
    __tablename__ = "bundles"
    __table_args__ = (CheckConstraint("discount_pct >= 0 and discount_pct <= 90", name="discount_pct"),)
    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    sample: Mapped[bool] = sample_col()
    discount_pct: Mapped[int] = mapped_column(SmallInteger, server_default=sql_text("0"), nullable=False)
    tint: Mapped[Optional[str]] = mapped_column(Text)
    title: Mapped[T] = mapped_column(JSONB, nullable=False)
    subtitle: Mapped[Optional[T]] = mapped_column(JSONB)
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class BundleItem(Base):
    __tablename__ = "bundle_items"
    __table_args__ = (CheckConstraint("qty > 0", name="qty"),)
    bundle_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bundles.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("products.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    qty: Mapped[int] = mapped_column(Integer, server_default=sql_text("1"), nullable=False)
    sort: Mapped[int] = sort_col()


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price"),
        CheckConstraint("old_price is null or old_price >= 0", name="old_price"),
        CheckConstraint("lessons_count is null or lessons_count > 0", name="lessons_count"),
    )
    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    sample: Mapped[bool] = sample_col()
    mentor_master_id: Mapped[Optional[int]] = fk("masters.id", nullable=True, ondelete="SET NULL")
    price: Mapped[int] = money()
    old_price: Mapped[Optional[int]] = money(nullable=True)
    lessons_count: Mapped[Optional[int]] = mapped_column(Integer)
    duration: Mapped[Optional[T]] = mapped_column(JSONB)
    format: Mapped[Optional[T]] = mapped_column(JSONB)
    level: Mapped[Optional[T]] = mapped_column(JSONB)
    certificate: Mapped[bool] = mapped_column(Boolean, server_default=sql_text("false"), nullable=False)
    cover: Mapped[Optional[str]] = mapped_column(Text)
    title: Mapped[T] = mapped_column(JSONB, nullable=False)
    description: Mapped[Optional[T]] = mapped_column(JSONB)
    modules: Mapped[Optional[T]] = mapped_column(JSONB)
    sort: Mapped[int] = sort_col()
    active: Mapped[bool] = active_col()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class CourseApplication(Base):
    __tablename__ = "course_applications"
    __table_args__ = (CheckConstraint("status in ('new','contacted','enrolled','rejected')", name="status"),)
    id: Mapped[int] = pk()
    course_id: Mapped[int] = fk("courses.id")
    customer_id: Mapped[Optional[int]] = fk("customers.id", nullable=True, ondelete="SET NULL")
    name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str] = mapped_column(Text, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    lang: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default=sql_text("'new'"), nullable=False)
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, unique=True)
    request_hash: Mapped[Optional[str]] = mapped_column(Text)  # sha256 of the validated request (idempotency check)
    status_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


# --------------------------------------------------------------------------- orders and payments

class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("status in ('new','preparing','ready','delivered','cancelled')", name="status"),
        CheckConstraint("delivery_method in ('pickup','delivery')", name="delivery_method"),
        CheckConstraint(f"payment_method in {PROVIDERS}", name="payment_method"),
        CheckConstraint("payment_status in ('unpaid','checking','paid','refunded','cancelled')", name="payment_status"),
        CheckConstraint(
            "subtotal >= 0 and discount_total >= 0 and delivery_fee >= 0 and total >= 0", name="money"
        ),
    )
    id: Mapped[int] = pk()
    number: Mapped[str] = mapped_column(
        Text,
        unique=True,
        nullable=False,
        server_default=sql_text("'JB-' || lpad(nextval('order_number_seq')::text, 5, '0')"),
    )
    customer_id: Mapped[Optional[int]] = fk("customers.id", nullable=True, ondelete="SET NULL")
    status: Mapped[str] = mapped_column(Text, server_default=sql_text("'new'"), nullable=False)
    delivery_method: Mapped[str] = mapped_column(Text, nullable=False)
    subtotal: Mapped[int] = money()
    discount_total: Mapped[int] = mapped_column(Integer, server_default=sql_text("0"), nullable=False)
    delivery_fee: Mapped[int] = mapped_column(Integer, server_default=sql_text("0"), nullable=False)
    total: Mapped[int] = money()
    payment_method: Mapped[str] = mapped_column(Text, server_default=sql_text("'cash'"), nullable=False)
    payment_status: Mapped[str] = mapped_column(Text, server_default=sql_text("'unpaid'"), nullable=False)
    lang: Mapped[Optional[str]] = mapped_column(Text)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    view_token_hash: Mapped[Optional[str]] = mapped_column(Text)
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, unique=True)
    request_hash: Mapped[Optional[str]] = mapped_column(Text)  # sha256 of the validated request (idempotency check)
    free_delivery: Mapped[bool] = mapped_column(Boolean, server_default=sql_text("false"), nullable=False)
    status_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class OrderContact(Base):
    """Personal data of an order, kept out of orders (the read-only role cannot see this table)."""
    __tablename__ = "order_contacts"
    order_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str] = mapped_column(Text, nullable=False, index=True)  # free delivery once per phone
    address: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("kind in ('product','bundle')", name="kind"),
        CheckConstraint(
            "(kind = 'product' and product_id is not null and bundle_id is null)"
            " or (kind = 'bundle' and bundle_id is not null and product_id is null)",
            name="target",
        ),
        CheckConstraint("qty > 0 and unit_price >= 0 and line_total >= 0", name="money"),
    )
    id: Mapped[int] = pk()
    order_id: Mapped[int] = fk("orders.id", ondelete="CASCADE")
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    product_id: Mapped[Optional[int]] = fk("products.id", nullable=True, ondelete="SET NULL")
    bundle_id: Mapped[Optional[int]] = fk("bundles.id", nullable=True, ondelete="SET NULL")
    title: Mapped[T] = mapped_column(JSONB, nullable=False)  # snapshot at order time
    unit_price: Mapped[int] = money()
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total: Mapped[int] = money()
    parts: Mapped[Optional[Any]] = mapped_column(JSONB)  # bundle lines: [[product_id, qty per unit], ...] at order time
    created_at: Mapped[datetime] = created()


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint(f"provider in {PROVIDERS}", name="provider"),
        CheckConstraint("status in ('pending','paid','cancelled','refunded')", name="status"),
        CheckConstraint("amount >= 0", name="amount"),
        UniqueConstraint("provider", "provider_txn_id"),
    )
    id: Mapped[int] = pk()
    order_id: Mapped[int] = fk("orders.id")
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[int] = money()  # so'm
    status: Mapped[str] = mapped_column(Text, server_default=sql_text("'pending'"), nullable=False)
    provider_txn_id: Mapped[Optional[str]] = mapped_column(Text)
    provider_state: Mapped[Optional[int]] = mapped_column(Integer)
    payload: Mapped[Optional[T]] = mapped_column(JSONB)
    performed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    cancel_reason: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


# --------------------------------------------------------------------------- customer extras

class Favorite(Base):
    __tablename__ = "favorites"
    customer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("customers.id", ondelete="CASCADE"), primary_key=True
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("products.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = created()


class Address(Base):
    __tablename__ = "addresses"
    id: Mapped[int] = pk()
    customer_id: Mapped[int] = fk("customers.id", ondelete="CASCADE")
    label: Mapped[Optional[str]] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("target_kind in ('master','product')", name="target_kind"),
        CheckConstraint(
            "(target_kind = 'master' and master_id is not null and product_id is null)"
            " or (target_kind = 'product' and product_id is not null and master_id is null)",
            name="target",
        ),
        CheckConstraint("rating between 1 and 5", name="rating"),
        CheckConstraint("char_length(text) <= 1000", name="text_length"),
        Index("uq_reviews_customer_product", "customer_id", "product_id", unique=True,
              postgresql_where=sql_text("target_kind = 'product'")),
        Index("uq_reviews_customer_master", "customer_id", "master_id", unique=True,
              postgresql_where=sql_text("target_kind = 'master'")),
    )
    id: Mapped[int] = pk()
    customer_id: Mapped[int] = fk("customers.id", ondelete="CASCADE")
    target_kind: Mapped[str] = mapped_column(Text, nullable=False)
    master_id: Mapped[Optional[int]] = fk("masters.id", nullable=True, ondelete="CASCADE")
    product_id: Mapped[Optional[int]] = fk("products.id", nullable=True, ondelete="CASCADE")
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    reply: Mapped[Optional[str]] = mapped_column(Text)
    replied_by: Mapped[Optional[int]] = fk("staff.id", nullable=True, ondelete="SET NULL")
    hidden: Mapped[bool] = mapped_column(Boolean, server_default=sql_text("false"), nullable=False)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


# --------------------------------------------------------------------------- site data

class Event(Base):
    """Views and clicks. No ip and no user id (privacy)."""
    __tablename__ = "events"
    id: Mapped[int] = pk()
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    master_id: Mapped[Optional[int]] = fk("masters.id", nullable=True, ondelete="SET NULL")
    product_id: Mapped[Optional[int]] = fk("products.id", nullable=True, ondelete="SET NULL")
    path: Mapped[Optional[str]] = mapped_column(Text)
    lang: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class NotifyOutbox(Base):
    """Telegram notifications waiting to be sent (stage 6). payload: ids and numbers only, never personal data."""
    __tablename__ = "notify_outbox"
    __table_args__ = (
        CheckConstraint("kind in ('order_new','course_application','order_status')", name="kind"),
        CheckConstraint("status in ('pending','sent','failed')", name="status"),
        Index("ix_notify_outbox_status_next_try_at", "status", "next_try_at"),
    )
    id: Mapped[int] = pk()
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[T] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(Text, server_default=sql_text("'pending'"), nullable=False)
    tries: Mapped[int] = mapped_column(Integer, server_default=sql_text("0"), nullable=False)
    next_try_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_error: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = created()
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class TgMessage(Base):
    """Every staff copy of a sales-bot notification, so a status change edits all of them (stage 5)."""
    __tablename__ = "tg_messages"
    __table_args__ = (
        CheckConstraint("kind in ('order','course_application','receipt')", name="kind"),
        UniqueConstraint("kind", "ref_id", "chat_id"),
    )
    id: Mapped[int] = pk()
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    ref_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = created()


class StaffInvite(Base):
    """One-time staff invite link (24 h). Only the sha256 of the token is stored."""
    __tablename__ = "staff_invites"
    __table_args__ = (CheckConstraint("role in ('manager','owner')", name="role"),)
    id: Mapped[int] = pk()
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[int] = mapped_column(BigInteger, nullable=False)  # the inviter's Telegram id
    created_at: Mapped[datetime] = created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class OrderFollow(Base):
    """The "follow in Telegram" token of an order (sha256 only)."""
    __tablename__ = "order_follows"
    id: Mapped[int] = pk()
    order_id: Mapped[int] = fk("orders.id", ondelete="CASCADE")
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    created_at: Mapped[datetime] = created()


class TgUpdate(Base):
    """Telegram update ids already handled (Telegram retries a webhook; one update is handled once)."""
    __tablename__ = "tg_updates"
    update_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    seen_at: Mapped[datetime] = created()


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[Any] = mapped_column(JSONB, nullable=False)
    updated_by: Mapped[Optional[int]] = fk("staff.id", nullable=True, ondelete="SET NULL")
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = pk()
    staff_id: Mapped[Optional[int]] = fk("staff.id", nullable=True, ondelete="SET NULL")
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(Text)
    diff: Mapped[Optional[T]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False,
                                                 index=True)


class RateLimit(Base):
    """One counter per (key, window). key = scope + ':' + a hash of the client IP: never the raw IP (stage 2)."""
    __tablename__ = "rate_limits"
    key: Mapped[str] = mapped_column(Text, primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=sql_text("0"))


READONLY_TABLES = (
    "masters", "master_services", "categories", "master_works", "master_portfolio", "products", "product_media",
    "bundles", "bundle_items", "courses", "orders", "order_items", "payments", "events", "settings", "reviews",
)
PII_TABLES = ("customers", "order_contacts", "addresses", "course_applications", "staff", "audit_log", "favorites",
              "tg_messages", "staff_invites", "order_follows", "tg_updates")


class PaymentReceipt(Base):
    """A card-transfer receipt (stage 5b): JPEG bytes until every staff chat has the photo, then only Telegram's file_id."""
    __tablename__ = "payment_receipts"
    __table_args__ = (
        CheckConstraint("size >= 0", name="size"),
        UniqueConstraint("order_id"),
    )
    id: Mapped[int] = pk()
    order_id: Mapped[int] = fk("orders.id", ondelete="CASCADE", index=False)  # the unique constraint indexes it
    image: Mapped[Optional[bytes]] = mapped_column(LargeBinary)
    mime: Mapped[str] = mapped_column(Text, nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    tg_file_id: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = created()
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


# --------------------------------------------------------------------------- login (stage 6A)

class LoginRequest(Base):
    """A "Telegram arqalı kiriw" link: only the sha256 of its token; bound to the asking browser (browser_hash)."""
    __tablename__ = "login_requests"
    __table_args__ = (CheckConstraint("status in ('pending','confirmed','used','expired')", name="status"),)
    id: Mapped[int] = pk()
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    browser_hash: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    tg_id: Mapped[Optional[int]] = mapped_column(BigInteger, index=True)  # set while the bot waits for the contact
    status: Mapped[str] = mapped_column(Text, server_default=sql_text("'pending'"), nullable=False)
    customer_id: Mapped[Optional[int]] = fk("customers.id", nullable=True, ondelete="CASCADE", index=False)
    created_at: Mapped[datetime] = created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class LoginCode(Base):
    """A 6-digit code from /kod: only HMAC(SESSION_SECRET, code) stored; 5 minutes; single use."""
    __tablename__ = "login_codes"
    id: Mapped[int] = pk()
    customer_id: Mapped[int] = fk("customers.id", ondelete="CASCADE")
    code_hash: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    tries: Mapped[int] = mapped_column(Integer, server_default=sql_text("0"), nullable=False)
    created_at: Mapped[datetime] = created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class Session(Base):
    """A logged-in browser: only the sha256 of the cookie token; 30 days, sliding; logout revokes."""
    __tablename__ = "sessions"
    id: Mapped[int] = pk()
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    customer_id: Mapped[int] = fk("customers.id", ondelete="CASCADE")
    created_at: Mapped[datetime] = created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = created()
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
