"""Stage 7 staff management (owner only)."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, update

from jaxa_api import models as m
from admin_helpers import ORIGIN_HEADERS as H, customer_cookie, id_of, staff_cookie
from tests_helpers import use_env

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def deactivate_other_owners(session, keep: int) -> None:
    await session.execute(update(m.Staff).where(m.Staff.role == "owner", m.Staff.id != keep).values(active=False))


async def test_cannot_remove_last_owner(client, session):
    sid, ck = await staff_cookie(session, "owner")
    await deactivate_other_owners(session, sid)
    row = next(s for s in (await client.get("/api/admin/staff", cookies=ck)).json()["items"] if s["id"] == sid)
    assert (await client.request("DELETE", f"/api/admin/staff/{sid}", json={}, headers=H, cookies=ck)).json() == {"error": "last_owner"}
    r = await client.patch(f"/api/admin/staff/{sid}", json={"role": "manager", "updatedAt": row["updatedAt"]},
                           headers=H, cookies=ck)
    assert r.status_code == 409 and r.json() == {"error": "last_owner"}
    second, _ = await staff_cookie(session, "owner")
    assert (await client.request("DELETE", f"/api/admin/staff/{sid}", json={}, headers=H, cookies=ck)).status_code == 200
    assert (await client.get("/api/admin/staff", cookies=ck)).status_code == 403  # he removed himself
    assert second


async def test_candidates_masked_phone(client, session):
    _, ck = await staff_cookie(session, "owner")
    fresh, _ = await customer_cookie(session, name="Yangi Menejer", phone="+998907654321")
    old, _ = await customer_cookie(session, name="Eski Mijoz", phone="+998907650000")
    await session.execute(update(m.Customer).where(m.Customer.id == old).values(
        last_login_at=datetime.now(timezone.utc) - timedelta(days=8)))
    items = (await client.get("/api/admin/staff/candidates", cookies=ck)).json()["items"]
    found = next(c for c in items if c["customerId"] == fresh)
    assert found["phoneMasked"] == "+998 ** *** 43 21" and "phone" not in found
    assert all(c["customerId"] != old for c in items)


async def test_add_master_staff_and_reactivate(client, session):
    _, ck = await staff_cookie(session, "owner")
    cid, _ = await customer_cookie(session, name="Azamat Usta")
    azamat = await id_of(session, m.Master, "azamat")
    r = await client.post("/api/admin/staff", json={"customerId": cid, "role": "master"}, headers=H, cookies=ck)
    assert r.status_code == 422 and r.json()["fields"] == {"masterId": "required"}
    r = await client.post("/api/admin/staff", json={"customerId": cid, "role": "master", "masterId": azamat},
                          headers=H, cookies=ck)
    assert r.status_code == 201 and (r.json()["role"], r.json()["masterId"]) == ("master", azamat)
    again = await client.post("/api/admin/staff", json={"customerId": cid, "role": "manager"}, headers=H, cookies=ck)
    assert again.status_code == 409
    sid = r.json()["id"]
    assert (await client.request("DELETE", f"/api/admin/staff/{sid}", json={}, headers=H, cookies=ck)).json()["active"] is False
    back = await client.post("/api/admin/staff", json={"customerId": cid, "role": "manager"}, headers=H, cookies=ck)
    assert back.status_code == 201 and back.json()["id"] == sid and back.json()["masterId"] is None
    staff = (await session.execute(select(m.Staff).where(m.Staff.id == sid)
                                   .execution_options(populate_existing=True))).scalar_one()
    assert staff.active and staff.role == "manager"
