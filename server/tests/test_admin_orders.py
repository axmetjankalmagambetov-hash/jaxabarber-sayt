"""Stage 7 orders and course applications in the admin: transitions, stock, payment, notification, search."""
import pytest
from sqlalchemy import func, select

from jaxa_api import models as m
from admin_helpers import ORIGIN_HEADERS as H, id_of, staff_cookie
from test_orders import order_body, post, stock
from tests_helpers import use_env

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def new_order(client, **changes) -> str:
    r = await post(client, order_body(**changes))
    assert r.status_code == 201, r.text
    return r.json()["number"]


async def to(client, ck, number, target):
    return await client.post(f"/api/admin/orders/{number}/status", json={"to": target}, headers=H, cookies=ck)


@pytest.mark.parametrize("path,ok", [
    (["preparing", "ready", "delivered"], True),
    (["ready"], False), (["delivered"], False), (["preparing", "delivered"], False),
    (["cancelled"], True), (["preparing", "ready", "cancelled"], True),
])
async def test_transitions(client, session, path, ok):
    _, ck = await staff_cookie(session, "manager")
    number = await new_order(client)
    results = [await to(client, ck, number, t) for t in path]
    assert all(r.status_code == 200 for r in results[:-1])
    assert results[-1].status_code == (200 if ok else 409)
    if not ok:
        assert results[-1].json()["error"] == "transition"


async def test_final_status_cannot_change(client, session):
    _, ck = await staff_cookie(session, "owner")
    number = await new_order(client)
    assert (await to(client, ck, number, "cancelled")).status_code == 200
    for target in ("preparing", "cancelled", "delivered"):
        assert (await to(client, ck, number, target)).status_code == 409
    assert (await to(client, ck, number, "paid")).status_code == 422


async def test_cancel_restores_stock(client, session):
    _, ck = await staff_cookie(session, "manager")
    before = await stock(session, "carbon-shampoo")
    number = await new_order(client)
    assert await stock(session, "carbon-shampoo") == before - 2
    assert (await to(client, ck, number, "cancelled")).json()["paymentStatus"] == "cancelled"
    assert await stock(session, "carbon-shampoo") == before


async def test_cancel_returns_bundle_stock_by_snapshot(client, session):
    """The bundle changes after the order: cancel returns what the order took, not the new composition."""
    _, ck = await staff_cookie(session, "owner")
    pomade0, shampoo0 = await stock(session, "matte-clay-pomade"), await stock(session, "carbon-shampoo")
    number = await new_order(client, items=[{"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}])
    bid = await id_of(session, m.Bundle, "bundle-fade-styling")
    row = next(b for b in (await client.get("/api/admin/bundles", cookies=ck)).json()["items"] if b["id"] == bid)
    oil = await id_of(session, m.Product, "atelier-beard-oil")
    r = await client.patch(f"/api/admin/bundles/{bid}", json={"items": [{"productId": oil, "qty": 1}],
                                                               "updatedAt": row["updatedAt"]}, headers=H, cookies=ck)
    assert r.status_code == 200
    oil0 = await stock(session, "atelier-beard-oil")
    assert (await to(client, ck, number, "cancelled")).status_code == 200
    assert await stock(session, "matte-clay-pomade") == pomade0
    assert await stock(session, "carbon-shampoo") == shampoo0
    assert await stock(session, "atelier-beard-oil") == oil0


async def test_delivered_marks_paid(client, session):
    _, ck = await staff_cookie(session, "manager")
    number = await new_order(client)
    for t in ("preparing", "ready", "delivered"):
        r = await to(client, ck, number, t)
    assert r.json()["paymentStatus"] == "paid"
    order_id = (await session.execute(select(m.Order.id).where(m.Order.number == number))).scalar_one()
    pay = (await session.execute(select(m.Payment).where(m.Payment.order_id == order_id))).scalar_one()
    assert pay.status == "paid" and pay.performed_at is not None


async def test_status_change_enqueues_notify(client, session):
    from test_me import login
    _, customer = await login(session, 9311, phone="+998901119999")
    _, ck = await staff_cookie(session, "manager")
    r = await post(client, order_body(), cookies=customer)
    number = r.json()["number"]

    async def outbox() -> int:
        return (await session.execute(select(func.count()).select_from(m.NotifyOutbox)
                                      .where(m.NotifyOutbox.kind == "order_status"))).scalar_one()
    before = await outbox()
    assert (await to(client, ck, number, "preparing")).status_code == 200
    assert await outbox() == before + 1


async def test_search_by_last4(client, session):
    _, ck = await staff_cookie(session, "manager")
    number = await new_order(client, customer={"name": "Qidiruv Test", "phone": "+998 90 777 43 21"})
    items = (await client.get("/api/admin/orders?q=4321", cookies=ck)).json()["items"]
    assert number in [o["number"] for o in items]
    assert all(o["number"] != number for o in (await client.get("/api/admin/orders?q=9999",
                                                                 cookies=ck)).json()["items"])
    by_number = (await client.get(f"/api/admin/orders?q={number}", cookies=ck)).json()["items"]
    assert [o["number"] for o in by_number] == [number]
    short = (await client.get(f"/api/admin/orders?q={int(number[3:])}", cookies=ck)).json()["items"]
    assert [o["number"] for o in short] == [number]
    assert (await client.get("/api/admin/orders?q=abc", cookies=ck)).status_code == 422
    assert "phone" not in items[0]  # the list shows names; the phone only in the detail


async def test_detail_has_contact_and_next_steps(client, session):
    _, ck = await staff_cookie(session, "owner")
    number = await new_order(client)
    body = (await client.get(f"/api/admin/orders/{number}", cookies=ck)).json()
    assert body["phone"] == "+998901234567" and body["name"] == "Ali Valiyev"
    assert body["next"] == ["preparing", "cancelled"] and body["items"][0]["id"] == "carbon-shampoo"
    assert (await client.get("/api/admin/orders/JB-99999", cookies=ck)).status_code == 404


async def test_open_filter_and_counts(client, session):
    _, ck = await staff_cookie(session, "manager")
    number = await new_order(client)
    body = (await client.get("/api/admin/orders?status=open", cookies=ck)).json()
    assert number in [o["number"] for o in body["items"]] and body["counts"]["new"] >= 1
    assert (await client.get("/api/admin/orders?status=lost", cookies=ck)).status_code == 422


async def test_list_rows_show_first_item_and_count(client, session):
    _, ck = await staff_cookie(session, "manager")
    number = await new_order(client)
    row = next(o for o in (await client.get(f"/api/admin/orders?q={number}", cookies=ck)).json()["items"])
    assert row["itemCount"] >= 1 and isinstance(row["firstItem"], dict) and row["firstItem"].get("qq")


async def test_course_application_status(client, session):
    _, ck = await staff_cookie(session, "manager")
    course = await id_of(session, m.Course, "course-skin-fade-pro")
    app_id = (await session.execute(m.CourseApplication.__table__.insert().values(
        course_id=course, name="Ariza Test", phone="+998901112200").returning(m.CourseApplication.id))).scalar_one()
    items = (await client.get("/api/admin/course-applications?status=new", cookies=ck)).json()["items"]
    assert any(a["id"] == app_id and a["next"] == ["contacted", "enrolled", "rejected"] for a in items)
    r = await client.post(f"/api/admin/course-applications/{app_id}/status", json={"to": "contacted"}, headers=H,
                          cookies=ck)
    assert r.status_code == 200 and r.json()["status"] == "contacted"
    r = await client.post(f"/api/admin/course-applications/{app_id}/status", json={"to": "contacted"}, headers=H,
                          cookies=ck)
    assert r.status_code == 409
    assert (await client.post("/api/admin/course-applications/999999/status", json={"to": "contacted"}, headers=H,
                              cookies=ck)).status_code == 404
