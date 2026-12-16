"""The outbox sender: takes due notify_outbox rows and delivers them through the sales bot.

A row is claimed with a short lease (next_try_at moved 2 min ahead, committed) so no database lock is held while
Telegram is called; a crashed worker's rows come back by themselves. Staff copies are remembered in tg_messages, so a
retry only reaches the chats that did not get one. The customer's order request never waits for any of this.
Logs carry row ids and error codes only."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import Settings
from . import bot_texts as bt
from .telegram import TelegramClient

log = logging.getLogger("jaxa_api.notify")

POLL_S = 5
BATCH = 10
LEASE = timedelta(minutes=2)
BACKOFF_MIN = (1, 5, 30, 120)  # after failure 1..4; the 5th failure marks the row failed
MAX_TRIES = 5

_CLAIM = text(
    "UPDATE notify_outbox SET next_try_at = :lease_until WHERE id IN ("
    " SELECT id FROM notify_outbox WHERE status = 'pending' AND next_try_at <= :now"
    " ORDER BY id LIMIT :limit FOR UPDATE SKIP LOCKED) RETURNING id, kind, payload, tries"
)


@dataclass
class Outcome:
    sent: bool
    retry_after: Optional[int] = None  # Telegram asked to wait (429): no try is burned
    error: Optional[str] = None


def should_run_sender(settings: Settings) -> bool:
    return settings.sales_bot_on and settings.app_env != "test"


# --------------------------------------------------------------------------- reading

async def staff_lang(session: AsyncSession) -> str:
    value = (await session.execute(select(m.Setting.value).where(m.Setting.key == "staff_lang"))).scalar_one_or_none()
    return bt.staff_lang(value if isinstance(value, str) else None)


async def staff_chats(session: AsyncSession) -> list[int]:
    rows = await session.execute(select(m.Staff.tg_id).where(
        m.Staff.active.is_(True), m.Staff.role.in_(("owner", "manager"))).order_by(m.Staff.id))
    return [r[0] for r in rows]


async def active_staff(session: AsyncSession, tg_id: int) -> Optional[m.Staff]:
    """The owner/manager with this Telegram id, or None. Re-read on every command and button."""
    return (await session.execute(select(m.Staff).where(
        m.Staff.tg_id == tg_id, m.Staff.active.is_(True), m.Staff.role.in_(("owner", "manager"))))).scalar_one_or_none()


async def load_order_card(session: AsyncSession, order_id: int) -> Optional[bt.OrderCard]:
    order = await session.get(m.Order, order_id, populate_existing=True)
    if order is None:
        return None
    contact = await session.get(m.OrderContact, order_id, populate_existing=True)
    items = (await session.execute(select(m.OrderItem.title, m.OrderItem.qty, m.OrderItem.line_total)
                                   .where(m.OrderItem.order_id == order_id).order_by(m.OrderItem.id))).all()
    return bt.OrderCard(
        order_id=order.id, number=order.number, created_at=order.created_at,
        items=[(title, qty, total) for title, qty, total in items], delivery_fee=order.delivery_fee,
        total=order.total, delivery_method=order.delivery_method,
        address=contact.address if contact else None, comment=order.comment,
        name=contact.name if contact else "—", phone=contact.phone if contact else "—",
        status=order.status, lang=order.lang, payment_method=order.payment_method,
        payment_status=order.payment_status)


async def load_lead_card(session: AsyncSession, app_id: int) -> Optional[bt.LeadCard]:
    row = (await session.execute(select(m.CourseApplication, m.Course.title)
                                 .join(m.Course, m.Course.id == m.CourseApplication.course_id)
                                 .where(m.CourseApplication.id == app_id)
                                 .execution_options(populate_existing=True))).first()
    if row is None:
        return None
    app, title = row
    return bt.LeadCard(app_id=app.id, course_title=title, name=app.name, phone=app.phone, comment=app.comment,
                       lang=app.lang, status=app.status, created_at=app.created_at)


async def store_copy(session: AsyncSession, kind: str, ref_id: int, chat_id: int, message_id: int) -> None:
    """Remembers (or moves to a newer message) this chat's copy of a notification."""
    stmt = pg_insert(m.TgMessage).values(kind=kind, ref_id=ref_id, chat_id=chat_id, message_id=message_id)
    await session.execute(stmt.on_conflict_do_update(
        index_elements=["kind", "ref_id", "chat_id"], set_={"message_id": message_id}))


# --------------------------------------------------------------------------- delivering one row

async def _to_staff(session: AsyncSession, client: TelegramClient, kind: str, ref_id: int, body: str,
                    keyboard: bt.Keyboard) -> Outcome:
    chats = await staff_chats(session)
    if not chats:
        return Outcome(sent=False, error="no_staff")
    done = {r[0] for r in await session.execute(select(m.TgMessage.chat_id).where(
        m.TgMessage.kind == kind, m.TgMessage.ref_id == ref_id))}
    retry_after: Optional[int] = None
    error: Optional[str] = None
    for chat_id in chats:
        if chat_id in done:
            continue
        res = await client.send_message(chat_id, body, keyboard or None)
        if res.ok and res.message_id is not None:
            await store_copy(session, kind, ref_id, chat_id, res.message_id)
            await session.commit()  # a later failure must not forget this copy
        elif res.blocked:
            continue  # this person blocked the bot: skip, others still get it
        elif res.retry_after is not None:
            retry_after = max(retry_after or 0, res.retry_after)
            break
        else:
            error = res.error or "error"
    if retry_after is not None:
        return Outcome(sent=False, retry_after=retry_after)
    if error is not None:
        return Outcome(sent=False, error=error)
    return Outcome(sent=True)


async def _receipt_to_staff(session: AsyncSession, client: TelegramClient, order_id: int, number: str) -> Outcome:
    """The card-transfer receipt photo under the order message, once per staff chat. The first chat gets the bytes,
    the next ones Telegram's file_id; when every chat has it the bytes are dropped (only file_id stays)."""
    rec = (await session.execute(select(m.PaymentReceipt).where(m.PaymentReceipt.order_id == order_id)
                                 .execution_options(populate_existing=True))).scalar_one_or_none()
    if rec is None or (rec.image is None and rec.tg_file_id is None):
        return Outcome(sent=True)
    done = {r[0] for r in await session.execute(select(m.TgMessage.chat_id).where(
        m.TgMessage.kind == "receipt", m.TgMessage.ref_id == order_id))}
    retry_after: Optional[int] = None
    error: Optional[str] = None
    for chat_id in await staff_chats(session):
        if chat_id in done:
            continue
        photo: bytes | str = rec.tg_file_id or rec.image  # type: ignore[assignment]
        res = await client.send_photo(chat_id, photo, "🧾 " + number)
        if res.ok:
            if res.file_id and rec.tg_file_id is None:
                rec.tg_file_id = res.file_id
            await store_copy(session, "receipt", order_id, chat_id, res.message_id or 0)
            await session.commit()
        elif res.blocked:
            continue
        elif res.retry_after is not None:
            retry_after = max(retry_after or 0, res.retry_after)
            break
        else:
            error = res.error or "error"
    if retry_after is not None:
        return Outcome(sent=False, retry_after=retry_after)
    if error is not None:
        return Outcome(sent=False, error=error)
    if rec.image is not None and rec.tg_file_id is not None:
        rec.image = None
        rec.sent_at = datetime.now(timezone.utc)
        await session.commit()
    return Outcome(sent=True)


async def deliver(session: AsyncSession, client: TelegramClient, kind: str, payload: dict[str, Any]) -> Outcome:
    lang = await staff_lang(session)
    if kind == "order_new":
        order_card = await load_order_card(session, int(payload["orderId"]))
        if order_card is None:
            return Outcome(sent=True)
        text_out = await _to_staff(session, client, "order", order_card.order_id, bt.render_order(order_card, lang),
                                   bt.order_keyboard(order_card.order_id, order_card.status,
                                                     order_card.delivery_method, lang,
                                                     payment_status=order_card.payment_status))
        if not text_out.sent:
            return text_out  # text first: the photo follows the order message
        return await _receipt_to_staff(session, client, order_card.order_id, order_card.number)
    if kind == "course_application":
        lead = await load_lead_card(session, int(payload["applicationId"]))
        if lead is None:
            return Outcome(sent=True)
        return await _to_staff(session, client, "course_application", lead.app_id, bt.render_lead(lead, lang),
                               bt.lead_keyboard(lead.app_id, lead.status, lang))
    if kind == "order_status":
        row = (await session.execute(
            select(m.Order.number, m.Order.delivery_method, m.Order.lang, m.Customer.tg_id)
            .join(m.Customer, m.Customer.id == m.Order.customer_id)
            .where(m.Order.id == int(payload["orderId"])))).first()
        if row is None:
            return Outcome(sent=True)  # not linked to the bot: nobody to tell
        number, method, order_lang, chat_id = row
        res = await client.send_message(chat_id, bt.customer_status_text(str(payload["status"]), number, method,
                                                                          order_lang))
        if res.ok or res.blocked:
            return Outcome(sent=True)
        return Outcome(sent=False, retry_after=res.retry_after, error=res.error)
    return Outcome(sent=False, error="unknown_kind")


async def _mark(session: AsyncSession, row_id: int, tries: int, outcome: Outcome, now: datetime) -> None:
    row = await session.get(m.NotifyOutbox, row_id, populate_existing=True)
    if row is None:
        return
    if outcome.sent:
        row.status, row.sent_at, row.last_error = "sent", now, None
    elif outcome.retry_after is not None:
        row.next_try_at, row.last_error = now + timedelta(seconds=outcome.retry_after), "rate_limited"
    else:
        row.tries = tries + 1
        row.last_error = outcome.error or "error"
        if row.tries >= MAX_TRIES:
            row.status = "failed"
        else:
            row.next_try_at = now + timedelta(minutes=BACKOFF_MIN[row.tries - 1])


async def process_due(session: AsyncSession, client: TelegramClient, now: Optional[datetime] = None) -> int:
    """Delivers up to BATCH due rows; returns how many were handled."""
    now = now or datetime.now(timezone.utc)
    rows = (await session.execute(_CLAIM, {"now": now, "lease_until": now + LEASE, "limit": BATCH})).all()
    await session.commit()
    for row_id, kind, payload, tries in rows:
        try:
            outcome = await deliver(session, client, kind, payload or {})
        except Exception as exc:  # noqa: BLE001  (one bad row must not stop the others)
            await session.rollback()
            log.error("outbox row %s: %s", row_id, type(exc).__name__)
            outcome = Outcome(sent=False, error="crash")
        await _mark(session, row_id, tries, outcome, now)
        await session.commit()
    return len(rows)


# --------------------------------------------------------------------------- startup

async def seed_owner(session: AsyncSession, settings: Settings) -> None:
    """OWNER_TG_ID becomes the owner when no active owner exists yet."""
    if not settings.owner_tg_id:
        return
    has_owner = (await session.execute(select(m.Staff.id).where(
        m.Staff.role == "owner", m.Staff.active.is_(True)).limit(1))).first()
    if has_owner is None:
        stmt = pg_insert(m.Staff).values(tg_id=settings.owner_tg_id, name="Owner", role="owner")
        await session.execute(stmt.on_conflict_do_update(index_elements=["tg_id"],
                                                         set_={"role": "owner", "active": True}))
    await session.commit()


async def sender_loop(settings: Settings) -> None:
    """Runs for the life of the process (started in the app lifespan)."""
    from ..db import get_session

    client = TelegramClient(settings.sales_bot_token)
    seeded = False
    try:
        while True:
            try:
                async for session in get_session():
                    if not seeded:
                        await seed_owner(session, settings)
                        seeded = True
                    while await process_due(session, client) == BATCH:
                        pass
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                log.error("sender loop: %s", type(exc).__name__)
            await asyncio.sleep(POLL_S)
    finally:
        await client.aclose()
