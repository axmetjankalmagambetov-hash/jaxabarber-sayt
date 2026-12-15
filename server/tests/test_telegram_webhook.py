"""POST /api/tg/webhook: secret header, bot off, size limit, handled once; handlers through the real route."""
import httpx
import pytest

from jaxa_api import db as db_module
from jaxa_api.config import load_settings
from jaxa_api.main import create_app
from jaxa_api.routes.tg_webhook import get_telegram
from tests_helpers import FakeTelegram

SECRET = "w" * 40
URL = "/api/tg/webhook"


def bot_settings(monkeypatch, token: str = "123:TEST"):
    monkeypatch.setenv("SALES_BOT_TOKEN", token) if token else monkeypatch.delenv("SALES_BOT_TOKEN", raising=False)
    monkeypatch.setenv("TG_WEBHOOK_SECRET", SECRET)
    monkeypatch.setenv("SALES_BOT_USERNAME", "jaxa_test_bot")
    monkeypatch.setenv("SITE_URL", "https://jaxabarber.vercel.app")
    return load_settings(_env_file=None)


def make_client(settings, tg: FakeTelegram, session=None) -> httpx.AsyncClient:
    app = create_app(settings)
    app.dependency_overrides[get_telegram] = lambda: tg
    if session is not None:
        async def same_session():
            yield session
        app.dependency_overrides[db_module.get_session] = same_session
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def hdr(secret: str = SECRET) -> dict:
    return {"X-Telegram-Bot-Api-Secret-Token": secret}


def message(update_id: int, tg_id: int, text: str, lang: str = "uz") -> dict:
    return {"update_id": update_id, "message": {
        "message_id": 1, "chat": {"id": tg_id, "type": "private"},
        "from": {"id": tg_id, "first_name": "Test", "language_code": lang}, "text": text}}


def press(update_id: int, tg_id: int, data: str, message_id: int = 50) -> dict:
    return {"update_id": update_id, "callback_query": {
        "id": f"cb{update_id}", "from": {"id": tg_id, "first_name": "Test"}, "data": data,
        "message": {"message_id": message_id, "chat": {"id": tg_id, "type": "private"}}}}


async def test_webhook_rejects_wrong_secret(monkeypatch):
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg) as c:
        assert (await c.post(URL, json=message(1, 5, "/start"), headers=hdr("x" * 40))).status_code == 403
        assert (await c.post(URL, json=message(1, 5, "/start"))).status_code == 403
        assert (await c.post(URL, json=message(1, 5, "/start"), headers=hdr(SECRET[:-1]))).status_code == 403
    assert tg.sent == []


async def test_webhook_off_without_token(monkeypatch):
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch, token=""), tg) as c:
        r = await c.post(URL, json=message(1, 5, "/start"), headers=hdr())
    assert r.status_code == 404 and tg.sent == []


async def test_body_too_big(monkeypatch):
    tg = FakeTelegram()
    big = message(1, 5, "x" * (70 * 1024))
    async with make_client(bot_settings(monkeypatch), tg) as c:
        r = await c.post(URL, json=big, headers=hdr())
    assert r.status_code == 413 and tg.sent == []


# --------------------------------------------------------------------------- DB

@pytest.mark.db
async def test_duplicate_update_handled_once(monkeypatch, session):
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        for _ in range(3):
            r = await c.post(URL, json=message(900001, 6001, "/start"), headers=hdr())
            assert r.status_code == 200
    assert len(tg.sent) == 1


@pytest.mark.db
async def test_junk_update_is_200(monkeypatch, session):
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        r = await c.post(URL, content=b"not json", headers={**hdr(), "Content-Type": "application/json"})
        assert r.status_code == 200
        r = await c.post(URL, json={"update_id": "x"}, headers=hdr())
        assert r.status_code == 200
    assert tg.sent == []


@pytest.mark.db
async def test_unknown_command_from_customer_gets_greeting(monkeypatch, session):
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await c.post(URL, json=message(900010, 6002, "/buyurtmalar", lang="ru"), headers=hdr())
    chat, text, keyboard = tg.sent[0]
    assert chat == 6002 and "Jaxa Barber" in text and "JB-" not in text
    assert keyboard == [[{"text": "🛍 Открыть магазин", "url": "https://jaxabarber.vercel.app"}]]


@pytest.mark.db
async def test_group_chats_ignored(monkeypatch, session):
    tg = FakeTelegram()
    update = message(900011, 6003, "/start")
    update["message"]["chat"]["type"] = "group"
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await c.post(URL, json=update, headers=hdr())
    assert tg.sent == []
