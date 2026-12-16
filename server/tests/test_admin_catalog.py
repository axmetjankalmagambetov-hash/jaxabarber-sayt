"""Stage 7 catalog editing: create / edit / deactivate reach /api/catalog, optimistic locking, validation, scope."""
import pytest

from jaxa_api import models as m
from admin_helpers import ORIGIN_HEADERS as H, audit_rows, id_of, staff_cookie
from tests_helpers import use_env

pytestmark = pytest.mark.db
NAME = {"qq": "Sınaq shampun", "uz": "Sinov şampun", "ru": "Тест", "en": "Test"}


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def catalog(client):
    r = await client.get("/api/catalog")
    return r.headers["etag"], r.json()


async def test_create_edit_deactivate_product_reaches_catalog(client, session):
    _, ck = await staff_cookie(session, "manager")
    etag0, _ = await catalog(client)
    cat = await id_of(session, m.Category, "shampun")
    r = await client.post("/api/admin/products", json={"slug": "sinov-shampun", "categoryId": cat, "price": 45000,
                                                       "stockCount": 4, "name": NAME}, headers=H, cookies=ck)
    assert r.status_code == 201, r.text
    row = r.json()
    etag1, data = await catalog(client)
    assert etag1 != etag0 and any(p["id"] == "sinov-shampun" and p["price"] == 45000 for p in data["products"])
    r = await client.patch(f"/api/admin/products/{row['id']}", json={"price": 47000, "updatedAt": row["updatedAt"]},
                           headers=H, cookies=ck)
    assert r.status_code == 200 and r.json()["price"] == 47000
    etag2, data = await catalog(client)
    assert etag2 != etag1 and next(p for p in data["products"] if p["id"] == "sinov-shampun")["price"] == 47000
    r = await client.request("DELETE", f"/api/admin/products/{row['id']}", json={}, headers=H, cookies=ck)
    assert r.status_code == 200 and r.json()["active"] is False
    _, data = await catalog(client)
    assert all(p["id"] != "sinov-shampun" for p in data["products"])
    listed = (await client.get("/api/admin/products", cookies=ck)).json()["items"]
    assert any(p["slug"] == "sinov-shampun" and p["active"] is False for p in listed)  # admin still sees it
    assert [a.action for a in await audit_rows(session, "products", row["id"])] == ["create", "update", "deactivate"]


async def test_stale_update_409(client, session):
    _, ck = await staff_cookie(session, "owner")
    pid = await id_of(session, m.Product, "carbon-shampoo")
    row = next(p for p in (await client.get("/api/admin/products", cookies=ck)).json()["items"] if p["id"] == pid)
    first = await client.patch(f"/api/admin/products/{pid}", json={"stockCount": 3, "updatedAt": row["updatedAt"]},
                               headers=H, cookies=ck)
    assert first.status_code == 200
    second = await client.patch(f"/api/admin/products/{pid}", json={"stockCount": 7, "updatedAt": row["updatedAt"]},
                                headers=H, cookies=ck)
    assert second.status_code == 409 and second.json() == {"error": "stale"}
    missing = await client.patch(f"/api/admin/products/{pid}", json={"stockCount": 7}, headers=H, cookies=ck)
    assert missing.status_code == 409


async def test_bundle_price_never_accepted(client, session):
    _, ck = await staff_cookie(session, "owner")
    bid = await id_of(session, m.Bundle, "bundle-fade-styling")
    row = next(b for b in (await client.get("/api/admin/bundles", cookies=ck)).json()["items"] if b["id"] == bid)
    for bad in ({"price": 1000}, {"originalPrice": 1}):
        r = await client.patch(f"/api/admin/bundles/{bid}", json={**bad, "updatedAt": row["updatedAt"]},
                               headers=H, cookies=ck)
        assert r.status_code == 422 and list(r.json()["fields"].values()) == ["not_allowed"]
    shampoo, oil = await id_of(session, m.Product, "carbon-shampoo"), await id_of(session, m.Product, "atelier-beard-oil")
    r = await client.patch(f"/api/admin/bundles/{bid}", json={"items": [{"productId": shampoo, "qty": 2},
                                                                         {"productId": oil, "qty": 1}],
                                                               "discountPct": 10, "updatedAt": row["updatedAt"]},
                           headers=H, cookies=ck)
    assert r.status_code == 200, r.text
    price = (await client.get(f"/api/admin/bundles/{bid}/price", cookies=ck)).json()
    assert price == {"discountPct": 10, "originalPrice": r.json()["originalPrice"], "price": r.json()["price"]}
    assert price["price"] % 1000 == 0 and price["price"] <= price["originalPrice"]


async def test_mxik_validation(client, session):
    _, ck = await staff_cookie(session, "owner")
    pid = await id_of(session, m.Product, "carbon-shampoo")
    row = next(p for p in (await client.get("/api/admin/products", cookies=ck)).json()["items"] if p["id"] == pid)
    for bad in ("123", "1234567890123456X", 12345678901234567):
        r = await client.patch(f"/api/admin/products/{pid}", json={"mxikCode": bad, "updatedAt": row["updatedAt"]},
                               headers=H, cookies=ck)
        assert r.status_code == 422 and r.json()["fields"] == {"mxikCode": "format"}
    r = await client.patch(f"/api/admin/products/{pid}", json={"mxikCode": "12345678901234567", "vatPercent": 12,
                                                               "updatedAt": row["updatedAt"]}, headers=H, cookies=ck)
    assert r.status_code == 200 and r.json()["mxikCode"] == "12345678901234567"
    r = await client.patch(f"/api/admin/products/{pid}", json={"vatPercent": 101, "updatedAt": r.json()["updatedAt"]},
                           headers=H, cookies=ck)
    assert r.json()["fields"] == {"vatPercent": "range"}


async def test_master_cannot_touch_other_master(client, session):
    own, other = await id_of(session, m.Master, "azamat"), await id_of(session, m.Master, "dawlet")
    _, ck = await staff_cookie(session, "master", "azamat")
    masters = (await client.get("/api/admin/masters", cookies=ck)).json()["items"]
    assert [x["id"] for x in masters] == [own]
    services = (await client.get("/api/admin/services", cookies=ck)).json()["items"]
    assert services and all(s["masterId"] == own for s in services)
    # own profile: allowed fields only
    r = await client.patch(f"/api/admin/masters/{own}", json={"rating": "5.0", "updatedAt": masters[0]["updatedAt"]},
                           headers=H, cookies=ck)
    assert r.status_code == 422 and r.json()["fields"] == {"rating": "forbidden"}
    r = await client.patch(f"/api/admin/masters/{own}", json={"schedule": "10:00–20:00",
                                                              "updatedAt": masters[0]["updatedAt"]},
                           headers=H, cookies=ck)
    assert r.status_code == 200
    # a new service is always his own, even when another master's id is sent
    svc = {"name": {"qq": "Soqol", "uz": "Soqol"}, "minutes": 30, "price": 40000}
    r = await client.post("/api/admin/services", json={**svc, "masterId": other}, headers=H, cookies=ck)
    assert r.status_code == 422 and r.json()["fields"] == {"masterId": "scope"}
    r = await client.post("/api/admin/services", json=svc, headers=H, cookies=ck)
    assert r.status_code == 201 and r.json()["masterId"] == own
    other_svc = (await session.execute(m.MasterService.__table__.select().where(
        m.MasterService.master_id == other).limit(1))).first().id
    r = await client.request("DELETE", f"/api/admin/services/{other_svc}", json={}, headers=H, cookies=ck)
    assert r.status_code == 404
    assert (await client.post("/api/admin/masters", json={"slug": "x", "name": "X"}, headers=H,
                              cookies=ck)).status_code == 403


async def test_inactive_hidden_from_public(client, session):
    _, ck = await staff_cookie(session, "owner")
    mid = await id_of(session, m.Master, "dawlet")
    assert (await client.request("DELETE", f"/api/admin/masters/{mid}", json={}, headers=H, cookies=ck)).status_code == 200
    _, data = await catalog(client)
    assert all(x["id"] != "dawlet" for x in data["masters"])


async def test_validation_messages(client, session):
    _, ck = await staff_cookie(session, "owner")
    cat = await id_of(session, m.Category, "shampun")
    r = await client.post("/api/admin/products", json={"slug": "Bad Slug", "categoryId": 999999, "price": -1,
                                                       "name": {"qq": "x" * 81}, "extra": 1}, headers=H, cookies=ck)
    assert r.status_code == 422
    assert r.json()["fields"] == {"slug": "slug", "categoryId": "not_found", "price": "range", "name": "length",
                                  "extra": "not_allowed"}
    r = await client.post("/api/admin/products", json={"slug": "carbon-shampoo", "categoryId": cat, "price": 1,
                                                       "name": NAME}, headers=H, cookies=ck)
    assert r.status_code == 409 and r.json() == {"error": "slug_taken"}
    work_cat = await id_of(session, m.Category, "fade")  # a work category cannot hold a product
    r = await client.post("/api/admin/products", json={"slug": "boshqa", "categoryId": work_cat, "price": 1,
                                                       "name": NAME}, headers=H, cookies=ck)
    assert r.json()["fields"] == {"categoryId": "not_found"}


async def test_category_in_use_cannot_be_hidden(client, session):
    _, ck = await staff_cookie(session, "manager")
    cat = await id_of(session, m.Category, "shampun")
    assert (await client.request("DELETE", f"/api/admin/categories/{cat}", json={}, headers=H, cookies=ck)).json() == {"error": "in_use"}
