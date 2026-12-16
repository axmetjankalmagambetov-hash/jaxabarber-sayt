"""The sales bot's side of login (stage 6A): /start login_<token>, own contact only, /kod. DB tests run on CI."""
import re

import pytest
from sqlalchemy import insert, select

from jaxa_api import models as m
from jaxa_api.services import auth
from test_telegram_webhook import bot_settings, hdr, make_client, message
from tests_helpers import FakeTelegram, use_env

pytestmark = pytest.mark.db
URL = "/api/tg/webhook"
TG = 77001


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


def contact(update_id: int, tg_id: int, owner_id: int, phone: str = "998901112233") -> dict:
    upd = message(update_id, tg_id, "")
    del upd["message"]["text"]
    upd["message"]["contact"] = {"phone_number": phone, "first_name": "Aziz", "user_id": owner_id}
    return upd


async def run(monkeypatch, session, *updates):
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        for upd in updates:
            assert (await c.post(URL, json=upd, headers=hdr())).status_code == 200
    return tg


async def test_login_link_known_customer_confirms(monkeypatch, session):
    await session.execute(insert(m.Customer).values(tg_id=TG, name="Aziz", phone="+998901112233"))
    token = await auth.start_login(session, "browser-1")
    tg = await run(monkeypatch, session, message(1, TG, f"/start login_{token}"))
    assert await auth.login_status(session, "browser-1") == ("confirmed", (await session.execute(
        select(m.Customer.id).where(m.Customer.tg_id == TG))).scalar_one())
    assert "✅" in tg.sent[-1][1]


async def test_login_link_new_customer_asks_contact_then_confirms(monkeypatch, session):
    token = await auth.start_login(session, "browser-2")
    tg = await run(monkeypatch, session, message(1, TG, f"/start login_{token}"))
    markup = tg.sent[-1][2]
    assert markup["keyboard"][0][0]["request_contact"] is True and markup["one_time_keyboard"] is True
    assert (await auth.login_status(session, "browser-2"))[0] == "pending"
    tg = await run(monkeypatch, session, contact(2, TG, TG))
    state, cid = await auth.login_status(session, "browser-2")
    assert state == "confirmed"
    row = (await session.execute(select(m.Customer).where(m.Customer.id == cid))).scalar_one()
    assert row.tg_id == TG and row.phone == "+998901112233"
    assert tg.sent[-1][2] == {"remove_keyboard": True}


async def test_foreign_contact_rejected(monkeypatch, session):
    token = await auth.start_login(session, "browser-3")
    await run(monkeypatch, session, message(1, TG, f"/start login_{token}"))
    tg = await run(monkeypatch, session, contact(2, TG, TG + 1))
    assert (await auth.login_status(session, "browser-3"))[0] == "pending"
    assert (await session.execute(select(m.Customer.phone).where(m.Customer.tg_id == TG))).scalar_one_or_none() is None
    assert len(tg.sent) == 1


async def test_bad_login_token(monkeypatch, session):
    tg = await run(monkeypatch, session, message(1, TG, "/start login_" + "0" * 32))
    assert "⚠️" in tg.sent[-1][1]


async def test_kod_sends_a_working_code(monkeypatch, session):
    await session.execute(insert(m.Customer).values(tg_id=TG, name="Aziz", phone="+998901112233"))
    tg = await run(monkeypatch, session, message(1, TG, "/kod"))
    code = re.search(r"\b(\d{6})\b", tg.sent[-1][1]).group(1)
    assert await auth.use_code(session, code) is not None


async def test_kod_without_phone_asks_contact_then_sends_code(monkeypatch, session):
    tg = await run(monkeypatch, session, message(1, TG, "/kod"))
    assert tg.sent[-1][2]["keyboard"][0][0]["request_contact"] is True
    tg = await run(monkeypatch, session, contact(2, TG, TG))
    code = re.search(r"\b(\d{6})\b", tg.sent[-1][1]).group(1)
    assert await auth.use_code(session, code) is not None
