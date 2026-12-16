"""Creating and showing orders. One transaction per order: idempotency lock, server pricing, stock reservation,
order + contacts + items + cash payment + outbox row. Nothing personal is logged or put into the outbox."""
from __future__ import annotations

import base64
import hashlib
import hmac
from collections import defaultdict
from typing import Any, Optional

from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import get_settings
from .payment_card import payment_card
from .pricing import PricedCart, price_cart
from .requests import OrderRequest

_LOCK = text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))")
_RESERVE = text(
    "UPDATE products SET stock_count = stock_count - :q, updated_at = now() "
    "WHERE id = :id AND stock_count >= :q AND active RETURNING id"
)


class OutOfStock(Exception):
    def __init__(self, slugs: list[str]):
        super().__init__("out_of_stock")
        self.slugs = slugs


class PaymentUnavailable(Exception):
    """Card transfer was chosen but PAY_CARD_NUMBER is empty (the owner turned the card off)."""


class IdempotencyConflict(Exception):
    pass


def view_token(idempotency_key: str) -> str:
    """HMAC(SESSION_SECRET, key): 32 pseudo-random bytes, urlsafe. Derived (not stored) so an idempotent replay can
    hand the same token back; only its sha256 is stored. The key itself is known only to the buyer's browser."""
    settings = get_settings()
    secret = settings.session_secret
    if not secret:
        if settings.app_env == "production":
            raise RuntimeError("SESSION_SECRET is required in production")
        secret = "dev-only-secret"
    digest = hmac.new(secret.encode("utf-8"), f"order-view:{idempotency_key}".encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def follow_token(idempotency_key: str) -> str:
    """The "follow in Telegram" token: derived like the view token (a replay gets the same one), 32 url-safe chars.
    Only its sha256 is stored (order_follows)."""
    settings = get_settings()
    secret = settings.session_secret
    if not secret:
        if settings.app_env == "production":
            raise RuntimeError("SESSION_SECRET is required in production")
        secret = "dev-only-secret"
    digest = hmac.new(secret.encode("utf-8"), f"order-follow:{idempotency_key}".encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii")[:32]


def follow_extra(idempotency_key: str) -> dict[str, str]:
    """{"followUrl": t.me link} when the sales bot is on, else {}."""
    settings = get_settings()
    username = settings.sales_bot_username.strip().lstrip("@")
    if not settings.sales_bot_on or not username:
        return {}
    return {"followUrl": f"https://t.me/{username}?start=o_{follow_token(idempotency_key)}"}


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def lock_key(session: AsyncSession, scope: str, key: str) -> None:
    """Serialises requests with the same idempotency key until this transaction ends."""
    await session.execute(_LOCK, {"key": f"{scope}:{key}"})


async def order_view(session: AsyncSession, order: m.Order) -> dict[str, Any]:
    """The public view of an order: numbers and items, never contact data."""
    rows = (await session.execute(
        select(m.OrderItem, m.Product.slug, m.Bundle.slug)
        .outerjoin(m.Product, m.Product.id == m.OrderItem.product_id)
        .outerjoin(m.Bundle, m.Bundle.id == m.OrderItem.bundle_id)
        .where(m.OrderItem.order_id == order.id)
        .order_by(m.OrderItem.id))).all()
    return {
        "number": order.number, "status": order.status, "deliveryMethod": order.delivery_method,
        "subtotal": order.subtotal, "discountTotal": order.discount_total, "deliveryFee": order.delivery_fee,
        "total": order.total, "freeDelivery": order.free_delivery, "paymentMethod": order.payment_method, "paymentStatus": order.payment_status,
        "createdAt": order.created_at.isoformat().replace("+00:00", "Z"),
        "items": [
            {"kind": item.kind, "id": p_slug or b_slug, "title": item.title, "unitPrice": item.unit_price,
             "qty": item.qty, "lineTotal": item.line_total}
            for item, p_slug, b_slug in rows
        ],
    }


async def find_replay(session: AsyncSession, req: OrderRequest, req_hash: str) -> Optional[dict[str, Any]]:
    """The first answer for this idempotency key, or None. Raises IdempotencyConflict for another body."""
    order = (await session.execute(
        select(m.Order).where(m.Order.idempotency_key == req.idempotency_key))).scalar_one_or_none()
    if order is None:
        return None
    if order.request_hash != req_hash:
        raise IdempotencyConflict()
    return {**await order_view(session, order), "viewToken": view_token(req.idempotency_key),
            **follow_extra(req.idempotency_key)}


async def free_delivery_used(session: AsyncSession, phone: str) -> bool:
    """True when this phone already got a free delivery (cancelled orders do not count)."""
    row = (await session.execute(
        select(m.Order.id).join(m.OrderContact, m.OrderContact.order_id == m.Order.id)
        .where(m.OrderContact.phone == phone, m.Order.free_delivery.is_(True), m.Order.status != "cancelled")
        .limit(1))).first()
    return row is not None


async def _reserve_stock(session: AsyncSession, cart: PricedCart) -> None:
    need: dict[int, int] = defaultdict(int)
    owners: dict[int, list[str]] = defaultdict(list)
    for line in cart.lines:
        for product_id, per_unit in line.products:
            need[product_id] += per_unit * line.qty
            owners[product_id].append(line.slug)
    failed: list[str] = []
    for product_id in sorted(need):  # fixed order: two orders never wait on each other in a cycle
        if (await session.execute(_RESERVE, {"id": product_id, "q": need[product_id]})).first() is None:
            failed += [slug for slug in owners[product_id] if slug not in failed]
    if failed:
        raise OutOfStock(failed)


async def create_order(session: AsyncSession, req: OrderRequest, req_hash: str,
                       customer_id: Optional[int] = None) -> tuple[int, dict[str, Any]]:
    """(201, body) for a new order, (200, body) for a replay. Raises ItemUnavailable, DeliveryDisabled, OutOfStock,
    IdempotencyConflict; on any raise the transaction is rolled back (stock untouched)."""
    try:
        await lock_key(session, "order", req.idempotency_key)
        replay = await find_replay(session, req, req_hash)
        if replay is not None:
            await session.rollback()
            return 200, replay
        card = req.payment == "card_transfer"
        if card and await payment_card(session) is None:
            raise PaymentUnavailable()
        free_used = False
        if req.method == "delivery":
            await lock_key(session, "phone", req.phone)  # two parallel orders of one customer: one free delivery
            free_used = await free_delivery_used(session, req.phone)
        cart = await price_cart(session, req.items, req.method, free_used)
        await _reserve_stock(session, cart)
        token = view_token(req.idempotency_key)
        order_id, number = (await session.execute(
            insert(m.Order).values(
                customer_id=customer_id, delivery_method=req.method, subtotal=cart.subtotal, discount_total=cart.discount_total,
                delivery_fee=cart.delivery_fee, total=cart.total, free_delivery=cart.free_delivery,
                payment_method=req.payment, payment_status="checking" if card else "unpaid",
                lang=req.lang, comment=req.comment, view_token_hash=token_hash(token),
                idempotency_key=req.idempotency_key, request_hash=req_hash,
            ).returning(m.Order.id, m.Order.number))).one()
        await session.execute(insert(m.OrderContact).values(
            order_id=order_id, name=req.name, phone=req.phone, address=req.address))
        await session.execute(insert(m.OrderItem), [
            {"order_id": order_id, "kind": line.kind,
             "product_id": line.ref_id if line.kind == "product" else None,
             "bundle_id": line.ref_id if line.kind == "bundle" else None,
             "title": line.title, "unit_price": line.unit_price, "qty": line.qty, "line_total": line.line_total,
             "parts": [list(p) for p in sorted(line.products)] if line.kind == "bundle" else None}
            for line in cart.lines
        ])
        await session.execute(insert(m.OrderFollow).values(
            order_id=order_id, token_hash=token_hash(follow_token(req.idempotency_key))))
        await session.execute(insert(m.Payment).values(
            order_id=order_id, provider=req.payment, amount=cart.total, status="pending"))
        if card and req.receipt is not None:
            await session.execute(insert(m.PaymentReceipt).values(
                order_id=order_id, image=req.receipt, mime="image/jpeg", size=len(req.receipt)))
        await session.execute(insert(m.NotifyOutbox).values(kind="order_new", payload={
            "orderId": order_id, "number": number, "total": cart.total,
            "itemCount": sum(line.qty for line in cart.lines)}))
        order = (await session.execute(select(m.Order).where(m.Order.id == order_id))).scalar_one()
        body = {**await order_view(session, order), "viewToken": token, **follow_extra(req.idempotency_key)}
        await session.commit()
        return 201, body
    except Exception:
        await session.rollback()
        raise


async def view_order(session: AsyncSession, number: str, token: str) -> Optional[dict[str, Any]]:
    """The order for a correct view token, else None (missing order and wrong token look the same)."""
    order = (await session.execute(select(m.Order).where(m.Order.number == number))).scalar_one_or_none()
    stored = order.view_token_hash if order is not None and order.view_token_hash else "0" * 64
    ok = hmac.compare_digest(stored, token_hash(token or ""))
    if order is None or not ok:
        return None
    return await order_view(session, order)
