"""What the sales bot does with one Telegram update (private chats only).

Login (stage 6A, before the staff branch so staff can log in too): /start login_<token> confirms a site login or
asks for the user's own contact first; a contact message (own only) saves the phone and confirms the waiting login, or
sends a 6-digit code; /kod sends a code. Staff (active owner/manager, re-read on every update): status buttons, /buyurtmalar, /arizalar; the owner also
/xodim (one-time manager invite) and /xodimlar (list, remove with a confirm step). Customers: /start greeting,
/start o_<token> links them to an order so they get its status messages. Callback data carries ids only and is parsed
by bot_texts.parse_callback. Nothing personal is logged."""
from __future__ import annotations

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import Settings
from . import auth
from . import bot_texts as bt
from .notify import active_staff, load_lead_card, load_order_card, staff_lang, store_copy
from .requests import normalize_phone
from .order_status import change_lead_status, change_order_status, confirm_payment
from .telegram import TelegramClient

_TOKEN = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
INVITE_TTL = timedelta(hours=24)
LIST_LIMIT = 30
OPEN_STATUSES = ("new", "preparing", "ready")
_USE_INVITE = text("UPDATE staff_invites SET used_at = now() WHERE token_hash = :h AND used_at IS NULL "
                   "AND expires_at > now() RETURNING role")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _name(user: dict[str, Any]) -> str:
    name = str(user.get("first_name") or "").strip()[:64]
    return name or "—"


# --------------------------------------------------------------------------- entry point

async def handle_update(session: AsyncSession, client: TelegramClient, settings: Settings,
                        update_: dict[str, Any]) -> None:
    if isinstance(update_.get("callback_query"), dict):
        await on_callback(session, client, settings, update_["callback_query"])
    elif isinstance(update_.get("message"), dict):
        await on_message(session, client, settings, update_["message"])


# --------------------------------------------------------------------------- messages

async def on_message(session: AsyncSession, client: TelegramClient, settings: Settings, msg: dict[str, Any]) -> None:
    chat = msg.get("chat") or {}
    user = msg.get("from") or {}
    if chat.get("type") != "private" or not isinstance(user.get("id"), int):
        return
    tg_id = user["id"]
    words = str(msg.get("text") or "").strip().split(maxsplit=1)
    cmd = words[0].split("@")[0].lower() if words else ""
    arg = words[1].strip() if len(words) > 1 else ""

    if isinstance(msg.get("contact"), dict):
        return await on_contact(session, client, user, msg["contact"])
    if cmd == "/start" and arg.startswith("login_"):
        return await login_link(session, client, user, arg[6:])
    if cmd == "/kod":
        return await send_code(session, client, user)
    if cmd == "/start" and arg.startswith("o_"):
        return await follow_order(session, client, user, arg[2:])
    if cmd == "/start" and arg.startswith("staff_"):
        return await accept_invite(session, client, user, arg[6:])

    staff = await active_staff(session, tg_id)
    if staff is None:
        text_, keyboard = bt.greeting(bt.lang_from_telegram(user.get("language_code")), settings.site_url)
        await client.send_message(tg_id, text_, keyboard)
        return
    if staff.name != _name(user) and _name(user) != "—":
        staff.name = _name(user)
        await session.commit()
    lang = await staff_lang(session)
    if cmd == "/buyurtmalar":
        return await list_orders(session, client, tg_id, lang)
    if cmd == "/arizalar":
        return await list_leads(session, client, tg_id, lang)
    if cmd == "/xodim" and staff.role == "owner":
        return await make_invite(session, client, settings, tg_id, lang)
    if cmd == "/xodimlar" and staff.role == "owner":
        text_, keyboard = await staff_list(session, staff.id, lang)
        await client.send_message(tg_id, text_, keyboard)
        return
    await client.send_message(tg_id, bt.STAFF[lang]["staff_help"])


async def follow_order(session: AsyncSession, client: TelegramClient, user: dict[str, Any], token: str) -> None:
    tg_id, lang = user["id"], bt.lang_from_telegram(user.get("language_code"))
    row = None
    if _TOKEN.match(token):
        row = (await session.execute(select(m.Order).join(m.OrderFollow, m.OrderFollow.order_id == m.Order.id)
                                     .where(m.OrderFollow.token_hash == token_hash(token)).with_for_update(of=m.Order)
                                     .execution_options(populate_existing=True))).scalar_one_or_none()
    if row is None:
        await session.rollback()
        await client.send_message(tg_id, bt.customer_text("bad_link", lang))
        return
    stmt = pg_insert(m.Customer).values(tg_id=tg_id, name=_name(user), lang=lang)
    customer_id = (await session.execute(stmt.on_conflict_do_update(
        index_elements=["tg_id"], set_={"updated_at": func.now()}).returning(m.Customer.id))).scalar_one()
    if row.customer_id is not None and row.customer_id != customer_id:
        await session.rollback()  # someone else's order: the link was forwarded
        await client.send_message(tg_id, bt.customer_text("bad_link", lang))
        return
    if row.customer_id is None:
        await session.execute(update(m.Order).where(m.Order.id == row.id).values(customer_id=customer_id))
    await session.commit()
    order_lang = row.lang or lang
    status_text = (bt.customer_text("new", order_lang, n=row.number) if row.status == "new"
                   else bt.customer_status_text(row.status, row.number, row.delivery_method, order_lang))
    await client.send_message(tg_id, bt.customer_text("linked", order_lang, n=row.number) + "\n\n" + status_text)


# --------------------------------------------------------------------------- login (stage 6A)

async def _customer(session: AsyncSession, tg_id: int) -> Optional[m.Customer]:
    return (await session.execute(select(m.Customer).where(m.Customer.tg_id == tg_id)
                                  .execution_options(populate_existing=True))).scalar_one_or_none()


async def login_link(session: AsyncSession, client: TelegramClient, user: dict[str, Any], token: str) -> None:
    tg_id, lang = user["id"], bt.lang_from_telegram(user.get("language_code"))
    req = await auth.pending_request(session, token)
    if req is None:
        await session.rollback()
        await client.send_message(tg_id, bt.customer_text("login_bad", lang))
        return
    customer = await _customer(session, tg_id)
    if customer is not None and customer.phone:
        req.status, req.customer_id = "confirmed", customer.id
        await session.commit()
        await client.send_message(tg_id, bt.customer_text("login_ok", customer.lang or lang),
                                  reply_markup=bt.REMOVE_KEYBOARD)
        return
    req.tg_id = tg_id  # waits for this user's contact
    await session.commit()
    await client.send_message(tg_id, bt.customer_text("ask_phone", lang), reply_markup=bt.contact_keyboard(lang))


def _contact_phone(raw: Any) -> Optional[str]:
    """+998... for Uzbek numbers; other countries as + and 7-15 digits; anything else None."""
    if not isinstance(raw, str):
        return None
    uz = normalize_phone(raw)
    if uz:
        return uz
    digits = re.sub(r"\D", "", raw)
    return "+" + digits if 7 <= len(digits) <= 15 else None


async def on_contact(session: AsyncSession, client: TelegramClient, user: dict[str, Any],
                     contact: dict[str, Any]) -> None:
    tg_id, lang = user["id"], bt.lang_from_telegram(user.get("language_code"))
    phone = _contact_phone(contact.get("phone_number"))
    if contact.get("user_id") != tg_id or phone is None:  # a forwarded or typed-in contact: someone else's number
        await client.send_message(tg_id, bt.customer_text("foreign_contact", lang), reply_markup=bt.contact_keyboard(lang))
        return
    stmt = pg_insert(m.Customer).values(tg_id=tg_id, name=_name(user), phone=phone, lang=lang)
    customer_id = (await session.execute(stmt.on_conflict_do_update(index_elements=["tg_id"], set_={
        "phone": stmt.excluded.phone, "updated_at": func.now(),
        "name": func.coalesce(m.Customer.name, stmt.excluded.name),
        "lang": func.coalesce(m.Customer.lang, stmt.excluded.lang)}).returning(m.Customer.id))).scalar_one()
    await session.commit()
    if await auth.confirm_waiting(session, tg_id, customer_id):
        await client.send_message(tg_id, bt.customer_text("login_ok", lang), reply_markup=bt.REMOVE_KEYBOARD)
        return
    code = await auth.issue_code(session, customer_id)
    await client.send_message(tg_id, bt.customer_text("code", lang, code=code), reply_markup=bt.REMOVE_KEYBOARD)


async def send_code(session: AsyncSession, client: TelegramClient, user: dict[str, Any]) -> None:
    tg_id, lang = user["id"], bt.lang_from_telegram(user.get("language_code"))
    customer = await _customer(session, tg_id)
    if customer is None or not customer.phone:
        await session.rollback()
        await client.send_message(tg_id, bt.customer_text("ask_phone", lang), reply_markup=bt.contact_keyboard(lang))
        return
    code = await auth.issue_code(session, customer.id)
    await client.send_message(tg_id, bt.customer_text("code", customer.lang or lang, code=code))


async def accept_invite(session: AsyncSession, client: TelegramClient, user: dict[str, Any], token: str) -> None:
    lang = await staff_lang(session)
    role = None
    if _TOKEN.match(token):
        role = (await session.execute(_USE_INVITE, {"h": token_hash(token)})).scalar_one_or_none()
    if role is None:
        await session.rollback()
        await client.send_message(user["id"], bt.STAFF[lang]["invite_bad"])
        return
    stmt = pg_insert(m.Staff).values(tg_id=user["id"], name=_name(user), role=role)
    await session.execute(stmt.on_conflict_do_update(index_elements=["tg_id"], set_={
        "active": True, "name": stmt.excluded.name,
        "role": text("CASE WHEN staff.role = 'owner' AND staff.active THEN 'owner' ELSE excluded.role END")}))
    await session.commit()
    await client.send_message(user["id"], bt.STAFF[lang]["invite_ok"])


async def make_invite(session: AsyncSession, client: TelegramClient, settings: Settings, tg_id: int, lang: str) -> None:
    token = secrets.token_urlsafe(24)  # 32 url-safe characters
    await session.execute(insert(m.StaffInvite).values(
        token_hash=token_hash(token), role="manager", created_by=tg_id,
        expires_at=datetime.now(timezone.utc) + INVITE_TTL))
    await session.commit()
    username = settings.sales_bot_username.strip().lstrip("@")
    link = f"https://t.me/{username}?start=staff_{token}" if username else f"/start staff_{token}"
    await client.send_message(tg_id, bt.STAFF[lang]["invite"].format(link=link))


async def list_orders(session: AsyncSession, client: TelegramClient, chat_id: int, lang: str) -> None:
    s = bt.STAFF[lang]
    rows = (await session.execute(select(m.Order.id, m.Order.number, m.Order.status, m.Order.total,
                                         m.Order.delivery_method)
                                  .where(m.Order.status.in_(OPEN_STATUSES))
                                  .order_by(m.Order.id.desc()).limit(LIST_LIMIT))).all()
    if not rows:
        await client.send_message(chat_id, s["no_open_orders"])
        return
    lines = [s["open_orders"].format(count=len(rows)), ""]
    lines += [f"{number} · {bt.order_status_label(status, method, lang)} · {bt.money(total)} · "
              f"{'🚚' if method == 'delivery' else '🏪'}" for _, number, status, total, method in rows]
    buttons = [{"text": number, "callback_data": f"o:{oid}:open"} for oid, number, *_ in rows]
    await client.send_message(chat_id, "\n".join(lines), [buttons[i:i + 3] for i in range(0, len(buttons), 3)])


async def list_leads(session: AsyncSession, client: TelegramClient, chat_id: int, lang: str) -> None:
    s = bt.STAFF[lang]
    rows = (await session.execute(select(m.CourseApplication.id, m.CourseApplication.name, m.Course.title)
                                  .join(m.Course, m.Course.id == m.CourseApplication.course_id)
                                  .where(m.CourseApplication.status == "new")
                                  .order_by(m.CourseApplication.id.desc()).limit(LIST_LIMIT))).all()
    if not rows:
        await client.send_message(chat_id, s["no_new_leads"])
        return
    lines = [s["new_leads"].format(count=len(rows)), ""]
    lines += [f"{i}. {bt.pick(title, lang)} — {name}" for i, (_, name, title) in enumerate(rows, 1)]
    buttons = [{"text": f"🎓 {i}", "callback_data": f"c:{app_id}:open"} for i, (app_id, *_) in enumerate(rows, 1)]
    await client.send_message(chat_id, "\n".join(lines), [buttons[i:i + 5] for i in range(0, len(buttons), 5)])


async def staff_list(session: AsyncSession, self_id: int, lang: str) -> tuple[str, bt.Keyboard]:
    s = bt.STAFF[lang]
    rows = (await session.execute(select(m.Staff).where(m.Staff.active.is_(True),
                                                        m.Staff.role.in_(("owner", "manager")))
                                  .order_by(m.Staff.id).execution_options(populate_existing=True))).scalars().all()
    lines = [s["staff_list"]] + [f"{'👑' if r.role == 'owner' else '🧑‍💼'} {r.name} ({s[r.role]})" for r in rows]
    keyboard = [[{"text": s["remove"].format(name=r.name), "callback_data": f"s:{r.id}:del"}]
                for r in rows if r.id != self_id]
    return "\n".join(lines), keyboard


# --------------------------------------------------------------------------- buttons

async def _edit_copies(session: AsyncSession, client: TelegramClient, kind: str, ref_id: int, body: str,
                       keyboard: bt.Keyboard, pressed: tuple[int, int]) -> None:
    targets = {(c, mid) for c, mid in await session.execute(select(m.TgMessage.chat_id, m.TgMessage.message_id)
                                                            .where(m.TgMessage.kind == kind,
                                                                   m.TgMessage.ref_id == ref_id))}
    targets.add(pressed)
    for chat_id, message_id in sorted(targets):
        await client.edit_message_text(chat_id, message_id, body, keyboard)


async def on_callback(session: AsyncSession, client: TelegramClient, settings: Settings, cq: dict[str, Any]) -> None:
    cq_id = str(cq.get("id") or "")
    user = cq.get("from") or {}
    message = cq.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    message_id = message.get("message_id")
    if not isinstance(user.get("id"), int) or not isinstance(chat_id, int) or not isinstance(message_id, int):
        return
    lang = await staff_lang(session)
    staff = await active_staff(session, user["id"])
    parsed = bt.parse_callback(str(cq.get("data") or ""))
    if staff is None or parsed is None:
        await client.answer_callback_query(cq_id, bt.STAFF[lang]["denied"] if staff is None else None)
        return
    kind, ref_id, action = parsed
    pressed = (chat_id, message_id)
    if kind == "o":
        await _order_button(session, client, staff, ref_id, action, pressed, lang, cq_id)
    elif kind == "c":
        await _lead_button(session, client, staff, ref_id, action, pressed, lang, cq_id)
    else:
        await _staff_button(session, client, staff, ref_id, action, pressed, lang, cq_id)


async def _order_button(session: AsyncSession, client: TelegramClient, staff: m.Staff, order_id: int, action: str,
                        pressed: tuple[int, int], lang: str, cq_id: str) -> None:
    s = bt.STAFF[lang]
    if action in ("open", "cancel", "back", "nopay"):
        card = await load_order_card(session, order_id)
        if card is None:
            await client.answer_callback_query(cq_id, s["stale"])
            return
        confirm = action == "cancel" and card.status in OPEN_STATUSES
        confirm_nopay = action == "nopay" and card.payment_status == "checking" and card.status in OPEN_STATUSES
        body = bt.render_order(card, lang, confirm_cancel=confirm, confirm_nopay=confirm_nopay)
        keyboard = bt.order_keyboard(order_id, card.status, card.delivery_method, lang, confirm_cancel=confirm,
                                     payment_status=card.payment_status, confirm_nopay=confirm_nopay)
        if action == "open":
            res = await client.send_message(pressed[0], body, keyboard or None)
            if res.ok and res.message_id is not None:
                await store_copy(session, "order", order_id, pressed[0], res.message_id)
                await session.commit()
        else:
            await client.edit_message_text(pressed[0], pressed[1], body, keyboard)
        await client.answer_callback_query(cq_id)
        return
    if action in ("paid", "nopayok"):
        result = await confirm_payment(session, order_id, action == "paid", staff.id)
    else:
        result = await change_order_status(session, order_id, action, staff.id)
    card = await load_order_card(session, order_id)
    if card is None:
        await client.answer_callback_query(cq_id, s["stale"])
        return
    actor_at = (staff.name, datetime.now(timezone.utc)) if result.changed else (None, None)
    await _edit_copies(session, client, "order", order_id, bt.render_order(card, lang, *actor_at),
                       bt.order_keyboard(order_id, card.status, card.delivery_method, lang,
                                         payment_status=card.payment_status), pressed)
    await client.answer_callback_query(cq_id, s["changed"] if result.changed else s["stale"])


async def _lead_button(session: AsyncSession, client: TelegramClient, staff: m.Staff, app_id: int, action: str,
                       pressed: tuple[int, int], lang: str, cq_id: str) -> None:
    s = bt.STAFF[lang]
    if action == "open":
        lead = await load_lead_card(session, app_id)
        if lead is not None:
            res = await client.send_message(pressed[0], bt.render_lead(lead, lang),
                                            bt.lead_keyboard(app_id, lead.status, lang) or None)
            if res.ok and res.message_id is not None:
                await store_copy(session, "course_application", app_id, pressed[0], res.message_id)
                await session.commit()
        await client.answer_callback_query(cq_id)
        return
    result = await change_lead_status(session, app_id, action, staff.id)
    lead = await load_lead_card(session, app_id)
    if lead is None:
        await client.answer_callback_query(cq_id, s["stale"])
        return
    actor_at = (staff.name, datetime.now(timezone.utc)) if result.changed else (None, None)
    await _edit_copies(session, client, "course_application", app_id, bt.render_lead(lead, lang, *actor_at),
                       bt.lead_keyboard(app_id, lead.status, lang), pressed)
    await client.answer_callback_query(cq_id, s["changed"] if result.changed else s["stale"])


async def _staff_button(session: AsyncSession, client: TelegramClient, staff: m.Staff, target_id: int, action: str,
                        pressed: tuple[int, int], lang: str, cq_id: str) -> None:
    s = bt.STAFF[lang]
    if staff.role != "owner":
        await client.answer_callback_query(cq_id, s["denied"])
        return
    target: Optional[m.Staff] = await session.get(m.Staff, target_id, populate_existing=True)
    if action == "del" and target is not None and target.active and target.id != staff.id:
        await client.edit_message_text(pressed[0], pressed[1], s["confirm_remove"].format(name=target.name),
                                       [[{"text": s["yes_remove"], "callback_data": f"s:{target_id}:delok"},
                                         {"text": s["back"], "callback_data": f"s:{target_id}:back"}]])
        await client.answer_callback_query(cq_id)
        return
    note = None
    if action == "delok":
        owners = (await session.execute(select(func.count()).select_from(m.Staff).where(
            m.Staff.role == "owner", m.Staff.active.is_(True)))).scalar_one()
        allowed = (target is not None and target.active and target.id != staff.id
                   and not (target.role == "owner" and owners <= 1))
        if allowed:
            target.active = False
            await session.execute(insert(m.AuditLog).values(staff_id=staff.id, action="staff_remove", entity="staff",
                                                            entity_id=str(target_id), diff={"role": target.role}))
            await session.commit()
            note = s["removed"]
        else:
            await session.rollback()
            note = s["denied"]
    body, keyboard = await staff_list(session, staff.id, lang)
    await client.edit_message_text(pressed[0], pressed[1], body, keyboard)
    await client.answer_callback_query(cq_id, note)
