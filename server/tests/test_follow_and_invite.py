"""Customer follow link and staff invites through the webhook (DB tests: GitHub Actions)."""
import re
import secrets
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import insert, select

from jaxa_api import models as m
from jaxa_api.services.bot_handlers import token_hash
from test_sales_notify import add_staff
from test_status_buttons import new_order
from test_telegram_webhook import URL, bot_settings, hdr, make_client, message, press
from tests_helpers import FakeTelegram

pytestmark = pytest.mark.db
_uid = iter(range(950000, 960000))


async def follow_token(session, order_id: int) -> str:
    token = secrets.token_urlsafe(24)
    await session.execute(insert(m.OrderFollow).values(order_id=order_id, token_hash=token_hash(token)))
    await session.flush()
    return token


async def send(c, update):
    r = await c.post(URL, json=update, headers=hdr())
    assert r.status_code == 200


async def test_follow_link_links_customer(monkeypatch, client, session):
    oid = await new_order(client, session)
    token = await follow_token(session, oid)
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await send(c, message(next(_uid), 6101, f"/start o_{token}"))
    order = await session.get(m.Order, oid, populate_existing=True)
    customer = (await session.execute(select(m.Customer).where(m.Customer.tg_id == 6101))).scalar_one()
    assert order.customer_id == customer.id
    chat, text, _ = tg.sent[0]
    assert chat == 6101 and order.number in text and "🔔" in text
    assert "Ali" not in text and "+998" not in text  # no contact data back


async def test_follow_token_wrong_or_reused(monkeypatch, client, session):
    oid = await new_order(client, session)
    token = await follow_token(session, oid)
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await send(c, message(next(_uid), 6102, "/start o_" + "A" * 32))   # unknown token
        await send(c, message(next(_uid), 6102, "/start o_<script>"))      # junk
        await send(c, message(next(_uid), 6103, f"/start o_{token}"))      # the owner of the order
        await send(c, message(next(_uid), 6103, f"/start o_{token}"))      # same person again: fine
        await send(c, message(next(_uid), 6104, f"/start o_{token}"))      # forwarded to someone else
    texts = [t for _, t, _ in tg.sent]
    assert "⚠️" in texts[0] and "⚠️" in texts[1] and "🔔" in texts[2] and "🔔" in texts[3] and "⚠️" in texts[4]
    order = await session.get(m.Order, oid, populate_existing=True)
    owner = (await session.execute(select(m.Customer.id).where(m.Customer.tg_id == 6103))).scalar_one()
    assert order.customer_id == owner


async def test_invite_single_use_and_expires(monkeypatch, session):
    await add_staff(session, 6201, "owner", name="Ega")
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await send(c, message(next(_uid), 6201, "/xodim"))
        link = re.search(r"https://t\.me/jaxa_test_bot\?start=staff_([A-Za-z0-9_-]{32})", tg.sent[-1][1])
        assert link is not None
        token = link.group(1)
        await send(c, message(next(_uid), 6202, f"/start staff_{token}"))
        await send(c, message(next(_uid), 6203, f"/start staff_{token}"))  # second use
        expired = secrets.token_urlsafe(24)
        await session.execute(insert(m.StaffInvite).values(
            token_hash=token_hash(expired), role="manager", created_by=6201,
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
        await session.flush()
        await send(c, message(next(_uid), 6204, f"/start staff_{expired}"))
    staff = {s.tg_id: s for s in (await session.execute(select(m.Staff).execution_options(
        populate_existing=True))).scalars()}
    assert staff[6202].role == "manager" and staff[6202].active
    assert 6203 not in staff and 6204 not in staff
    stored = (await session.execute(select(m.StaffInvite.token_hash))).scalars().all()
    assert token not in stored and token_hash(token) in stored


async def test_only_owner_invites_and_removes(monkeypatch, session):
    await add_staff(session, 6301, "owner", name="Ega")
    manager_id = await add_staff(session, 6302, name="Menejer")
    other_id = await add_staff(session, 6303, name="Boshqa")
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await send(c, message(next(_uid), 6302, "/xodim"))  # manager: no invite, gets help
        assert "staff_" not in tg.sent[-1][1]
        await send(c, press(next(_uid), 6302, f"s:{other_id}:delok"))  # manager cannot remove
        await send(c, press(next(_uid), 6301, f"s:{manager_id}:del"))  # owner: confirm step first
        assert (await session.get(m.Staff, manager_id, populate_existing=True)).active
        await send(c, press(next(_uid), 6301, f"s:{manager_id}:delok"))
    assert not (await session.get(m.Staff, manager_id, populate_existing=True)).active
    assert (await session.get(m.Staff, other_id, populate_existing=True)).active
    audit = (await session.execute(select(m.AuditLog).where(m.AuditLog.action == "staff_remove",
                                                            m.AuditLog.entity_id == str(manager_id)))).scalars().all()
    assert len(audit) == 1


async def test_owner_cannot_remove_self(monkeypatch, session):
    owner_id = await add_staff(session, 6401, "owner", name="Ega")
    tg = FakeTelegram()
    async with make_client(bot_settings(monkeypatch), tg, session) as c:
        await send(c, press(next(_uid), 6401, f"s:{owner_id}:delok"))
    assert (await session.get(m.Staff, owner_id, populate_existing=True)).active
