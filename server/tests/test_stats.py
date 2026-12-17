"""Stage 7 part B: statistics. Orders are written straight into the tables with fixed times around a Tashkent
midnight (UTC+5), so the day / week / month numbers can be checked exactly."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import insert, update

from jaxa_api import models as m
from jaxa_api.services import stats
from admin_helpers import id_of, staff_cookie
from tests_helpers import use_env

pytestmark = pytest.mark.db
UTC = timezone.utc
# Thursday 2026-12-17, 00:30 in Tashkent
NOW = datetime(2026, 12, 16, 19, 30, tzinfo=UTC)


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


async def order(session, at, status, total, lines=()):
    oid = (await session.execute(insert(m.Order).values(
        status=status, delivery_method="pickup", subtotal=total, total=total, created_at=at,
        updated_at=at).returning(m.Order.id))).scalar_one()
    for slug, qty in lines:
        pid = await id_of(session, m.Product, slug)
        await session.execute(insert(m.OrderItem).values(
            order_id=oid, kind="product", product_id=pid, title={"qq": slug}, unit_price=1000, qty=qty,
            line_total=1000 * qty))
    return oid


@pytest.fixture
async def data(session):
    t = lambda y, mo, d, h, mi=0: datetime(y, mo, d, h, mi, tzinfo=UTC)  # noqa: E731
    # today in Tashkent (after 00:00 local = 19:00 UTC the day before)
    await order(session, t(2026, 12, 16, 19, 10), "delivered", 100_000, [("carbon-shampoo", 3)])
    await order(session, t(2026, 12, 16, 19, 20), "new", 50_000, [("matte-clay-pomade", 1)])
    # yesterday 23:50 Tashkent: same week and month, not today
    await order(session, t(2026, 12, 16, 18, 50), "delivered", 40_000, [("matte-clay-pomade", 5)])
    await order(session, t(2026, 12, 16, 18, 55), "cancelled", 70_000, [("carbon-shampoo", 9)])
    # Sunday 13th: this month, last week
    await order(session, t(2026, 12, 13, 8), "delivered", 30_000)
    # November: outside everything
    await order(session, t(2026, 11, 30, 10), "delivered", 999_000)
    await session.execute(insert(m.Event), [
        {"kind": "page_view", "master_id": None, "created_at": t(2026, 12, 16, 19, 5)},
        {"kind": "page_view", "master_id": None, "created_at": t(2026, 12, 16, 18, 0)},
        {"kind": "booking_click", "master_id": await id_of(session, m.Master, "azamat"),
         "created_at": t(2026, 12, 16, 19, 6)},
        {"kind": "booking_click", "master_id": None, "created_at": t(2026, 12, 16, 19, 7)},
    ])
    await session.flush()


async def test_day(session, data):
    s = await stats.compute(session, "day", NOW)
    assert (s["from"], s["to"]) == ("2026-12-17", "2026-12-17")
    assert s["revenue"] == 100_000 and s["averageOrder"] == 100_000
    assert s["orders"]["delivered"] == 1 and s["orders"]["new"] == 1 and s["orders"]["total"] == 2
    assert len(s["series"]) == 24 and s["series"][0] == {"label": "00", "revenue": 100_000}
    assert [p["qty"] for p in s["topProducts"]] == [3, 1]
    assert s["pageViews"] == 1
    assert sorted(c["count"] for c in s["bookingClicks"]) == [1, 1]
    assert any(c["master"] is None for c in s["bookingClicks"])


async def test_week_and_month(session, data):
    w = await stats.compute(session, "week", NOW)
    assert (w["from"], w["to"]) == ("2026-12-14", "2026-12-20")
    assert w["revenue"] == 140_000 and w["averageOrder"] == 70_000 and w["orders"]["cancelled"] == 1
    assert {"label": "2026-12-16", "revenue": 40_000} in w["series"] and len(w["series"]) == 7
    # cancelled lines are not "sold": pomade 1 + 5 = 6 beats shampoo 3
    assert w["topProducts"][0] == {"title": {"qq": "matte-clay-pomade"}, "qty": 6}
    mo = await stats.compute(session, "month", NOW)
    assert mo["revenue"] == 170_000 and mo["orders"]["total"] == 5 and len(mo["series"]) == 31
    assert mo["pageViews"] == 2


async def test_low_stock_uses_the_setting(session):
    await session.execute(update(m.Product).where(m.Product.slug == "carbon-shampoo").values(stock_count=2))
    s = await stats.compute(session, "day", NOW)  # no setting stored yet: default 3
    assert s["lowStockThreshold"] == 3 and any(r["stock"] == 2 for r in s["lowStock"])
    await session.execute(insert(m.Setting).values(key="low_stock_threshold", value=1))
    s = await stats.compute(session, "day", NOW)
    assert s["lowStockThreshold"] == 1 and all(r["stock"] <= 1 for r in s["lowStock"])


async def test_endpoint_and_range_check(client, session):
    _, ck = await staff_cookie(session, "manager")
    r = await client.get("/api/admin/stats?range=week", cookies=ck)
    assert r.status_code == 200 and r.json()["range"] == "week"
    assert "phone" not in r.text  # aggregates only, no personal data
    bad = await client.get("/api/admin/stats?range=year", cookies=ck)
    assert bad.status_code == 422 and bad.json()["fields"] == {"range": "format"}
