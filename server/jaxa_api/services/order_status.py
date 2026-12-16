"""Status changes from the sales-bot buttons. One transaction each: row lock, allowed-from check (two staff pressing at
once: one wins, the other gets changed=False and the fresh state), side effects, audit_log, customer notification.

Cancel returns the reserved stock the same way stage 3 took it (order_items: a product line = its qty, a bundle line =
the composition snapshot `order_items.parts` x qty; old rows without it: the bundle's current composition) and cancels the pending payment.
Delivered marks the cash payment paid."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m

ORDER_FLOW: dict[str, frozenset[str]] = {
    "preparing": frozenset({"new"}),
    "ready": frozenset({"preparing"}),
    "delivered": frozenset({"ready"}),
    "cancelled": frozenset({"new", "preparing", "ready"}),
}
COURSE_FLOW: dict[str, frozenset[str]] = {
    "contacted": frozenset({"new"}),
    "enrolled": frozenset({"new", "contacted"}),
    "rejected": frozenset({"new", "contacted"}),
}
_RETURN = text("UPDATE products SET stock_count = stock_count + :q, updated_at = now() WHERE id = :id")


@dataclass
class ChangeResult:
    changed: bool
    old: Optional[str]  # None = no such row
    new: Optional[str]


async def _return_stock(session: AsyncSession, order_id: int) -> None:
    need: dict[int, int] = defaultdict(int)
    lines = (await session.execute(select(m.OrderItem.kind, m.OrderItem.product_id, m.OrderItem.bundle_id,
                                          m.OrderItem.qty, m.OrderItem.parts)
                                   .where(m.OrderItem.order_id == order_id))).all()
    for kind, product_id, bundle_id, qty, parts in lines:
        if kind == "product" and product_id is not None:
            need[product_id] += qty
        elif kind == "bundle" and parts:  # the composition reserved at order time (stage 7: bundles are editable)
            for product_id_, per_unit in parts:
                need[int(product_id_)] += int(per_unit) * qty
        elif kind == "bundle" and bundle_id is not None:
            parts = await session.execute(select(m.BundleItem.product_id, m.BundleItem.qty)
                                          .where(m.BundleItem.bundle_id == bundle_id))
            for product_id_, per_unit in parts:
                need[product_id_] += per_unit * qty
    for product_id in sorted(need):  # same order as the reservation: no deadlocks
        await session.execute(_RETURN, {"id": product_id, "q": need[product_id]})


async def _audit(session: AsyncSession, staff_id: int, entity: str, entity_id: int, old: str, new: str) -> None:
    await session.execute(insert(m.AuditLog).values(staff_id=staff_id, action="status", entity=entity,
                                                    entity_id=str(entity_id), diff={"from": old, "to": new}))


async def change_order_status(session: AsyncSession, order_id: int, target: str, staff_id: int) -> ChangeResult:
    if target not in ORDER_FLOW:
        raise ValueError("unknown status")
    try:
        order = (await session.execute(select(m.Order).where(m.Order.id == order_id).with_for_update()
                                       .execution_options(populate_existing=True))).scalar_one_or_none()
        if order is None:
            await session.rollback()
            return ChangeResult(False, None, None)
        old = order.status
        if old not in ORDER_FLOW[target]:
            await session.rollback()
            return ChangeResult(False, old, old)
        values: dict[str, object] = {"status": target, "status_changed_at": func.now()}
        if target == "cancelled":
            await _return_stock(session, order_id)
            await session.execute(update(m.Payment).where(m.Payment.order_id == order_id,
                                                          m.Payment.status == "pending")
                                  .values(status="cancelled", cancelled_at=func.now()))
            values["payment_status"] = "cancelled"
        elif target == "delivered":
            await session.execute(update(m.Payment).where(m.Payment.order_id == order_id, m.Payment.provider == "cash",
                                                          m.Payment.status == "pending")
                                  .values(status="paid", performed_at=func.now()))
            values["payment_status"] = "paid"
        await session.execute(update(m.Order).where(m.Order.id == order_id).values(**values))
        await _audit(session, staff_id, "order", order_id, old, target)
        if order.customer_id is not None:
            await session.execute(insert(m.NotifyOutbox).values(
                kind="order_status", payload={"orderId": order_id, "status": target}))
        await session.commit()
        return ChangeResult(True, old, target)
    except Exception:
        await session.rollback()
        raise


async def change_lead_status(session: AsyncSession, app_id: int, target: str, staff_id: int) -> ChangeResult:
    if target not in COURSE_FLOW:
        raise ValueError("unknown status")
    try:
        app = (await session.execute(select(m.CourseApplication).where(m.CourseApplication.id == app_id)
                                     .with_for_update().execution_options(populate_existing=True))
               ).scalar_one_or_none()
        if app is None:
            await session.rollback()
            return ChangeResult(False, None, None)
        old = app.status
        if old not in COURSE_FLOW[target]:
            await session.rollback()
            return ChangeResult(False, old, old)
        await session.execute(update(m.CourseApplication).where(m.CourseApplication.id == app_id)
                              .values(status=target, status_changed_at=func.now()))
        await _audit(session, staff_id, "course_application", app_id, old, target)
        await session.commit()
        return ChangeResult(True, old, target)
    except Exception:
        await session.rollback()
        raise


async def confirm_payment(session: AsyncSession, order_id: int, ok: bool, staff_id: int) -> ChangeResult:
    """Card transfer (stage 5b): 'Pul keldi' -> payment paid; 'Pul kelmadi' -> the order is cancelled (stock back,
    payment cancelled). Only while payment_status = 'checking'; a second press sees the fresh state."""
    try:
        order = (await session.execute(select(m.Order).where(m.Order.id == order_id).with_for_update()
                                       .execution_options(populate_existing=True))).scalar_one_or_none()
        if order is None:
            await session.rollback()
            return ChangeResult(False, None, None)
        old = order.payment_status
        if old != "checking" or order.status not in ORDER_FLOW["cancelled"]:
            await session.rollback()
            return ChangeResult(False, old, old)
        if ok:
            await session.execute(update(m.Payment).where(m.Payment.order_id == order_id,
                                                          m.Payment.status == "pending")
                                  .values(status="paid", performed_at=func.now()))
            await session.execute(update(m.Order).where(m.Order.id == order_id).values(payment_status="paid"))
            new, event = "paid", "payment_ok"
        else:
            await _return_stock(session, order_id)
            await session.execute(update(m.Payment).where(m.Payment.order_id == order_id,
                                                          m.Payment.status == "pending")
                                  .values(status="cancelled", cancelled_at=func.now()))
            await session.execute(update(m.Order).where(m.Order.id == order_id).values(
                status="cancelled", payment_status="cancelled", status_changed_at=func.now()))
            new, event = "cancelled", "payment_rejected"
        await _audit(session, staff_id, "order", order_id, old, new)
        if order.customer_id is not None:
            await session.execute(insert(m.NotifyOutbox).values(
                kind="order_status", payload={"orderId": order_id, "status": event}))
        await session.commit()
        return ChangeResult(True, old, new)
    except Exception:
        await session.rollback()
        raise
