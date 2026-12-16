"""Stage 7 review moderation: reply and hide; nobody edits a customer's text or rating; masters see their own."""
import pytest
from sqlalchemy import insert, select

from jaxa_api import models as m
from admin_helpers import ORIGIN_HEADERS as H, customer_cookie, id_of, staff_cookie
from tests_helpers import use_env

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def review(session, master_slug: str, text: str = "Juda yaxshi") -> int:
    cid, _ = await customer_cookie(session, name="Sharh Muallifi")
    mid = await id_of(session, m.Master, master_slug)
    return (await session.execute(insert(m.Review).values(customer_id=cid, target_kind="master", master_id=mid,
                                                          rating=5, text=text).returning(m.Review.id))).scalar_one()


async def test_reply_and_hide(client, session):
    rid = await review(session, "azamat")
    sid, ck = await staff_cookie(session, "manager")
    r = await client.post(f"/api/admin/reviews/{rid}/reply", json={"text": "  Rahmat!  "}, headers=H, cookies=ck)
    assert r.status_code == 200 and r.json()["reply"] == "Rahmat!"
    row = (await session.execute(select(m.Review).where(m.Review.id == rid)
                                 .execution_options(populate_existing=True))).scalar_one()
    assert row.replied_by == sid
    r = await client.post(f"/api/admin/reviews/{rid}/hide", json={"hidden": True}, headers=H, cookies=ck)
    assert r.json()["hidden"] is True
    public = (await client.get("/api/reviews?target=master&slug=azamat")).json()["reviews"]
    assert all(x["id"] != rid for x in public)
    assert (await client.post(f"/api/admin/reviews/{rid}/reply", json={"text": "x" * 601}, headers=H,
                              cookies=ck)).json()["fields"] == {"text": "length"}


async def test_review_text_not_editable(client, session):
    rid = await review(session, "azamat", text="Asl matn")
    _, ck = await staff_cookie(session, "owner")
    for path in (f"/api/admin/reviews/{rid}", f"/api/admin/reviews/{rid}/text"):
        r = await client.patch(path, json={"text": "Boshqa", "rating": 1}, headers=H, cookies=ck)
        assert r.status_code in (404, 405)
    await client.post(f"/api/admin/reviews/{rid}/reply", json={"text": "Javob", "rating": 1}, headers=H, cookies=ck)
    row = (await session.execute(select(m.Review).where(m.Review.id == rid)
                                 .execution_options(populate_existing=True))).scalar_one()
    assert (row.text, row.rating) == ("Asl matn", 5)


async def test_master_sees_and_answers_own_reviews_only(client, session):
    own, other = await review(session, "azamat"), await review(session, "dawlet")
    _, ck = await staff_cookie(session, "master", "azamat")
    ids = [x["id"] for x in (await client.get("/api/admin/reviews", cookies=ck)).json()["items"]]
    assert own in ids and other not in ids
    assert (await client.post(f"/api/admin/reviews/{other}/hide", json={"hidden": True}, headers=H,
                              cookies=ck)).status_code == 404
    assert (await client.post(f"/api/admin/reviews/{own}/reply", json={"text": "Rahmat"}, headers=H,
                              cookies=ck)).status_code == 200
