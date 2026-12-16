"""POST /api/orders, GET /api/orders/{number}, POST /api/course-applications (no login; guard = JSON + Origin)."""
from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..services import orders as svc
from ..services.payment_card import payment_card
from ..services.pricing import DeliveryDisabled, ItemUnavailable
from ..services.ratelimit import client_key, hit
from ..services.receipts import ReceiptError, clean_receipt
from ..services.requests import FieldErrors, parse_course_application, parse_order, request_hash
from .auth import current_customer
from .guard import same_origin_json

router = APIRouter(prefix="/api")
NO_STORE = {"Cache-Control": "no-store"}
WINDOW_S = 600
ORDER_LIMIT = 5
APPLICATION_LIMIT = 3


def _json(body: dict[str, Any], status: int, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(body, status_code=status, headers={**NO_STORE, **(headers or {})})


async def _body(request: Request) -> Any:
    try:
        return json.loads(await request.body())
    except (ValueError, UnicodeDecodeError):
        raise FieldErrors({"body": "format"}) from None


async def _rate_limited(session: AsyncSession, request: Request, scope: str, limit: int) -> JSONResponse | None:
    """Counts the request in its own committed transaction (a later rollback does not undo it)."""
    allowed = await hit(session, client_key(request, scope), limit, WINDOW_S)
    await session.commit()
    if allowed:
        return None
    retry = WINDOW_S - int(datetime.now(timezone.utc).timestamp()) % WINDOW_S
    return _json({"error": "rate_limited", "retryAfter": retry}, 429, {"Retry-After": str(retry)})


def _validation(err: FieldErrors) -> JSONResponse:
    return _json({"error": "validation", "fields": err.fields}, 422)


@router.post("/orders", dependencies=[Depends(same_origin_json)])
async def post_order(request: Request, session: AsyncSession = Depends(get_session),
                     customer: m.Customer | None = Depends(current_customer)) -> JSONResponse:
    try:
        req = parse_order(await _body(request))
    except FieldErrors as err:
        return _validation(err)
    req_hash = request_hash(req)
    try:
        replay = await svc.find_replay(session, req, req_hash)  # a retry is answered before the rate limit
        if replay is not None:
            return _json(replay, 200)
        limited = await _rate_limited(session, request, "order", ORDER_LIMIT)
        if limited is not None:
            return limited
        if req.payment == "card_transfer" and req.receipt is not None:
            if await payment_card(session) is None:
                return _json({"error": "validation", "fields": {"payment": "unavailable"}}, 422)
            # the picture is decoded only now (after the rate limit) and off the event loop
            try:
                req = replace(req, receipt=await asyncio.to_thread(clean_receipt, req.receipt))
            except ReceiptError as err:
                return _validation(FieldErrors({"receipt": err.code}))
        status, body = await svc.create_order(session, req, req_hash,
                                              customer.id if customer is not None else None)
    except svc.IdempotencyConflict:
        return _json({"error": "idempotency_conflict"}, 409)
    except ItemUnavailable as err:
        return _json({"error": "item_unavailable", "items": err.slugs}, 422)
    except DeliveryDisabled:
        return _json({"error": "validation", "fields": {"delivery": "unavailable"}}, 422)
    except svc.PaymentUnavailable:
        return _json({"error": "validation", "fields": {"payment": "unavailable"}}, 422)
    except svc.OutOfStock as err:
        return _json({"error": "out_of_stock", "items": err.slugs}, 409)
    return _json(body, status)


@router.get("/orders/{number}")
async def get_order(number: str, t: str = "", session: AsyncSession = Depends(get_session)) -> JSONResponse:
    view = await svc.view_order(session, number[:20], t[:100])
    if view is None:
        return _json({"error": "not_found"}, 404)
    return _json(view, 200)


@router.post("/course-applications", dependencies=[Depends(same_origin_json)])
async def post_course_application(request: Request, session: AsyncSession = Depends(get_session)) -> JSONResponse:
    try:
        req = parse_course_application(await _body(request))
    except FieldErrors as err:
        return _validation(err)
    req_hash = request_hash(req)

    async def existing() -> m.CourseApplication | None:
        return (await session.execute(select(m.CourseApplication).where(
            m.CourseApplication.idempotency_key == req.idempotency_key))).scalar_one_or_none()

    found = await existing()
    if found is not None:
        return _json({"ok": True}, 200) if found.request_hash == req_hash else \
            _json({"error": "idempotency_conflict"}, 409)
    limited = await _rate_limited(session, request, "course", APPLICATION_LIMIT)
    if limited is not None:
        return limited
    try:
        await svc.lock_key(session, "course", req.idempotency_key)
        found = await existing()
        if found is not None:
            await session.rollback()
            return _json({"ok": True}, 200) if found.request_hash == req_hash else \
                _json({"error": "idempotency_conflict"}, 409)
        course_id = (await session.execute(select(m.Course.id).where(
            m.Course.slug == req.course_slug, m.Course.active.is_(True)))).scalar_one_or_none()
        if course_id is None:
            await session.rollback()
            return _json({"error": "item_unavailable", "items": [req.course_slug]}, 422)
        app_id = (await session.execute(insert(m.CourseApplication).values(
            course_id=course_id, name=req.name, phone=req.phone, comment=req.comment, lang=req.lang,
            status="new", idempotency_key=req.idempotency_key, request_hash=req_hash,
        ).returning(m.CourseApplication.id))).scalar_one()
        await session.execute(insert(m.NotifyOutbox).values(
            kind="course_application", payload={"applicationId": app_id, "courseSlug": req.course_slug}))
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    return _json({"ok": True}, 201)
