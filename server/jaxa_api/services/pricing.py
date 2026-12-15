"""Server-side cart pricing. The only place an order's money is computed; client prices are never read.

    cart = await price_cart(session, [CartItem("product", "carbon-shampoo", 2)], "pickup")

price_items() is the pure core (tests call it directly); price_cart() loads the active rows and calls it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..serializers import bundle_prices

Kind = Literal["product", "bundle"]


@dataclass(frozen=True)
class CartItem:
    kind: Kind
    slug: str
    qty: int


@dataclass(frozen=True)
class ProductRow:
    id: int
    slug: str
    price: int
    title: dict


@dataclass(frozen=True)
class BundleRow:
    id: int
    slug: str
    title: dict
    discount_pct: int
    items: list[tuple[str, int]]  # (product slug, qty in one bundle)


@dataclass(frozen=True)
class PricedLine:
    kind: Kind
    ref_id: int
    slug: str
    title: dict
    unit_price: int
    qty: int
    line_total: int
    products: list[tuple[int, int]]  # (product id, qty per ONE unit of this line): for the stock update


@dataclass(frozen=True)
class PricedCart:
    lines: list[PricedLine]
    subtotal: int
    discount_total: int
    delivery_fee: int
    total: int
    free_delivery: bool = False  # the free-delivery threshold was used (once per customer)


class ItemUnavailable(Exception):
    def __init__(self, slugs: list[str]):
        super().__init__("item_unavailable")
        self.slugs = slugs


class DeliveryDisabled(Exception):
    pass


def free_delivery(subtotal: int, method: str, delivery: dict[str, Any], free_used: bool) -> bool:
    """Free delivery from free_threshold up, once per customer (owner, 2026-12-15): free_used = already had it."""
    threshold: Optional[int] = delivery.get("free_threshold")
    return method == "delivery" and not free_used and threshold is not None and subtotal >= threshold


def delivery_fee(subtotal: int, method: str, delivery: dict[str, Any], free_used: bool = False) -> int:
    """settings.delivery.fee when delivering and not free; null fee = 0 (the owner has not set it yet: the site
    says "to be agreed")."""
    if method != "delivery" or free_delivery(subtotal, method, delivery, free_used):
        return 0
    fee: Optional[int] = delivery.get("fee")
    return int(fee) if fee else 0


def price_items(items: list[CartItem], products: dict[str, ProductRow], bundles: dict[str, BundleRow],
                delivery: dict[str, Any], method: str, free_used: bool = False) -> PricedCart:
    """products/bundles: ACTIVE rows only, by slug. Raises ItemUnavailable (all bad slugs, in cart order)."""
    if method == "delivery" and delivery.get("enabled") is False:
        raise DeliveryDisabled()
    lines: list[PricedLine] = []
    missing: list[str] = []
    discount_total = 0
    for item in items:
        if item.kind == "product":
            p = products.get(item.slug)
            if p is None:
                missing.append(item.slug)
                continue
            lines.append(PricedLine("product", p.id, p.slug, p.title, p.price, item.qty, p.price * item.qty,
                                    [(p.id, 1)]))
            continue
        b = bundles.get(item.slug)
        members = [(products.get(slug), qty) for slug, qty in b.items] if b else []
        if b is None or not members or any(p is None for p, _ in members):
            missing.append(item.slug)
            continue
        original, unit = bundle_prices([(p.price, qty) for p, qty in members], b.discount_pct)  # type: ignore[union-attr]
        discount_total += (original - unit) * item.qty
        lines.append(PricedLine("bundle", b.id, b.slug, b.title, unit, item.qty, unit * item.qty,
                                [(p.id, qty) for p, qty in members]))  # type: ignore[union-attr]
    if missing:
        raise ItemUnavailable(missing)
    subtotal = sum(line.line_total for line in lines)
    fee = delivery_fee(subtotal, method, delivery, free_used)
    free = free_delivery(subtotal, method, delivery, free_used)
    return PricedCart(lines, subtotal, discount_total, fee, subtotal + fee, free)


async def price_cart(session: AsyncSession, items: list[CartItem], method: str, free_used: bool = False) -> PricedCart:
    bundle_slugs = {i.slug for i in items if i.kind == "bundle"}
    bundles: dict[str, BundleRow] = {}
    member_slugs: set[str] = set()
    if bundle_slugs:
        rows = (await session.execute(
            select(m.Bundle).where(m.Bundle.slug.in_(bundle_slugs), m.Bundle.active.is_(True)))).scalars().all()
        members = (await session.execute(
            select(m.BundleItem.bundle_id, m.Product.slug, m.BundleItem.qty)
            .join(m.Product, m.Product.id == m.BundleItem.product_id)
            .where(m.BundleItem.bundle_id.in_([b.id for b in rows]))
            .order_by(m.BundleItem.bundle_id, m.BundleItem.sort, m.BundleItem.product_id))).all()
        for b in rows:
            parts = [(slug, qty) for bid, slug, qty in members if bid == b.id]
            member_slugs.update(slug for slug, _ in parts)
            bundles[b.slug] = BundleRow(b.id, b.slug, b.title, b.discount_pct, parts)
    product_slugs = {i.slug for i in items if i.kind == "product"} | member_slugs
    products: dict[str, ProductRow] = {}
    if product_slugs:
        rows_p = (await session.execute(
            select(m.Product).where(m.Product.slug.in_(product_slugs), m.Product.active.is_(True)))).scalars().all()
        products = {p.slug: ProductRow(p.id, p.slug, p.price, p.name) for p in rows_p}
    setting = await session.get(m.Setting, "delivery")
    return price_items(items, products, bundles, (setting.value if setting else None) or {}, method, free_used)
