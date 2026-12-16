"""Login through the sales bot (stage 6A): link bound to the browser, 6-digit codes, sessions. DB tests run on CI."""
import re
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import insert, select, update

from jaxa_api import models as m
from jaxa_api.config import load_settings
from jaxa_api.services import auth

pytestmark = pytest.mark.db

H = {"Origin": "http://127.0.0.1:8040"}


@pytest.fixture(autouse=True)
def bot_name(monkeypatch):
    from tests_helpers import use_env
    done = use_env(monkeypatch, SALES_BOT_USERNAME="jaxa_test_bot", SESSION_SECRET="s" * 40)
    yield
    done()


async def new_customer(session, tg_id: int = 9100, phone: str = "+998901112233") -> int:
    return (await session.execute(insert(m.Customer).values(tg_id=tg_id, name="Aziz Valiyev", phone=phone)
                                  .returning(m.Customer.id))).scalar_one()


async def start(client):
    r = await client.post("/api/auth/login/start", json={}, headers=H)
    assert r.status_code == 200, r.text
    token = r.json()["deepLink"].split("start=login_")[1]
    return token, r.cookies.get("jb_login"), r


async def test_start_sets_cookie_and_link(client):
    token, browser, r = await start(client)
    assert re.fullmatch(r"[0-9a-f]{32}", token) and browser
    assert r.json()["deepLink"].startswith("https://t.me/jaxa_test_bot?start=login_") and r.json()["expiresIn"] == 600
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie


async def test_confirm_then_status_creates_session(client, session):
    token, browser, _ = await start(client)
    assert (await client.get("/api/auth/login/status", cookies={"jb_login": browser})).json()["state"] == "pending"
    cid = await new_customer(session)
    assert await auth.confirm_login(session, token, cid)
    r = await client.get("/api/auth/login/status", cookies={"jb_login": browser})
    assert r.json()["state"] == "confirmed"
    sid = r.cookies.get("jb_session")
    assert sid and (await auth.customer_from_session(session, sid)).id == cid
    stored = (await session.execute(select(m.Session.token_hash))).scalars().all()
    assert sid not in stored and auth.hash_token(sid) in stored


async def test_status_from_other_browser_does_not_log_in(client, session):
    token, _, _ = await start(client)
    await auth.confirm_login(session, token, await new_customer(session))
    client.cookies.clear()  # another browser: not the cookie jar that asked for the link
    for cookies in ({}, {"jb_login": "someone-else"}):
        r = await client.get("/api/auth/login/status", cookies=cookies)
        assert r.json()["state"] != "confirmed" and "jb_session" not in r.cookies


async def test_token_single_use(client, session):
    token, browser, _ = await start(client)
    cid = await new_customer(session)
    assert await auth.confirm_login(session, token, cid)
    assert not await auth.confirm_login(session, token, cid)
    await client.get("/api/auth/login/status", cookies={"jb_login": browser})
    again = await client.get("/api/auth/login/status", cookies={"jb_login": browser})
    assert again.json()["state"] == "expired" and "jb_session" not in again.cookies


async def test_expired_token(client, session):
    token, browser, _ = await start(client)
    await session.execute(update(m.LoginRequest).values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
    await session.commit()  # confirm_login rolls back on failure: keep the change
    assert not await auth.confirm_login(session, token, await new_customer(session))
    assert (await client.get("/api/auth/login/status", cookies={"jb_login": browser})).json()["state"] == "expired"


async def test_code_login_ok(client, session):
    cid = await new_customer(session)
    code = await auth.issue_code(session, cid)
    assert re.fullmatch(r"\d{6}", code)
    r = await client.post("/api/auth/code", json={"code": code}, headers=H)
    assert r.status_code == 200 and (await auth.customer_from_session(session, r.cookies["jb_session"])).id == cid
    assert (await client.post("/api/auth/code", json={"code": code}, headers=H)).status_code == 400  # single use


async def test_new_code_cancels_the_old_one(client, session):
    cid = await new_customer(session)
    old = await auth.issue_code(session, cid)
    new = await auth.issue_code(session, cid)
    if old != new:
        assert (await client.post("/api/auth/code", json={"code": old}, headers=H)).status_code == 400
    assert (await client.post("/api/auth/code", json={"code": new}, headers=H)).status_code == 200


async def test_code_5_wrong_then_locked_15_min(client, session):
    cid = await new_customer(session)
    code = await auth.issue_code(session, cid)
    wrong = "000000" if code != "000000" else "111111"
    left = []
    for _ in range(5):
        r = await client.post("/api/auth/code", json={"code": wrong}, headers=H)
        assert r.status_code == 400
        left.append(r.json()["triesLeft"])
    assert left == [4, 3, 2, 1, 0]
    r = await client.post("/api/auth/code", json={"code": code}, headers=H)
    assert r.status_code == 423 and "jb_session" not in r.cookies


async def test_code_expired(client, session):
    cid = await new_customer(session)
    code = await auth.issue_code(session, cid)
    await session.execute(update(m.LoginCode).values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
    assert (await client.post("/api/auth/code", json={"code": code}, headers=H)).status_code == 400


async def test_logout_revokes(client, session):
    cid = await new_customer(session)
    sid = await auth.create_session(session, cid)
    r = await client.post("/api/auth/logout", json={}, headers=H, cookies={"jb_session": sid})
    assert r.status_code == 200 and await auth.customer_from_session(session, sid) is None


async def test_bad_code_format_is_400(client):
    for body in ({"code": "12345"}, {"code": "abcdef"}, {"code": 123456}, {}):
        assert (await client.post("/api/auth/code", json=body, headers=H)).status_code == 400
