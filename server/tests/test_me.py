"""/api/me (stage 6A): profile, own orders, favourites, addresses; never another customer's rows. DB tests on CI."""
import pytest
from sqlalchemy import insert, select

from jaxa_api import models as m
from jaxa_api.services import auth
from test_orders import HEADERS, order_body, post
from tests_helpers import use_env

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def login(session, tg_id: int, name: str = "Aziz Valiyev", phone: str = "+998901112233"):
    cid = (await session.execute(insert(m.Customer).values(tg_id=tg_id, name=name, phone=phone, lang="qq")
                                 .returning(m.Customer.id))).scalar_one()
    return cid, {"jb_session": await auth.create_session(session, cid)}


async def test_me_needs_login(client):
    for path in ("/api/me/orders", "/api/me/favorites", "/api/me/addresses"):
        assert (await client.get(path)).status_code == 401
    for cookies in ({}, {"jb_session": "nope"}):
        r = await client.get("/api/me", cookies=cookies)
        assert r.status_code == 200 and r.json() == {"loggedIn": False}


async def test_me_profile_masked_and_full_phone(client, session):
    _, ck = await login(session, 9201)
    body = (await client.get("/api/me", cookies=ck)).json()
    assert body["name"] == "Aziz Valiyev" and body["phone"] == "+998901112233"
    assert body["phoneMasked"] == "+998 ** *** 22 33" and body["lang"] == "qq" and body["role"] == "customer"
    assert body["loggedIn"] is True


async def test_me_role_staff(client, session):
    await session.execute(insert(m.Staff).values(tg_id=9202, name="Jaxa", role="owner"))
    _, ck = await login(session, 9202)
    assert (await client.get("/api/me", cookies=ck)).json()["role"] == "owner"


async def test_patch_me_name_and_lang(client, session):
    _, ck = await login(session, 9203)
    r = await client.patch("/api/me", json={"name": "  Aziz  ", "lang": "ru"}, headers=HEADERS, cookies=ck)
    assert r.status_code == 200 and r.json()["name"] == "Aziz" and r.json()["lang"] == "ru"
    for bad in ({"name": "A"}, {"name": "x" * 61}, {"lang": "de"}):
        assert (await client.patch("/api/me", json=bad, headers=HEADERS, cookies=ck)).status_code == 422


async def test_logged_in_order_is_linked_and_listed(client, session):
    cid, ck = await login(session, 9204)
    r = await post(client, order_body(), cookies=ck)
    assert r.status_code == 201
    number = r.json()["number"]
    assert (await session.execute(select(m.Order.customer_id).where(m.Order.number == number))).scalar_one() == cid
    orders = (await client.get("/api/me/orders", cookies=ck)).json()["orders"]
    assert [o["number"] for o in orders] == [number] and orders[0]["items"][0]["id"] == "carbon-shampoo"


async def test_anonymous_order_not_linked(client, session):
    r = await post(client, order_body())
    assert (await session.execute(select(m.Order.customer_id).where(
        m.Order.number == r.json()["number"]))).scalar_one() is None


async def test_orders_of_others_never_shown(client, session):
    _, a = await login(session, 9205)
    _, b = await login(session, 9206, phone="+998901112244")
    await post(client, order_body(), cookies=a)
    assert (await client.get("/api/me/orders", cookies=b)).json()["orders"] == []


async def test_favourites_put_list_delete_scoped(client, session):
    _, a = await login(session, 9207)
    _, b = await login(session, 9208, phone="+998901112255")
    assert (await client.put("/api/me/favorites/carbon-shampoo", json={}, headers=HEADERS, cookies=a)).status_code == 200
    assert (await client.put("/api/me/favorites/carbon-shampoo", json={}, headers=HEADERS, cookies=a)).status_code == 200
    assert (await client.put("/api/me/favorites/no-such", json={}, headers=HEADERS, cookies=a)).status_code == 404
    assert (await client.get("/api/me/favorites", cookies=a)).json()["slugs"] == ["carbon-shampoo"]
    assert (await client.get("/api/me/favorites", cookies=b)).json()["slugs"] == []
    await client.request("DELETE", "/api/me/favorites/carbon-shampoo", json={}, headers=HEADERS, cookies=a)
    assert (await client.get("/api/me/favorites", cookies=a)).json()["slugs"] == []


async def test_favourites_merge(client, session):
    _, ck = await login(session, 9209)
    r = await client.post("/api/me/favorites/merge", json={"slugs": ["carbon-shampoo", "no-such", "carbon-shampoo"]},
                          headers=HEADERS, cookies=ck)
    assert r.status_code == 200 and r.json()["slugs"] == ["carbon-shampoo"]
    big = {"slugs": [f"s{i}" for i in range(101)]}
    assert (await client.post("/api/me/favorites/merge", json=big, headers=HEADERS, cookies=ck)).status_code == 422


async def test_addresses_limit_and_scope(client, session):
    _, a = await login(session, 9210)
    _, b = await login(session, 9211, phone="+998901112266")
    ids = []
    for i in range(5):
        r = await client.post("/api/me/addresses", json={"text": f"Nókis, kóshe {i + 1}", "label": "Úy"},
                              headers=HEADERS, cookies=a)
        assert r.status_code == 201
        ids.append(r.json()["id"])
    assert (await client.post("/api/me/addresses", json={"text": "Nókis, kóshe 6"}, headers=HEADERS,
                              cookies=a)).status_code == 409
    assert (await client.post("/api/me/addresses", json={"text": "abc"}, headers=HEADERS, cookies=a)).status_code == 422
    assert (await client.request("DELETE", f"/api/me/addresses/{ids[0]}", json={}, headers=HEADERS,
                                 cookies=b)).status_code == 404
    assert (await client.request("DELETE", f"/api/me/addresses/{ids[0]}", json={}, headers=HEADERS,
                                 cookies=a)).status_code == 200
    assert len((await client.get("/api/me/addresses", cookies=a)).json()["addresses"]) == 4
    assert (await client.get("/api/me/addresses", cookies=b)).json()["addresses"] == []


async def test_me_writes_need_origin(client, session):
    _, ck = await login(session, 9212)
    assert (await client.patch("/api/me", json={"lang": "ru"}, cookies=ck)).status_code == 403
