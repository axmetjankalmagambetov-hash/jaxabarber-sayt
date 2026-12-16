"""POST /api/events (stage 6A): anonymous page views and booking clicks; no IP, no user id."""
import pytest
from sqlalchemy import func, select

from jaxa_api import models as m
from test_orders import HEADERS

pytestmark = pytest.mark.db


async def test_event_stored_without_personal_data(client, session):
    r = await client.post("/api/events", json={"kind": "booking_click", "masterSlug": "jaxa", "lang": "qq",
                                               "path": "/#masters"}, headers=HEADERS)
    assert r.status_code == 204
    row = (await session.execute(select(m.Event))).scalars().all()[-1]
    assert row.kind == "booking_click" and row.master_id is not None and row.lang == "qq" and row.path == "/#masters"


async def test_unknown_kind_422(client):
    assert (await client.post("/api/events", json={"kind": "hack"}, headers=HEADERS)).status_code == 422


async def test_unknown_slug_ignored(client, session):
    r = await client.post("/api/events", json={"kind": "page_view", "productSlug": "no-such", "lang": "xx",
                                               "path": "x" * 500}, headers=HEADERS)
    assert r.status_code == 204
    row = (await session.execute(select(m.Event).order_by(m.Event.id.desc()).limit(1))).scalar_one()
    assert row.product_id is None and row.lang is None and len(row.path) <= 200


async def test_events_rate_limited(client, session):
    codes = [(await client.post("/api/events", json={"kind": "page_view"}, headers=HEADERS)).status_code
             for _ in range(61)]
    assert codes.count(204) == 60 and codes[-1] == 429
