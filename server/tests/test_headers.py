import json
from pathlib import Path

import httpx
import pytest

from jaxa_api.config import get_settings
from jaxa_api.main import create_app
from jaxa_api.security import content_security_policy, security_headers

VERCEL_JSON = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design" / "vercel.json"


@pytest.fixture
async def site_client():
    app = create_app(get_settings().model_copy(update={"serve_static": True}))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_csp_and_security_headers_on_page_api_and_assets(site_client):
    page = await site_client.get("/")
    assert page.status_code == 200 and "<html" in page.text
    logo = await site_client.get("/assets/logo.png")
    assert logo.status_code == 200 and logo.headers["cache-control"] == "public, max-age=31536000, immutable"
    api = await site_client.get("/api/nothing-here")
    assert api.status_code == 404 and api.json() == {"error": "not_found"}
    assert api.headers["x-robots-tag"] == "noindex"
    for r in (page, logo, api):
        for key, value in security_headers().items():
            assert r.headers[key] == value, key
    assert "x-robots-tag" not in page.headers


async def test_missing_page_gets_404_page(site_client):
    r = await site_client.get("/no-such-page")
    assert r.status_code == 404 and "<html" in r.text


def test_vercel_sends_the_same_headers():
    """vercel.json is the live copy of the same rules: one source of truth, checked here."""
    rules = json.loads(VERCEL_JSON.read_text(encoding="utf-8"))["headers"]
    everywhere = next(r for r in rules if r["source"] == "/(.*)")
    got = {h["key"]: h["value"] for h in everywhere["headers"]}
    assert got == security_headers()
    assert "frame-ancestors 'none'" in content_security_policy()
