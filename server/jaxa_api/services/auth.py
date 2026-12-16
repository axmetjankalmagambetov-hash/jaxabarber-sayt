"""Login through the sales bot (stage 6A). Only hashes are stored: sha256 of link tokens, browser secrets and session
tokens; HMAC(SESSION_SECRET, code) of the 6-digit codes. A login link logs in only the browser that asked for it
(its secret is in an HttpOnly cookie). Nothing personal, no token and no code is logged."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import Settings, get_settings

LOGIN_TTL = timedelta(minutes=10)
CODE_TTL = timedelta(minutes=5)
SESSION_TTL = timedelta(days=30)
SEEN_EVERY = timedelta(hours=1)  # last_seen_at / expires_at move at most this often
_LOGIN_TOKEN = 32  # hex chars in the bot link


@dataclass(frozen=True)
class CookieOpts:
    session: str
    login: str
    secure: bool


def cookie_opts(settings: Optional[Settings] = None) -> CookieOpts:
    """Production: __Host- names + Secure (https only). Local and tests: plain names (http)."""
    settings = settings or get_settings()
    if settings.app_env == "production":
        return CookieOpts("__Host-jb_session", "__Host-jb_login", True)
    return CookieOpts("jb_session", "jb_login", False)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def code_hash(code: str) -> str:
    return hmac.new(get_settings().session_secret.encode("utf-8"), ("code:" + code).encode("utf-8"),
                    hashlib.sha256).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- login link

async def start_login(session: AsyncSession, browser_secret: str) -> str:
    """A new link token for this browser. Returns the token (32 hex) for t.me/<bot>?start=login_<token>."""
    token = secrets.token_hex(_LOGIN_TOKEN // 2)
    session.add(m.LoginRequest(token_hash=hash_token(token), browser_hash=hash_token(browser_secret),
                               expires_at=_now() + LOGIN_TTL))
    await session.commit()
    return token


async def pending_request(session: AsyncSession, token: str) -> Optional[m.LoginRequest]:
    """The pending, unexpired request of a link token (locked), or None."""
    if len(token) != _LOGIN_TOKEN or any(c not in "0123456789abcdef" for c in token):
        return None
    return (await session.execute(select(m.LoginRequest).where(
        m.LoginRequest.token_hash == hash_token(token), m.LoginRequest.status == "pending",
        m.LoginRequest.expires_at > _now()).with_for_update())).scalar_one_or_none()


async def confirm_login(session: AsyncSession, token: str, customer_id: int) -> bool:
    req = await pending_request(session, token)
    if req is None:
        await session.rollback()
        return False
    req.status, req.customer_id = "confirmed", customer_id
    await session.commit()
    return True


async def confirm_waiting(session: AsyncSession, tg_id: int, customer_id: int) -> bool:
    """After the contact arrives: confirm the newest pending request that waits for this Telegram user."""
    req = (await session.execute(select(m.LoginRequest).where(
        m.LoginRequest.tg_id == tg_id, m.LoginRequest.status == "pending", m.LoginRequest.expires_at > _now())
        .order_by(m.LoginRequest.id.desc()).limit(1).with_for_update())).scalar_one_or_none()
    if req is None:
        return False
    req.status, req.customer_id = "confirmed", customer_id
    await session.commit()
    return True


async def login_status(session: AsyncSession, browser_secret: str) -> tuple[str, Optional[int]]:
    """'pending' | 'confirmed' (+ customer id; the request becomes 'used') | 'expired'."""
    if not browser_secret:
        return "expired", None
    req = (await session.execute(select(m.LoginRequest).where(
        m.LoginRequest.browser_hash == hash_token(browser_secret)).order_by(m.LoginRequest.id.desc()).limit(1)
        .with_for_update())).scalar_one_or_none()
    if req is None or req.status in ("used", "expired"):
        await session.rollback()
        return "expired", None
    if req.status == "confirmed" and req.customer_id is not None:
        req.status = "used"
        await session.commit()
        return "confirmed", req.customer_id
    if req.expires_at <= _now():
        req.status = "expired"
        await session.commit()
        return "expired", None
    await session.rollback()
    return "pending", None


# --------------------------------------------------------------------------- codes

async def issue_code(session: AsyncSession, customer_id: int) -> str:
    """A fresh 6-digit code (5 minutes); the customer's older unused codes stop working."""
    await session.execute(update(m.LoginCode).where(m.LoginCode.customer_id == customer_id,
                                                    m.LoginCode.used_at.is_(None)).values(used_at=_now()))
    code = f"{secrets.randbelow(1_000_000):06d}"
    session.add(m.LoginCode(customer_id=customer_id, code_hash=code_hash(code), expires_at=_now() + CODE_TTL))
    await session.commit()
    return code


async def use_code(session: AsyncSession, code: str) -> Optional[int]:
    """The customer id of a valid code (now used), or None."""
    row = (await session.execute(select(m.LoginCode).where(
        m.LoginCode.code_hash == code_hash(code), m.LoginCode.used_at.is_(None), m.LoginCode.expires_at > _now())
        .order_by(m.LoginCode.id.desc()).limit(1).with_for_update())).scalar_one_or_none()
    if row is None:
        return None
    row.used_at = _now()
    await session.commit()
    return row.customer_id


# --------------------------------------------------------------------------- sessions

async def create_session(session: AsyncSession, customer_id: int) -> str:
    token = new_token()
    session.add(m.Session(token_hash=hash_token(token), customer_id=customer_id, expires_at=_now() + SESSION_TTL))
    await session.execute(update(m.Customer).where(m.Customer.id == customer_id).values(last_login_at=_now()))
    await session.commit()
    return token


async def customer_from_session(session: AsyncSession, token: Optional[str]) -> Optional[m.Customer]:
    if not token or len(token) > 100:
        return None
    row = (await session.execute(select(m.Session, m.Customer).join(m.Customer, m.Customer.id == m.Session.customer_id)
                                 .where(m.Session.token_hash == hash_token(token), m.Session.revoked_at.is_(None),
                                        m.Session.expires_at > _now())
                                 .execution_options(populate_existing=True))).first()
    if row is None:
        return None
    sess, customer = row
    if _now() - sess.last_seen_at > SEEN_EVERY:  # sliding 30 days
        await session.execute(update(m.Session).where(m.Session.id == sess.id).values(
            last_seen_at=_now(), expires_at=_now() + SESSION_TTL))
        await session.commit()
    return customer


async def revoke(session: AsyncSession, token: Optional[str]) -> None:
    if token:
        await session.execute(update(m.Session).where(m.Session.token_hash == hash_token(token),
                                                      m.Session.revoked_at.is_(None)).values(revoked_at=_now()))
        await session.commit()
