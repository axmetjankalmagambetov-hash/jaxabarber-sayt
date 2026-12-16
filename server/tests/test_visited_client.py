"""The site's side of the bot's /site/visited (bot docs/11-SITE-BRIDGE.md §2 + §3)."""
import hashlib
import hmac
import json
from types import SimpleNamespace

import httpx
import pytest

from jaxa_api.services import visited as v

SECRET = "s" * 48


@pytest.fixture(autouse=True)
def bot_settings(monkeypatch):
    v.clear_cache()
    conf = SimpleNamespace(bot_api_url="https://bot.example/", bot_shared_secret=SECRET, app_env="test")
    monkeypatch.setattr(v, "get_settings", lambda: conf)
    return conf


def _client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_signature_matches_bot_contract():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["raw"] = request.content
        seen["sig"] = request.headers["X-Signature"]
        return httpx.Response(200, json={"visited": True})

    assert await v.visited(42, "master-azamat", http=_client(handler), clock=lambda: 1_800_000_000.7) is True
    assert seen["url"] == "https://bot.example/site/visited"
    assert seen["sig"] == hmac.new(SECRET.encode(), seen["raw"], hashlib.sha256).hexdigest()
    data = json.loads(seen["raw"])
    assert data["aud"] == "bot" and data["path"] == "/site/visited" and data["ts"] == 1_800_000_000
    assert data["tgId"] == 42 and data["slug"] == "master-azamat"
    assert len(data["nonce"]) == 32 and int(data["nonce"], 16) >= 0


async def test_bot_down_means_not_eligible():
    def boom(request):
        raise httpx.ConnectTimeout("down")

    assert await v.visited(42, "master-azamat", http=_client(boom)) is None


@pytest.mark.parametrize("status,payload", [(403, {"error": "auth"}), (200, {"visited": "yes"}), (200, [])])
async def test_odd_answers_are_none(status, payload):
    assert await v.visited(42, "x", http=_client(lambda r: httpx.Response(status, json=payload))) is None


async def test_no_secret_no_call(bot_settings):
    bot_settings.bot_shared_secret = "short"
    calls = []
    assert await v.visited(42, "x", http=_client(lambda r: calls.append(r) or httpx.Response(200, json={"visited": True}))) is None
    assert calls == []


async def test_answer_cached_10_min():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"visited": False})

    now = [1000.0]
    for _ in range(3):
        assert await v.visited(7, "a", http=_client(handler), clock=lambda: now[0]) is False
    assert len(calls) == 1
    now[0] += 601
    await v.visited(7, "a", http=_client(handler), clock=lambda: now[0])
    assert len(calls) == 2
