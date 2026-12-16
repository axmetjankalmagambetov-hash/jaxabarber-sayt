"""Login routes (stage 6A): start a bot link, poll its status, log in with a 6-digit code, log out."""
from __future__ import annotations

import re
from typing import Any, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import get_settings
from ..db import get_session
from ..services import auth
from ..services.ratelimit import client_key, count_of, hit
from .guard import same_origin_json

router = APIRouter(prefix="/api")
START_LIMIT, START_WINDOW_S = 10, 600
CODE_FAILS, CODE_WINDOW_S = 5, 900  # 5 wrong codes -> locked for the rest of the 15-minute window
GLOBAL_FAILS, GLOBAL_WINDOW_S = 100, 600
_CODE = re.compile(r"^\d{6}$")


def _json(body: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(body, status_code=status, headers={"Cache-Control": "no-store"})


def set_session_cookie(resp: JSONResponse, token: str) -> None:
    c = auth.cookie_opts()
    resp.set_cookie(c.session, token, max_age=int(auth.SESSION_TTL.total_seconds()), httponly=True, samesite="lax",
                    secure=c.secure, path="/")


async def current_customer(request: Request, session: AsyncSession = Depends(get_session)) -> Optional[m.Customer]:
    """The logged-in customer of this request, or None (any route can depend on it)."""
    return await auth.customer_from_session(session, request.cookies.get(auth.cookie_opts().session))


@router.post("/auth/login/start", dependencies=[Depends(same_origin_json)])
async def login_start(request: Request, session: AsyncSession = Depends(get_session)) -> JSONResponse:
    settings = get_settings()
    if not settings.sales_bot_username:
        return _json({"error": "unavailable"}, 503)
    allowed = await hit(session, client_key(request, "login"), START_LIMIT, START_WINDOW_S)
    await session.commit()
    if not allowed:
        return _json({"error": "rate_limited", "retryAfter": START_WINDOW_S}, 429)
    browser = auth.new_token()
    token = await auth.start_login(session, browser)
    resp = _json({"deepLink": f"https://t.me/{settings.sales_bot_username}?start=login_{token}",
                  "expiresIn": int(auth.LOGIN_TTL.total_seconds())})
    c = auth.cookie_opts()
    resp.set_cookie(c.login, browser, max_age=int(auth.LOGIN_TTL.total_seconds()), httponly=True, samesite="lax",
                    secure=c.secure, path="/")
    return resp


@router.get("/auth/login/status")
async def login_status(request: Request, session: AsyncSession = Depends(get_session)) -> JSONResponse:
    c = auth.cookie_opts()
    state, customer_id = await auth.login_status(session, request.cookies.get(c.login, ""))
    resp = _json({"state": state})
    if state == "confirmed" and customer_id is not None:
        set_session_cookie(resp, await auth.create_session(session, customer_id))
    if state != "pending":
        resp.delete_cookie(c.login, path="/", secure=c.secure, httponly=True, samesite="lax")
    return resp


@router.post("/auth/code", dependencies=[Depends(same_origin_json)])
async def login_code(request: Request, session: AsyncSession = Depends(get_session)) -> JSONResponse:
    try:
        body = await request.json()
    except ValueError:
        body = None
    code = body.get("code") if isinstance(body, dict) else None
    if not isinstance(code, str) or not _CODE.match(code):
        return _json({"error": "format"}, 400)
    key, everyone = client_key(request, "codefail"), "codefail:all"
    if (await count_of(session, key, CODE_WINDOW_S) >= CODE_FAILS
            or await count_of(session, everyone, GLOBAL_WINDOW_S) >= GLOBAL_FAILS):
        return _json({"error": "locked"}, 423)
    customer_id = await auth.use_code(session, code)
    if customer_id is None:
        await hit(session, key, CODE_FAILS, CODE_WINDOW_S)
        await hit(session, everyone, GLOBAL_FAILS, GLOBAL_WINDOW_S)
        await session.commit()
        left = max(0, CODE_FAILS - await count_of(session, key, CODE_WINDOW_S))
        return _json({"error": "bad", "triesLeft": left}, 400)
    resp = _json({"ok": True})
    set_session_cookie(resp, await auth.create_session(session, customer_id))
    return resp


@router.post("/auth/logout", dependencies=[Depends(same_origin_json)])
async def logout(request: Request, session: AsyncSession = Depends(get_session)) -> JSONResponse:
    c = auth.cookie_opts()
    await auth.revoke(session, request.cookies.get(c.session))
    resp = _json({"ok": True})
    resp.delete_cookie(c.session, path="/", secure=c.secure, httponly=True, samesite="lax")
    return resp
