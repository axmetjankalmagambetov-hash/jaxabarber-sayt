"""Status changes from the bot buttons (DB tests: GitHub Actions)."""
import pytest
from sqlalchemy import select

from jaxa_api import models as m
from jaxa_api.services.order_status import change_lead_status, change_order_status
from test_course_applications import app_body
from test_orders import HEADERS, order_body, stock
from test_sales_notify import add_staff, order_id_of

pytestmark = pytest.mark.db


async def new_order(client, session, **changes) -> int:
    r = await client.post("/api/orders", json=order_body(**changes), headers=HEADERS)
    assert r.status_code == 201, r.text
    return await order_id_of(session, r.json()["number"])


async def reload(session, model, pk):
    return await session.get(model, pk, populate_existing=True)


async def test_staff_moves_new_to_preparing(client, session):
    staff = await add_staff(session, 8001)
    oid = await new_order(client, session)
    res = await change_order_status(session, oid, "preparing", staff)
    assert (res.changed, res.old, res.new) == (True, "new", "preparing")
    order = await reload(session, m.Order, oid)
    assert order.status == "preparing" and order.status_changed_at is not None


async def test_double_press_one_wins(client, session):
    staff = await add_staff(session, 8002)
    oid = await new_order(client, session)
    first = await change_order_status(session, oid, "preparing", staff)
    second = await change_order_status(session, oid, "preparing", staff)
    assert first.changed and not second.changed and second.old == "preparing"
    audits = (await session.execute(select(m.AuditLog).where(m.AuditLog.entity == "order",
                                                             m.AuditLog.entity_id == str(oid)))).scalars().all()
    assert len(audits) == 1


async def test_skipping_a_step_refused(client, session):
    staff = await add_staff(session, 8003)
    oid = await new_order(client, session)
    res = await change_order_status(session, oid, "delivered", staff)
    assert not res.changed and (await reload(session, m.Order, oid)).status == "new"


async def test_cancel_returns_stock_and_cancels_payment(client, session):
    staff = await add_staff(session, 8004)
    before = await stock(session, "carbon-shampoo")
    oid = await new_order(client, session)  # 2 x carbon-shampoo
    assert await stock(session, "carbon-shampoo") == before - 2
    await change_order_status(session, oid, "preparing", staff)
    res = await change_order_status(session, oid, "cancelled", staff)
    assert res.changed and await stock(session, "carbon-shampoo") == before
    order = await reload(session, m.Order, oid)
    assert (order.status, order.payment_status) == ("cancelled", "cancelled")
    payment = (await session.execute(select(m.Payment).where(m.Payment.order_id == oid)
                                     .execution_options(populate_existing=True))).scalar_one()
    assert payment.status == "cancelled" and payment.cancelled_at is not None


async def test_cancel_twice_returns_stock_once(client, session):
    staff = await add_staff(session, 8005)
    before = await stock(session, "carbon-shampoo")
    oid = await new_order(client, session)
    await change_order_status(session, oid, "cancelled", staff)
    again = await change_order_status(session, oid, "cancelled", staff)
    assert not again.changed and await stock(session, "carbon-shampoo") == before


async def test_cancel_bundle_returns_component_stock(client, session):
    staff = await add_staff(session, 8006)
    before = await stock(session, "carbon-shampoo")
    oid = await new_order(client, session, items=[{"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}])
    assert await stock(session, "carbon-shampoo") == before - 1
    await change_order_status(session, oid, "cancelled", staff)
    assert await stock(session, "carbon-shampoo") == before


async def test_delivered_marks_payment_paid(client, session):
    staff = await add_staff(session, 8007)
    oid = await new_order(client, session)
    for target in ("preparing", "ready", "delivered"):
        assert (await change_order_status(session, oid, target, staff)).changed
    order = await reload(session, m.Order, oid)
    assert (order.status, order.payment_status) == ("delivered", "paid")
    payment = (await session.execute(select(m.Payment).where(m.Payment.order_id == oid)
                                     .execution_options(populate_existing=True))).scalar_one()
    assert payment.status == "paid" and payment.performed_at is not None


async def test_cannot_cancel_delivered(client, session):
    staff = await add_staff(session, 8008)
    oid = await new_order(client, session)
    for target in ("preparing", "ready", "delivered"):
        await change_order_status(session, oid, target, staff)
    before = await stock(session, "carbon-shampoo")
    res = await change_order_status(session, oid, "cancelled", staff)
    assert not res.changed and (await reload(session, m.Order, oid)).status == "delivered"
    assert await stock(session, "carbon-shampoo") == before


async def test_audit_log_written(client, session):
    staff = await add_staff(session, 8009)
    oid = await new_order(client, session)
    await change_order_status(session, oid, "preparing", staff)
    audit = (await session.execute(select(m.AuditLog).where(m.AuditLog.entity == "order",
                                                            m.AuditLog.entity_id == str(oid)))).scalar_one()
    assert (audit.staff_id, audit.action, audit.diff) == (staff, "status", {"from": "new", "to": "preparing"})


async def test_customer_status_message_only_when_linked(client, session):
    staff = await add_staff(session, 8010)

    async def status_rows(oid):
        rows = (await session.execute(select(m.NotifyOutbox).where(m.NotifyOutbox.kind == "order_status"))
                ).scalars().all()
        return [r for r in rows if r.payload.get("orderId") == oid]

    unlinked = await new_order(client, session)
    await change_order_status(session, unlinked, "preparing", staff)
    assert await status_rows(unlinked) == []

    linked = await new_order(client, session)
    customer = (await session.execute(m.Customer.__table__.insert().values(tg_id=8999)
                                      .returning(m.Customer.__table__.c.id))).scalar_one()
    (await reload(session, m.Order, linked)).customer_id = customer
    await session.flush()
    await change_order_status(session, linked, "preparing", staff)
    rows = await status_rows(linked)
    assert len(rows) == 1 and rows[0].payload == {"orderId": linked, "status": "preparing"}


async def test_lead_flow(client, session):
    staff = await add_staff(session, 8011)
    r = await client.post("/api/course-applications", json=app_body(), headers=HEADERS)
    assert r.status_code == 201
    app_id = (await session.execute(select(m.CourseApplication.id).order_by(m.CourseApplication.id.desc()).limit(1))
              ).scalar_one()
    assert (await change_lead_status(session, app_id, "contacted", staff)).changed
    assert not (await change_lead_status(session, app_id, "contacted", staff)).changed
    assert (await change_lead_status(session, app_id, "enrolled", staff)).changed
    assert not (await change_lead_status(session, app_id, "rejected", staff)).changed
