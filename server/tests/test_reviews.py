"""Product reviews (stage 6A): only a customer with a delivered order of the product (directly or inside a bundle),
one per product, short public names. Master reviews (stage 6B): only when the Navbat bot says the customer visited.
DB tests on CI."""
import pytest
from sqlalchemy import insert, select, update

from jaxa_api import models as m
from jaxa_api.routes import reviews as reviews_route
from test_me import login
from test_orders import HEADERS, order_body, post
from tests_helpers import use_env

pytestmark = pytest.mark.db
SLUG = "carbon-shampoo"


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def delivered(client, session, cookies, items=None):
    body = order_body(items=items) if items else order_body()
    number = (await post(client, body, cookies=cookies)).json()["number"]
    await session.execute(update(m.Order).where(m.Order.number == number).values(status="delivered"))


def review(rating=5, text="Jaqsı shampun", slug=SLUG, target="product"):
    return {"target": target, "slug": slug, "rating": rating, "text": text}


async def test_list_empty_and_shape(client):
    body = (await client.get(f"/api/reviews?target=product&slug={SLUG}")).json()
    assert body == {"reviews": [], "count": 0, "average": None}


async def test_can_review_only_after_delivery(client, session):
    _, ck = await login(session, 9301)
    mine = (await client.get(f"/api/reviews?target=product&slug={SLUG}", cookies=ck)).json()["mine"]
    assert mine == {"canReview": False, "reviewed": False}
    assert (await client.post("/api/reviews", json=review(), headers=HEADERS, cookies=ck)).status_code == 403
    await delivered(client, session, ck)
    assert (await client.get(f"/api/reviews?target=product&slug={SLUG}", cookies=ck)).json()["mine"]["canReview"]
    r = await client.post("/api/reviews", json=review(), headers=HEADERS, cookies=ck)
    assert r.status_code == 201
    body = (await client.get(f"/api/reviews?target=product&slug={SLUG}", cookies=ck)).json()
    assert body["count"] == 1 and body["average"] == 5.0 and body["mine"] == {"canReview": False, "reviewed": True}
    one = body["reviews"][0]
    assert one["name"] == "Aziz V." and one["rating"] == 5 and one["text"] == "Jaqsı shampun" and one["reply"] is None
    assert "phone" not in one and "customerId" not in one


async def test_not_delivered_order_is_not_enough(client, session):
    _, ck = await login(session, 9302)
    await post(client, order_body(), cookies=ck)
    assert (await client.post("/api/reviews", json=review(), headers=HEADERS, cookies=ck)).status_code == 403


async def test_bundle_counts_for_its_products(client, session):
    _, ck = await login(session, 9303)
    bundle = (await session.execute(select(m.Bundle).where(m.Bundle.slug == "bundle-fade-styling"))).scalar_one()
    pslug = (await session.execute(select(m.Product.slug).join(m.BundleItem, m.BundleItem.product_id == m.Product.id)
                                   .where(m.BundleItem.bundle_id == bundle.id).limit(1))).scalar_one()
    await delivered(client, session, ck, items=[{"kind": "bundle", "id": bundle.slug, "qty": 1}])
    r = await client.post("/api/reviews", json=review(slug=pslug), headers=HEADERS, cookies=ck)
    assert r.status_code == 201


async def test_second_review_409(client, session):
    _, ck = await login(session, 9304)
    await delivered(client, session, ck)
    assert (await client.post("/api/reviews", json=review(), headers=HEADERS, cookies=ck)).status_code == 201
    assert (await client.post("/api/reviews", json=review(rating=1), headers=HEADERS, cookies=ck)).status_code == 409


async def test_validation_and_login(client, session):
    assert (await client.post("/api/reviews", json=review(), headers=HEADERS)).status_code == 401
    _, ck = await login(session, 9305)
    await delivered(client, session, ck)
    for bad in (review(rating=0), review(rating=6), review(rating=True), review(rating="5"), review(text="x" * 1001),
                review(target="x"), review(target="master", slug="no-such"), review(slug="no-such")):
        r = await client.post("/api/reviews", json=bad, headers=HEADERS, cookies=ck)
        assert r.status_code in (404, 422), bad
    assert (await client.post("/api/reviews", json=review(text=""), headers=HEADERS, cookies=ck)).status_code == 201


async def test_hidden_reviews_not_listed(client, session):
    _, ck = await login(session, 9306)
    await delivered(client, session, ck)
    await client.post("/api/reviews", json=review(), headers=HEADERS, cookies=ck)
    await session.execute(update(m.Review).values(hidden=True))
    body = (await client.get(f"/api/reviews?target=product&slug={SLUG}")).json()
    assert body["reviews"] == [] and body["count"] == 0


async def test_bad_query_422(client):
    assert (await client.get("/api/reviews?target=x&slug=a")).status_code == 422
    assert (await client.get("/api/reviews?target=product&slug=no-such")).status_code == 404


@pytest.fixture
def bot(monkeypatch):
    """A stand-in for the Navbat bot's /site/visited: answer = True | False | None (bot down)."""
    state = {"answer": True, "calls": []}

    async def fake(tg_id, slug):
        state["calls"].append((tg_id, slug))
        return state["answer"]

    monkeypatch.setattr(reviews_route, "visited", fake)
    return state


def master_review(slug="azamat", rating=5):
    return review(target="master", slug=slug, rating=rating, text="Jaqsı usta")


async def test_master_review_uses_bot_visited(client, session, bot):
    _, ck = await login(session, 9401)
    mine = (await client.get("/api/reviews?target=master&slug=azamat", cookies=ck)).json()["mine"]
    assert mine == {"canReview": True, "reviewed": False, "checkFailed": False}
    assert bot["calls"] == [(9401, "master-azamat")]  # the logged-in customer's own Telegram id, the bot slug
    assert (await client.post("/api/reviews", json=master_review(), headers=HEADERS, cookies=ck)).status_code == 201
    body = (await client.get("/api/reviews?target=master&slug=azamat", cookies=ck)).json()
    assert body["count"] == 1 and body["mine"] == {"canReview": False, "reviewed": True}
    assert (await client.post("/api/reviews", json=master_review(rating=1), headers=HEADERS, cookies=ck)).status_code == 409
    other = (await client.get("/api/reviews?target=product&slug=" + SLUG)).json()
    assert other["count"] == 0  # a master review never shows under a product


async def test_master_not_visited_403(client, session, bot):
    bot["answer"] = False
    _, ck = await login(session, 9402)
    assert (await client.get("/api/reviews?target=master&slug=azamat", cookies=ck)).json()["mine"]["canReview"] is False
    assert (await client.post("/api/reviews", json=master_review(), headers=HEADERS, cookies=ck)).status_code == 403


async def test_master_bot_down_503(client, session, bot):
    bot["answer"] = None
    _, ck = await login(session, 9403)
    mine = (await client.get("/api/reviews?target=master&slug=azamat", cookies=ck)).json()["mine"]
    assert mine["canReview"] is False and mine["checkFailed"] is True
    r = await client.post("/api/reviews", json=master_review(), headers=HEADERS, cookies=ck)
    assert r.status_code == 503 and r.json() == {"error": "bot_unavailable"}


async def test_unconnected_master_cannot_be_reviewed(client, session, bot):
    _, ck = await login(session, 9404)
    mine = (await client.get("/api/reviews?target=master&slug=jaxa", cookies=ck)).json()["mine"]
    assert mine["canReview"] is False and mine["checkFailed"] is False
    assert (await client.post("/api/reviews", json=master_review(slug="jaxa"), headers=HEADERS, cookies=ck)).status_code == 403
    assert bot["calls"] == []


async def test_master_list_public_without_bot_call(client, bot):
    body = (await client.get("/api/reviews?target=master&slug=azamat")).json()
    assert body == {"reviews": [], "count": 0, "average": None}
    assert bot["calls"] == []
