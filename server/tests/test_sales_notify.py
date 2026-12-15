"""Outbox sender: staff copies, retries and backoff, blocked chats, customer status messages.
DB tests run on GitHub Actions; the pure ones run everywhere."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import insert, select

from jaxa_api import models as m
from jaxa_api.config import load_settings
from jaxa_api.services import notify
from jaxa_api.services.telegram import TgResult
from tests_helpers import FakeTelegram

from test_course_applications import app_body
from test_orders import HEADERS, order_body

OWNER, MANAGER = 7001, 7002


# --------------------------------------------------------------------------- pure

def test_lifespan_does_not_start_sender_in_tests(monkeypatch):
    monkeypatch.setenv("SALES_BOT_TOKEN", "1:x")
    monkeypatch.setenv("TG_WEBHOOK_SECRET", "s" * 32)
    assert notify.should_run_sender(load_settings(_env_file=None)) is False  # APP_ENV=test
    monkeypatch.setenv("APP_ENV", "production")
    assert notify.should_run_sender(load_settings(_env_file=None)) is True
    monkeypatch.delenv("SALES_BOT_TOKEN")
    assert notify.should_run_sender(load_settings(_env_file=None)) is False


# --------------------------------------------------------------------------- DB

async def add_staff(session, tg_id: int, role: str = "manager", active: bool = True, name: str = "Xodim") -> int:
    return (await session.execute(insert(m.Staff).values(tg_id=tg_id, name=name, role=role, active=active)
                                  .returning(m.Staff.id))).scalar_one()


async def make_order(client, **changes) -> tuple[int, str]:
    r = await client.post("/api/orders", json=order_body(**changes), headers=HEADERS)
    assert r.status_code == 201, r.text
    return r.json()["number"], r.json()


async def order_id_of(session, number: str) -> int:
    return (await session.execute(select(m.Order.id).where(m.Order.number == number))).scalar_one()


async def outbox_row(session, order_id: int, kind: str = "order_new") -> m.NotifyOutbox:
    rows = (await session.execute(select(m.NotifyOutbox).where(m.NotifyOutbox.kind == kind)
                                  .execution_options(populate_existing=True))).scalars().all()
    return next(r for r in rows if r.payload.get("orderId") == order_id)


async def only_this_order_due(session, order_id: int) -> None:
    """Other tests' rows are pushed into the future so process_due sees just ours."""
    rows = (await session.execute(select(m.NotifyOutbox).where(m.NotifyOutbox.status == "pending"))).scalars().all()
    for row in rows:
        if row.payload.get("orderId") != order_id:
            row.next_try_at = datetime.now(timezone.utc) + timedelta(days=1)
    await session.flush()


@pytest.mark.db
async def test_order_request_succeeds_when_telegram_down(client, session):
    number, _ = await make_order(client)
    row = await outbox_row(session, await order_id_of(session, number))
    assert row.status == "pending" and row.tries == 0
    assert set(row.payload) == {"orderId", "number", "total", "itemCount"}  # ids and numbers only


@pytest.mark.db
async def test_sender_marks_sent_and_stores_messages(client, session):
    await add_staff(session, OWNER, "owner")
    await add_staff(session, MANAGER)
    await add_staff(session, 7003, active=False)
    number, _ = await make_order(client)
    oid = await order_id_of(session, number)
    await only_this_order_due(session, oid)
    tg = FakeTelegram()
    assert await notify.process_due(session, tg) >= 1
    chats = [c for c, text, _ in tg.sent if number in text]
    assert sorted(chats) == [OWNER, MANAGER]
    assert "Ali Valiyev" in tg.sent[0][1] and "+998901234567" in tg.sent[0][1]
    assert (await outbox_row(session, oid)).status == "sent"
    copies = (await session.execute(select(m.TgMessage.chat_id).where(
        m.TgMessage.kind == "order", m.TgMessage.ref_id == oid))).scalars().all()
    assert sorted(copies) == [OWNER, MANAGER]


@pytest.mark.db
async def test_blocked_staff_skipped(client, session):
    await add_staff(session, OWNER, "owner")
    await add_staff(session, MANAGER)
    number, _ = await make_order(client)
    oid = await order_id_of(session, number)
    await only_this_order_due(session, oid)
    tg = FakeTelegram({OWNER: TgResult(ok=False, blocked=True, error="blocked")})
    await notify.process_due(session, tg)
    assert (await outbox_row(session, oid)).status == "sent"


@pytest.mark.db
async def test_retry_skips_chats_already_sent(client, session):
    await add_staff(session, OWNER, "owner")
    await add_staff(session, MANAGER)
    number, _ = await make_order(client)
    oid = await order_id_of(session, number)
    await only_this_order_due(session, oid)
    tg = FakeTelegram({MANAGER: [TgResult(ok=False, error="network")]})
    now = datetime.now(timezone.utc)
    await notify.process_due(session, tg, now=now)
    row = await outbox_row(session, oid)
    assert row.status == "pending" and row.tries == 1
    await notify.process_due(session, tg, now=now + timedelta(minutes=2))
    sent_to = [c for c, text, _ in tg.sent if number in text]
    assert sent_to.count(OWNER) == 1 and sent_to.count(MANAGER) == 2
    assert (await outbox_row(session, oid)).status == "sent"


@pytest.mark.db
async def test_sender_backoff_and_failed_after_5(client, session):
    await add_staff(session, OWNER, "owner")
    number, _ = await make_order(client)
    oid = await order_id_of(session, number)
    await only_this_order_due(session, oid)
    tg = FakeTelegram({OWNER: [TgResult(ok=False, error="http_500")] * 5})
    now = datetime.now(timezone.utc)
    waits = []
    for _ in range(5):
        await notify.process_due(session, tg, now=now)
        row = await outbox_row(session, oid)
        waits.append(round((row.next_try_at - now).total_seconds() / 60))
        now = row.next_try_at
    assert waits[:4] == [1, 5, 30, 120]
    assert row.status == "failed" and row.tries == 5 and row.last_error == "http_500"


@pytest.mark.db
async def test_429_waits_without_burning_try(client, session):
    await add_staff(session, OWNER, "owner")
    number, _ = await make_order(client)
    oid = await order_id_of(session, number)
    await only_this_order_due(session, oid)
    tg = FakeTelegram({OWNER: [TgResult(ok=False, retry_after=17, error="rate_limited")]})
    now = datetime.now(timezone.utc)
    await notify.process_due(session, tg, now=now)
    row = await outbox_row(session, oid)
    assert row.tries == 0 and row.status == "pending" and (row.next_try_at - now).total_seconds() == 17


@pytest.mark.db
async def test_lead_reaches_staff(client, session):
    await add_staff(session, OWNER, "owner")
    body = app_body(name="Ali")
    r = await client.post("/api/course-applications", json=body, headers=HEADERS)
    assert r.status_code == 201, r.text
    rows = (await session.execute(select(m.NotifyOutbox).where(m.NotifyOutbox.status == "pending"))).scalars().all()
    for row in rows:
        if row.kind != "course_application":
            row.next_try_at = datetime.now(timezone.utc) + timedelta(days=1)
    await session.flush()
    tg = FakeTelegram()
    await notify.process_due(session, tg)
    assert any(chat == OWNER and "🎓" in text and "Ali" in text for chat, text, _ in tg.sent)


@pytest.mark.db
async def test_owner_seeded_once(session, monkeypatch):
    await session.execute(m.Staff.__table__.update().where(m.Staff.role == "owner").values(active=False))
    monkeypatch.setenv("OWNER_TG_ID", "7999")
    settings = load_settings(_env_file=None)
    await notify.seed_owner(session, settings)
    await notify.seed_owner(session, settings)
    owners = (await session.execute(select(m.Staff).where(m.Staff.role == "owner", m.Staff.active.is_(True))))
    assert [s.tg_id for s in owners.scalars()] == [7999]
