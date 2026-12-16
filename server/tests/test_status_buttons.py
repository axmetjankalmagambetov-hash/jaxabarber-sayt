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


# --------------------------------------------------------------------------- through the webhook

async def test_non_staff_press_rejected(monkeypatch, client, session):
    from test_telegram_webhook import URL, bot_settings, hdr, make_client, press
    from tests_helpers import FakeTelegram

    await add_staff(session, 8101, active=False)  # a removed manager counts as nobody
    oid = await new_order(client, session)
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        for i, tg_id in enumerate((8100, 8101)):
            r = await c.post(URL, json=press(970000 + i, tg_id, f"o:{oid}:preparing"), headers=hdr())
            assert r.status_code == 200
    assert (await reload(session, m.Order, oid)).status == "new"
    assert tg.edited == [] and tg.sent == []  # no order data shown to them
    assert [text for _, text in tg.answered] == ["⛔ Ruxsat yöq", "⛔ Ruxsat yöq"]


async def test_press_edits_every_staff_copy(monkeypatch, client, session):
    from test_telegram_webhook import URL, bot_settings, hdr, make_client, press
    from tests_helpers import FakeTelegram

    await add_staff(session, 8201, "owner", name="Ega")
    await add_staff(session, 8202, name="Jasur")
    oid = await new_order(client, session)
    for chat, mid in ((8201, 11), (8202, 22)):
        await session.execute(m.TgMessage.__table__.insert().values(kind="order", ref_id=oid, chat_id=chat,
                                                                    message_id=mid))
    await session.flush()
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await c.post(URL, json=press(971000, 8202, f"o:{oid}:preparing", message_id=22), headers=hdr())
        await c.post(URL, json=press(971001, 8201, f"o:{oid}:preparing", message_id=11), headers=hdr())
    first = [(chat, mid) for chat, mid, _, _ in tg.edited[:2]]
    assert sorted(first) == [(8201, 11), (8202, 22)]
    assert "Jasur" in tg.edited[0][2]
    assert [text for _, text in tg.answered] == ["✅ Holat özgardi", "⚠️ Bu allaqaçon özgargan"]


async def test_cancel_asks_first(monkeypatch, client, session):
    from test_telegram_webhook import URL, bot_settings, hdr, make_client, press
    from tests_helpers import FakeTelegram

    await add_staff(session, 8301, "owner")
    oid = await new_order(client, session)
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await c.post(URL, json=press(972000, 8301, f"o:{oid}:cancel"), headers=hdr())
    assert (await reload(session, m.Order, oid)).status == "new"
    keyboard = tg.edited[-1][3]
    assert [b["callback_data"] for row in keyboard for b in row] == [f"o:{oid}:cancelled", f"o:{oid}:back"]


# --------------------------------------------------------------------------- stage 5b: payment buttons

async def card_order_id(client, session, monkeypatch) -> int:
    from test_orders import card_on, receipt
    card_on(monkeypatch)
    return await new_order(client, session, payment="card_transfer", receipt=receipt())


async def test_paid_sets_payment_and_shows_status_buttons(client, session, monkeypatch):
    from jaxa_api.services.order_status import confirm_payment
    staff = await add_staff(session, 8401)
    oid = await card_order_id(client, session, monkeypatch)
    res = await confirm_payment(session, oid, True, staff)
    assert res.changed and (res.old, res.new) == ("checking", "paid")
    order = await reload(session, m.Order, oid)
    assert (order.status, order.payment_status) == ("new", "paid")
    payment = (await session.execute(select(m.Payment).where(m.Payment.order_id == oid))).scalar_one()
    assert payment.status == "paid" and payment.performed_at is not None


async def test_nopay_cancels_returns_stock(client, session, monkeypatch):
    from jaxa_api.services.order_status import confirm_payment
    staff = await add_staff(session, 8402)
    before = await stock(session, "carbon-shampoo")
    oid = await card_order_id(client, session, monkeypatch)
    res = await confirm_payment(session, oid, False, staff)
    assert res.changed and await stock(session, "carbon-shampoo") == before
    order = await reload(session, m.Order, oid)
    assert (order.status, order.payment_status) == ("cancelled", "cancelled")
    audits = (await session.execute(select(m.AuditLog.diff).where(m.AuditLog.entity == "order",
                                                                  m.AuditLog.entity_id == str(oid)))).scalars().all()
    assert {"from": "checking", "to": "cancelled"} in audits


async def test_paid_after_reject_no_change(client, session, monkeypatch):
    from jaxa_api.services.order_status import confirm_payment
    staff = await add_staff(session, 8403)
    oid = await card_order_id(client, session, monkeypatch)
    await confirm_payment(session, oid, False, staff)
    late = await confirm_payment(session, oid, True, staff)
    assert not late.changed and (await reload(session, m.Order, oid)).payment_status == "cancelled"


async def test_cash_order_has_no_payment_step(client, session):
    from jaxa_api.services.order_status import confirm_payment
    staff = await add_staff(session, 8404)
    oid = await new_order(client, session)
    assert not (await confirm_payment(session, oid, True, staff)).changed


async def test_customer_gets_payment_messages_when_linked(client, session, monkeypatch):
    from jaxa_api.services.order_status import confirm_payment
    staff = await add_staff(session, 8405)
    oid = await card_order_id(client, session, monkeypatch)
    cust = (await session.execute(m.Customer.__table__.insert().values(tg_id=8999001, name="Mijoz")
                                  .returning(m.Customer.__table__.c.id))).scalar_one()
    await session.execute(m.Order.__table__.update().where(m.Order.__table__.c.id == oid).values(customer_id=cust))
    await session.commit()
    await confirm_payment(session, oid, True, staff)
    rows = (await session.execute(select(m.NotifyOutbox.payload).where(m.NotifyOutbox.kind == "order_status")
                                  )).scalars().all()
    assert {"orderId": oid, "status": "payment_ok"} in rows


async def test_non_staff_payment_press_rejected(monkeypatch, client, session):
    from test_telegram_webhook import URL, bot_settings, hdr, make_client, press
    from tests_helpers import FakeTelegram

    oid = await card_order_id(client, session, monkeypatch)
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await c.post(URL, json=press(973000, 8499, f"o:{oid}:paid"), headers=hdr())
    assert (await reload(session, m.Order, oid)).payment_status == "checking"
    assert tg.edited == []


async def test_paid_press_through_webhook(monkeypatch, client, session):
    from test_telegram_webhook import URL, bot_settings, hdr, make_client, press
    from tests_helpers import FakeTelegram

    await add_staff(session, 8501, "owner")
    oid = await card_order_id(client, session, monkeypatch)
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await c.post(URL, json=press(974000, 8501, f"o:{oid}:nopay"), headers=hdr())
        assert [b["callback_data"] for row in tg.edited[-1][3] for b in row] == [f"o:{oid}:nopayok", f"o:{oid}:back"]
        await c.post(URL, json=press(974001, 8501, f"o:{oid}:paid"), headers=hdr())
    assert (await reload(session, m.Order, oid)).payment_status == "paid"
    assert [b["callback_data"] for row in tg.edited[-1][3] for b in row] == [f"o:{oid}:preparing", f"o:{oid}:cancel"]
