import time

import pytest

from jaxa_api import db as db_module
from jaxa_api.db import make_engine
from tests_helpers import DEAD_ASYNC_URL


async def test_health_db_down_returns_503_quickly(plain_client):
    db_module.set_engine(make_engine(DEAD_ASYNC_URL))
    start = time.monotonic()
    r = await plain_client.get("/api/health")
    assert time.monotonic() - start < 3.5
    assert r.status_code == 503
    assert r.json() == {"ok": False, "db": "down"}
    assert "127.0.0.1" not in r.text


@pytest.mark.db
async def test_health_ok(db_url, plain_client):
    r = await plain_client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True and body["db"] == "ok" and body["version"]


async def test_unknown_route_is_json_error(plain_client):
    r = await plain_client.get("/api/nope")
    assert r.status_code == 404 and r.json() == {"error": "not_found"}


async def test_big_body_refused(plain_client):
    r = await plain_client.post("/api/catalog", content=b"x" * (64 * 1024 + 1))
    assert r.status_code == 413 and r.json() == {"error": "body_too_large"}


async def test_orders_accepts_10mb_body(plain_client):
    r = await plain_client.post("/api/orders", content=b"x" * (10 * 1024 * 1024),
                                headers={"content-type": "text/plain"})
    assert r.status_code != 413  # the body limit lets it through; the JSON guard answers instead


async def test_orders_refuses_over_12mb(plain_client):
    r = await plain_client.post("/api/orders", content=b"x" * (12 * 1024 * 1024 + 1))
    assert r.status_code == 413


async def test_other_routes_keep_64kb(plain_client):
    r = await plain_client.post("/api/course-applications", content=b"x" * (70 * 1024))
    assert r.status_code == 413
