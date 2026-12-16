"""POST guard (JSON + same Origin) and GET /api/site-config."""
import httpx
import pytest
from fastapi import Depends, FastAPI

from jaxa_api import db as db_module
from jaxa_api.config import Settings
from jaxa_api.db import make_engine
from jaxa_api.routes import guard
from tests_helpers import DEAD_ASYNC_URL

DB = "postgresql://nobody:x@127.0.0.1:1/none"
SITE = "https://jaxabarber.vercel.app"


def settings(app_env="test", site_url=SITE) -> Settings:
    return Settings(_env_file=None, app_env=app_env, database_url=DB, site_url=site_url)


@pytest.mark.parametrize("origin, app_env, site, ok", [
    (SITE, "production", SITE, True),
    (SITE, "test", SITE + "/", True),
    ("https://evil.example", "production", SITE, False),
    ("https://jaxabarber.vercel.app.evil.example", "test", SITE, False),
    ("", "test", SITE, False),
    ("null", "test", "", False),
    ("http://127.0.0.1:8040", "test", "", True),
    ("http://localhost:8020", "local", SITE, True),
    ("http://127.0.0.1:8040", "test", SITE, False),
    ("http://127.0.0.1:8040", "production", "", False),
    ("http://127.0.0.1.evil.example", "test", "", False),
])
def test_origin_allowed(origin, app_env, site, ok):
    assert guard.origin_allowed(origin, settings(app_env, site)) is ok


@pytest.fixture
async def guarded(monkeypatch):
    monkeypatch.setattr(guard, "get_settings", lambda: settings())
    app = FastAPI()

    @app.post("/x", dependencies=[Depends(guard.same_origin_json)])
    async def x() -> dict:
        return {"ok": True}

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_form_encoded_body_refused(guarded):
    r = await guarded.post("/x", data={"a": "1"}, headers={"Origin": SITE})
    assert r.status_code == 415


async def test_bad_origin_refused(guarded):
    r = await guarded.post("/x", json={}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    r = await guarded.post("/x", json={})
    assert r.status_code == 403


async def test_good_request_passes(guarded):
    r = await guarded.post("/x", json={}, headers={"Origin": SITE, "Content-Type": "application/json; charset=utf-8"})
    assert r.status_code == 200


async def test_site_config_db_down(plain_client):
    db_module.set_engine(make_engine(DEAD_ASYNC_URL))
    r = await plain_client.get("/api/site-config")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert r.json() == {
        "testMode": True, "deliveryFee": None, "freeDeliveryThreshold": None, "deliveryEnabled": True,
        "legal": {"businessName": None, "ownerForm": None, "address": None, "taxId": None, "phone": None},
        "card": None,
    }


@pytest.mark.db
async def test_site_config_from_settings(db_url, plain_client):
    body = (await plain_client.get("/api/site-config")).json()
    assert body["deliveryFee"] is None and body["freeDeliveryThreshold"] == 200000
    assert set(body["legal"]) == {"businessName", "ownerForm", "address", "taxId", "phone"}
