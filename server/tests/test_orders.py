"""POST /api/orders and GET /api/orders/{number} against the test database (GitHub Actions)."""
import asyncio
import copy
import uuid

import pytest
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from jaxa_api import models as m
from jaxa_api.config import get_settings
from jaxa_api.services import orders as svc
from jaxa_api.services.requests import parse_order, request_hash

pytestmark = pytest.mark.db

ORIGIN = get_settings().site_url.rstrip("/") or "http://127.0.0.1:8040"
HEADERS = {"Origin": ORIGIN}


def order_body(**changes) -> dict:
    body = {
        "items": [{"kind": "product", "id": "carbon-shampoo", "qty": 2}],
        "customer": {"name": "Ali Valiyev", "phone": "+998 90 123 45 67"},
        "delivery": {"method": "pickup"},
        "comment": "", "lang": "qq", "consent": True, "idempotencyKey": str(uuid.uuid4()),
    }
    body.update(copy.deepcopy(changes))
    return body


async def stock(session, slug: str) -> int:
    return (await session.execute(select(m.Product.stock_count).where(m.Product.slug == slug))).scalar_one()


async def count(session, model) -> int:
    return (await session.execute(select(func.count()).select_from(model))).scalar_one()


async def post(client, body, **kw):
    return await client.post("/api/orders", json=body, headers={**HEADERS, **kw.pop("headers", {})}, **kw)


async def test_happy_path_numbers_and_stock(client, session):
    before = await stock(session, "carbon-shampoo")
    r = await post(client, order_body(items=[{"kind": "product", "id": "carbon-shampoo", "qty": 2},
                                             {"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}]))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["number"].startswith("JB-") and len(body["number"]) == 8
    assert (body["subtotal"], body["discountTotal"], body["deliveryFee"], body["total"]) == \
        (2 * 95_000 + 153_000, 180_000 - 153_000, 0, 343_000)
    assert body["status"] == "new" and len(body["viewToken"]) >= 43
    assert [i["id"] for i in body["items"]] == ["carbon-shampoo", "bundle-fade-styling"]
    assert await stock(session, "carbon-shampoo") == before - 3  # 2 + 1 inside the bundle
    order = (await session.execute(select(m.Order).where(m.Order.number == body["number"]))).scalar_one()
    assert order.view_token_hash == svc.token_hash(body["viewToken"]) and body["viewToken"] not in str(order.__dict__)
    contact = await session.get(m.OrderContact, order.id)
    assert (contact.name, contact.phone, contact.address) == ("Ali Valiyev", "+998901234567", None)


async def test_client_price_ignored(client):
    body = order_body()
    body["items"][0]["price"] = 1
    body["total"] = 1
    r = await post(client, body)
    assert r.status_code == 201 and r.json()["total"] == 2 * 95_000


async def test_delivery_fee_null_means_zero_and_address_stored(client, session):
    r = await post(client, order_body(delivery={"method": "delivery", "address": "Nukus, Dosnazarov 12"}))
    assert r.status_code == 201 and r.json()["deliveryFee"] == 0
    order_id = (await session.execute(select(m.Order.id).where(m.Order.number == r.json()["number"]))).scalar_one()
    assert (await session.get(m.OrderContact, order_id)).address == "Nukus, Dosnazarov 12"


async def test_delivery_fee_from_settings(client, session):
    await session.execute(update(m.Setting).where(m.Setting.key == "delivery").values(
        value={"fee": 15000, "free_threshold": 200000, "enabled": True}))
    r = await post(client, order_body(delivery={"method": "delivery", "address": "Nukus, Dosnazarov 12"},
                                      items=[{"kind": "product", "id": "matte-clay-pomade", "qty": 1}]))
    assert r.json()["deliveryFee"] == 15_000 and r.json()["total"] == 100_000


async def test_free_delivery_only_once_per_phone(client, session):
    await session.execute(update(m.Setting).where(m.Setting.key == "delivery").values(
        value={"fee": 15000, "free_threshold": 200000, "enabled": True}))
    big = [{"kind": "product", "id": "noir-oud-parfyum", "qty": 1}]  # 255 000 >= 200 000
    where = {"method": "delivery", "address": "Nukus, Dosnazarov 12"}
    first = (await post(client, order_body(items=big, delivery=where))).json()
    assert first["deliveryFee"] == 0 and first["freeDelivery"] is True
    second = (await post(client, order_body(items=big, delivery=where,
                                            customer={"name": "Ali", "phone": "901234567"}))).json()
    assert second["deliveryFee"] == 15000 and second["freeDelivery"] is False and second["total"] == 270000
    other = (await post(client, order_body(items=big, delivery=where,
                                           customer={"name": "Vali", "phone": "+998 91 000 00 00"}))).json()
    assert other["freeDelivery"] is True


async def test_cancelled_free_order_does_not_count(client, session):
    big = [{"kind": "product", "id": "noir-oud-parfyum", "qty": 1}]
    where = {"method": "delivery", "address": "Nukus, Dosnazarov 12"}
    first = (await post(client, order_body(items=big, delivery=where))).json()
    await session.execute(update(m.Order).where(m.Order.number == first["number"]).values(status="cancelled"))
    again = (await post(client, order_body(items=big, delivery=where))).json()
    assert again["freeDelivery"] is True


async def test_out_of_stock_rolls_back_everything(client, session):
    await session.execute(update(m.Product).where(m.Product.slug == "velvet-oud-extrait").values(stock_count=1))
    before, orders_before = await stock(session, "carbon-shampoo"), await count(session, m.Order)
    r = await post(client, order_body(items=[{"kind": "product", "id": "carbon-shampoo", "qty": 1},
                                             {"kind": "product", "id": "velvet-oud-extrait", "qty": 2}]))
    assert r.status_code == 409 and r.json() == {"error": "out_of_stock", "items": ["velvet-oud-extrait"]}
    assert await stock(session, "carbon-shampoo") == before
    assert await stock(session, "velvet-oud-extrait") == 1
    assert await count(session, m.Order) == orders_before


async def test_bundle_and_product_share_stock(client, session):
    await session.execute(update(m.Product).where(m.Product.slug == "matte-clay-pomade").values(stock_count=2))
    r = await post(client, order_body(items=[{"kind": "product", "id": "matte-clay-pomade", "qty": 2},
                                             {"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}]))
    assert r.status_code == 409 and set(r.json()["items"]) == {"matte-clay-pomade", "bundle-fade-styling"}


async def test_inactive_item_unavailable(client):
    r = await post(client, order_body(items=[{"kind": "product", "id": "no-such-thing", "qty": 1}]))
    assert r.status_code == 422 and r.json() == {"error": "item_unavailable", "items": ["no-such-thing"]}


async def test_idempotent_retry_returns_same_order(client, session):
    body = order_body()
    first = await post(client, body)
    before = await stock(session, "carbon-shampoo")
    again = await post(client, body)
    assert first.status_code == 201 and again.status_code == 200
    assert again.json()["number"] == first.json()["number"]
    assert again.json()["viewToken"] == first.json()["viewToken"]
    assert await stock(session, "carbon-shampoo") == before


async def test_idempotency_conflict(client):
    body = order_body()
    assert (await post(client, body)).status_code == 201
    other = {**body, "comment": "boshqa"}
    r = await post(client, other)
    assert r.status_code == 409 and r.json() == {"error": "idempotency_conflict"}


async def test_phone_normalisation_stored(client, session):
    r = await post(client, order_body(customer={"name": "Ali", "phone": "90-123-45-67"}))
    order_id = (await session.execute(select(m.Order.id).where(m.Order.number == r.json()["number"]))).scalar_one()
    assert (await session.get(m.OrderContact, order_id)).phone == "+998901234567"
    r = await post(client, order_body(customer={"name": "Ali", "phone": "8 90 123 45 67"}))
    assert r.status_code == 422 and r.json() == {"error": "validation", "fields": {"phone": "format"}}


async def test_rejects_bad_origin(client):
    r = await post(client, order_body(), headers={"Origin": "https://evil.example"})
    assert r.status_code == 403


async def test_rejects_form_encoded_body(client):
    r = await client.post("/api/orders", data={"items": "x"}, headers=HEADERS)
    assert r.status_code == 415


async def test_rate_limit_429(client):
    for _ in range(5):
        assert (await post(client, order_body(items=[{"kind": "product", "id": "matte-clay-pomade", "qty": 1}]))
                ).status_code == 201
    r = await post(client, order_body())
    assert r.status_code == 429 and r.json()["error"] == "rate_limited"
    assert 0 < r.json()["retryAfter"] <= 600 and r.headers["retry-after"] == str(r.json()["retryAfter"])


async def test_order_view_needs_token(client):
    created = (await post(client, order_body())).json()
    wrong = await client.get(f"/api/orders/{created['number']}", params={"t": "x" * 43})
    missing = await client.get("/api/orders/JB-99999", params={"t": created["viewToken"]})
    assert wrong.status_code == missing.status_code == 404 and wrong.json() == missing.json()
    ok = await client.get(f"/api/orders/{created['number']}", params={"t": created["viewToken"]})
    assert ok.status_code == 200 and ok.headers["cache-control"] == "no-store"
    text_ = ok.text
    assert "Ali" not in text_ and "998901234567" not in text_ and "viewToken" not in ok.json()
    assert ok.json()["total"] == created["total"]


async def test_payment_row_cash_pending(client, session):
    created = (await post(client, order_body())).json()
    order = (await session.execute(select(m.Order).where(m.Order.number == created["number"]))).scalar_one()
    assert (order.payment_method, order.payment_status) == ("cash", "unpaid")
    payment = (await session.execute(select(m.Payment).where(m.Payment.order_id == order.id))).scalar_one()
    assert (payment.provider, payment.amount, payment.status) == ("cash", created["total"], "pending")


async def test_outbox_payload_has_no_personal_data(client, session):
    created = (await post(client, order_body())).json()
    row = (await session.execute(select(m.NotifyOutbox).order_by(m.NotifyOutbox.id.desc()).limit(1))).scalar_one()
    assert row.kind == "order_new" and row.status == "pending"
    assert set(row.payload) == {"orderId", "number", "total", "itemCount"}
    assert row.payload["number"] == created["number"] and row.payload["itemCount"] == 2
    assert "Ali" not in str(row.payload) and "998" not in str(row.payload)


# ---------------------------------------------------------------- races: real commits, cleaned up afterwards

@pytest.fixture
async def committed(engine):
    """Sessions that really commit; restores stock and deletes the orders the test made."""
    maker = async_sessionmaker(engine, expire_on_commit=False)
    keys: list[str] = []
    async with maker() as s:
        saved = dict((await s.execute(select(m.Product.slug, m.Product.stock_count))).all())
    yield maker, keys
    async with maker() as s:
        ids = list((await s.execute(select(m.Order.id).where(m.Order.idempotency_key.in_(keys)))).scalars())
        if ids:
            await s.execute(delete(m.NotifyOutbox).where(text("(payload->>'orderId')::bigint = any(:ids)")),
                            {"ids": ids})
            await s.execute(delete(m.Payment).where(m.Payment.order_id.in_(ids)))
            await s.execute(delete(m.Order).where(m.Order.id.in_(ids)))
        for slug, value in saved.items():
            await s.execute(update(m.Product).where(m.Product.slug == slug).values(stock_count=value))
        await s.commit()


async def _create(maker, body):
    req = parse_order(body)
    async with maker() as s:
        try:
            return await svc.create_order(s, req, request_hash(req))
        except svc.OutOfStock:
            return 409, None


async def test_concurrent_last_item(committed):
    maker, keys = committed
    async with maker() as s:
        await s.execute(update(m.Product).where(m.Product.slug == "velvet-oud-extrait").values(stock_count=1))
        await s.commit()
    bodies = [order_body(items=[{"kind": "product", "id": "velvet-oud-extrait", "qty": 1}]) for _ in range(2)]
    keys += [b["idempotencyKey"] for b in bodies]
    results = await asyncio.gather(*(_create(maker, b) for b in bodies))
    assert sorted(status for status, _ in results) == [201, 409]
    async with maker() as s:
        assert await stock(s, "velvet-oud-extrait") == 0


async def test_parallel_same_key_one_order(committed):
    maker, keys = committed
    body = order_body()
    keys.append(body["idempotencyKey"])
    results = await asyncio.gather(_create(maker, body), _create(maker, body))
    assert sorted(status for status, _ in results) == [200, 201]
    assert results[0][1]["number"] == results[1][1]["number"]
    async with maker() as s:
        n = (await s.execute(select(func.count()).select_from(m.Order)
                             .where(m.Order.idempotency_key == body["idempotencyKey"]))).scalar_one()
        assert n == 1


# --------------------------------------------------------------------------- stage 5: follow in Telegram

def bot_on(monkeypatch, on: bool = True) -> None:
    from jaxa_api.config import load_settings

    if on:
        monkeypatch.setenv("SALES_BOT_TOKEN", "1:x")
        monkeypatch.setenv("TG_WEBHOOK_SECRET", "s" * 32)
        monkeypatch.setenv("SALES_BOT_USERNAME", "jaxa_test_bot")
    else:
        monkeypatch.delenv("SALES_BOT_TOKEN", raising=False)
    settings = load_settings(_env_file=None)
    monkeypatch.setattr(svc, "get_settings", lambda: settings)


async def test_order_answer_has_follow_url_when_bot_on(client, session, monkeypatch):
    bot_on(monkeypatch)
    body = order_body()
    r = await post(client, body)
    assert r.status_code == 201
    url = r.json()["followUrl"]
    token = url.split("start=o_")[1]
    assert url.startswith("https://t.me/jaxa_test_bot?start=o_") and len(token) == 32
    stored = (await session.execute(select(m.OrderFollow.token_hash).join(m.Order).where(
        m.Order.number == r.json()["number"]))).scalar_one()
    assert stored == svc.token_hash(token) and token not in stored


async def test_replay_returns_same_follow_url(client, monkeypatch):
    bot_on(monkeypatch)
    body = order_body()
    first = await post(client, body)
    again = await post(client, body)
    assert again.status_code == 200 and again.json()["followUrl"] == first.json()["followUrl"]


async def test_no_follow_url_when_bot_off(client, monkeypatch):
    bot_on(monkeypatch, on=False)
    r = await post(client, order_body())
    assert r.status_code == 201 and "followUrl" not in r.json()


# --------------------------------------------------------------------------- stage 5b: card transfer with a receipt

def card_on(monkeypatch, number: str = "8600123412341234") -> None:
    from jaxa_api.config import load_settings

    monkeypatch.setenv("PAY_CARD_NUMBER", number)
    monkeypatch.setenv("PAY_CARD_HOLDER", "NAMUNA EGASI")
    from jaxa_api.services import payment_card
    settings = load_settings(_env_file=None)
    monkeypatch.setattr(svc, "get_settings", lambda: settings)
    monkeypatch.setattr(payment_card, "get_settings", lambda: settings)  # no payment_card setting row: env vars


def receipt() -> dict:
    import base64
    import io

    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (300, 500), "white").save(buf, "PNG")
    return {"type": "image/png", "data": base64.b64encode(buf.getvalue()).decode()}


async def test_card_order_stores_receipt_and_checking(client, session, monkeypatch):
    card_on(monkeypatch)
    outbox_before = await count(session, m.NotifyOutbox)
    r = await post(client, order_body(payment="card_transfer", receipt=receipt()))
    assert r.status_code == 201, r.text
    assert (r.json()["paymentMethod"], r.json()["paymentStatus"]) == ("card_transfer", "checking")
    order = (await session.execute(select(m.Order).where(m.Order.number == r.json()["number"]))).scalar_one()
    payment = (await session.execute(select(m.Payment).where(m.Payment.order_id == order.id))).scalar_one()
    assert (payment.provider, payment.amount, payment.status) == ("card_transfer", order.total, "pending")
    rec = (await session.execute(select(m.PaymentReceipt).where(m.PaymentReceipt.order_id == order.id))).scalar_one()
    assert rec.image.startswith(b"\xff\xd8") and rec.mime == "image/jpeg" and rec.size == len(rec.image)
    assert await count(session, m.NotifyOutbox) == outbox_before + 1


async def test_card_order_replay_same_receipt(client, session, monkeypatch):
    card_on(monkeypatch)
    body = order_body(payment="card_transfer", receipt=receipt())
    first = await post(client, body)
    again = await post(client, body)
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json()["number"] == first.json()["number"]
    order_id = (await session.execute(select(m.Order.id).where(m.Order.number == first.json()["number"]))).scalar_one()
    n = (await session.execute(select(func.count()).select_from(m.PaymentReceipt)
                               .where(m.PaymentReceipt.order_id == order_id))).scalar_one()
    assert n == 1


async def test_card_off_rejected(client, session, monkeypatch):
    card_on(monkeypatch, number="")
    before = await stock(session, "carbon-shampoo")
    r = await post(client, order_body(payment="card_transfer", receipt=receipt()))
    assert r.status_code == 422 and r.json()["fields"] == {"payment": "unavailable"}
    assert await stock(session, "carbon-shampoo") == before


async def test_card_receipt_not_a_picture_is_422(client, session, monkeypatch):
    import base64
    card_on(monkeypatch)
    before = await stock(session, "carbon-shampoo")
    bad = {"type": "image/png", "data": base64.b64encode(b"not a picture at all").decode()}
    r = await post(client, order_body(payment="card_transfer", receipt=bad))
    assert r.status_code == 422 and r.json()["fields"] == {"receipt": "type"}
    assert await stock(session, "carbon-shampoo") == before
