"""Orders, course applications and reviews in the admin (stage 7).

Status changes reuse services/order_status (the same rules and side effects as the sales-bot buttons: row lock,
allowed transitions, stock back on cancel, cash payment paid on delivery, audit_log, customer notification).
The staff's Telegram copies refresh themselves the next time a button is pressed (it answers with the fresh state).
Reviews: staff reply or hide; nobody edits a customer's text or rating. A master sees his own master's reviews only."""
from __future__ import annotations

import re
from typing import Any, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..services import audit
from ..services.order_status import COURSE_FLOW, ORDER_FLOW, change_lead_status, change_order_status
from ..services.orders import order_view
from .admin_common import (
    MANAGER, MASTER, OWNER, Bad, StaffContext, admin_json, clean_bool, clean_long_text, invalid, iso, not_found,
    read_body, require_role,
)
from .guard import same_origin_json

router = APIRouter(prefix="/api/admin")
ORDER_STATUSES = ("new", "preparing", "ready", "delivered", "cancelled")
LIST_LIMIT = 100
REPLY_MAX = 600
_NUMBER = re.compile(r"^JB-\d{1,9}$", re.IGNORECASE)
_LAST4 = re.compile(r"^\d{4}$")

desk = require_role(OWNER, MANAGER)


def _order_row(order: m.Order, contact: Optional[m.OrderContact], full: bool) -> dict[str, Any]:
    out = {"number": order.number, "status": order.status, "total": order.total,
           "deliveryMethod": order.delivery_method, "paymentMethod": order.payment_method,
           "paymentStatus": order.payment_status, "createdAt": iso(order.created_at),
           "name": contact.name if contact else None}
    if full:
        out.update({"phone": contact.phone if contact else None, "address": contact.address if contact else None,
                    "comment": order.comment, "lang": order.lang, "statusChangedAt": iso(order.status_changed_at)})
    return out


@router.get("/orders", name="admin_orders_list")
async def list_orders(status: str = "", q: str = "", session: AsyncSession = Depends(get_session),
                      ctx: StaffContext = Depends(desk)) -> JSONResponse:
    """?status= one of ORDER_STATUSES or 'open' (new/preparing/ready); ?q= order number (JB-00012 / 12) or the last
    4 digits of the phone."""
    stmt = select(m.Order, m.OrderContact).outerjoin(m.OrderContact, m.OrderContact.order_id == m.Order.id)
    if status == "open":
        stmt = stmt.where(m.Order.status.in_(("new", "preparing", "ready")))
    elif status:
        if status not in ORDER_STATUSES:
            return invalid({"status": "unknown"})
        stmt = stmt.where(m.Order.status == status)
    q = q.strip()
    if q:
        if _LAST4.match(q):
            stmt = stmt.where(m.OrderContact.phone.like(f"%{q}"))
        elif _NUMBER.match(q) or q.isdigit():
            digits = q.split("-")[-1]
            stmt = stmt.where(m.Order.number == f"JB-{int(digits):05d}")
        else:
            return invalid({"q": "format"})
    rows = (await session.execute(stmt.order_by(m.Order.id.desc()).limit(LIST_LIMIT))).all()
    counts = dict((await session.execute(select(m.Order.status, func.count()).group_by(m.Order.status))).all())
    lines = await _first_lines(session, [o.id for o, _ in rows])
    items = []
    for o, c in rows:
        first, count = lines.get(o.id, (None, 0))
        items.append({**_order_row(o, c, False), "firstItem": first, "itemCount": count})
    return admin_json({"items": items, "counts": {s: counts.get(s, 0) for s in ORDER_STATUSES}})


async def _first_lines(session: AsyncSession, order_ids: list[int]) -> dict[int, tuple[Any, int]]:
    """For the list rows: the first line's title (i18n dict) and how many lines each order has."""
    out: dict[int, tuple[Any, int]] = {}
    if not order_ids:
        return out
    rows = (await session.execute(select(m.OrderItem.order_id, m.OrderItem.title)
                                  .where(m.OrderItem.order_id.in_(order_ids)).order_by(m.OrderItem.id))).all()
    for order_id, title in rows:
        first, count = out.get(order_id, (title, 0))
        out[order_id] = (first, count + 1)
    return out


async def _order_by_number(session: AsyncSession, number: str) -> Optional[m.Order]:
    if not _NUMBER.match(number):
        return None
    return (await session.execute(select(m.Order).where(m.Order.number == number.upper())
                                  .execution_options(populate_existing=True))).scalar_one_or_none()


async def _order_detail(session: AsyncSession, order: m.Order) -> dict[str, Any]:
    contact = (await session.execute(select(m.OrderContact).where(m.OrderContact.order_id == order.id))
               ).scalar_one_or_none()
    view = await order_view(session, order)
    allowed = [to for to, froms in ORDER_FLOW.items() if order.status in froms]
    return {**_order_row(order, contact, True), "items": view["items"], "subtotal": order.subtotal,
            "discountTotal": order.discount_total, "deliveryFee": order.delivery_fee, "next": allowed}


@router.get("/orders/{number}", name="admin_order_detail")
async def order_detail(number: str, session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(desk)) -> JSONResponse:
    order = await _order_by_number(session, number)
    return admin_json(await _order_detail(session, order)) if order else not_found()


@router.post("/orders/{number}/status", name="admin_order_status", dependencies=[Depends(same_origin_json)])
async def order_status(number: str, request: Request, session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(desk)) -> JSONResponse:
    target = (await read_body(request)).get("to")
    if target not in ORDER_FLOW:
        return invalid({"to": "unknown"})
    order = await _order_by_number(session, number)
    if order is None:
        return not_found()
    result = await change_order_status(session, order.id, target, ctx.staff_id)
    order = await _order_by_number(session, number)
    assert order is not None
    body = await _order_detail(session, order)
    if not result.changed:
        return admin_json({"error": "transition", "order": body}, 409)
    return admin_json(body)


# --------------------------------------------------------------------------- course applications

def _lead_row(app: m.CourseApplication, course_title: Any) -> dict[str, Any]:
    return {"id": app.id, "course": course_title, "name": app.name, "phone": app.phone, "comment": app.comment,
            "lang": app.lang, "status": app.status, "createdAt": iso(app.created_at),
            "next": [to for to, froms in COURSE_FLOW.items() if app.status in froms]}


@router.get("/course-applications", name="admin_leads_list")
async def list_leads(status: str = "", session: AsyncSession = Depends(get_session),
                     ctx: StaffContext = Depends(desk)) -> JSONResponse:
    stmt = select(m.CourseApplication, m.Course.title).join(m.Course, m.Course.id == m.CourseApplication.course_id)
    if status:
        if status not in ("new", *COURSE_FLOW):
            return invalid({"status": "unknown"})
        stmt = stmt.where(m.CourseApplication.status == status)
    rows = (await session.execute(stmt.order_by(m.CourseApplication.id.desc()).limit(LIST_LIMIT))).all()
    return admin_json({"items": [_lead_row(a, t) for a, t in rows]})


@router.post("/course-applications/{app_id}/status", name="admin_lead_status",
             dependencies=[Depends(same_origin_json)])
async def lead_status(app_id: int, request: Request, session: AsyncSession = Depends(get_session),
                      ctx: StaffContext = Depends(desk)) -> JSONResponse:
    target = (await read_body(request)).get("to")
    if target not in COURSE_FLOW:
        return invalid({"to": "unknown"})
    result = await change_lead_status(session, app_id, target, ctx.staff_id)
    if result.old is None:
        return not_found()
    row = (await session.execute(select(m.CourseApplication, m.Course.title)
                                 .join(m.Course, m.Course.id == m.CourseApplication.course_id)
                                 .where(m.CourseApplication.id == app_id)
                                 .execution_options(populate_existing=True))).one()
    body = _lead_row(*row)
    return admin_json(body) if result.changed else admin_json({"error": "transition", "item": body}, 409)


# --------------------------------------------------------------------------- reviews

reviewers = require_role(OWNER, MANAGER, MASTER)


def _review_scope(ctx: StaffContext, stmt: Any) -> Any:
    if ctx.is_master:
        return stmt.where(m.Review.target_kind == "master", m.Review.master_id == ctx.master_id)
    return stmt


def _review_row(r: m.Review, author: Optional[str], master: Optional[str], product: Optional[str]) -> dict[str, Any]:
    return {"id": r.id, "targetKind": r.target_kind, "master": master, "product": product, "author": author,
            "rating": r.rating, "text": r.text, "reply": r.reply, "hidden": r.hidden, "createdAt": iso(r.created_at),
            "updatedAt": iso(r.updated_at)}


def _review_query() -> Any:
    return (select(m.Review, m.Customer.name, m.Master.name, m.Product.slug)
            .join(m.Customer, m.Customer.id == m.Review.customer_id)
            .outerjoin(m.Master, m.Master.id == m.Review.master_id)
            .outerjoin(m.Product, m.Product.id == m.Review.product_id))


@router.get("/reviews", name="admin_reviews_list")
async def list_reviews(session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(reviewers)) -> JSONResponse:
    rows = (await session.execute(_review_scope(ctx, _review_query()).order_by(m.Review.id.desc())
                                  .limit(LIST_LIMIT))).all()
    return admin_json({"items": [_review_row(*row) for row in rows]})


async def _review_locked(session: AsyncSession, ctx: StaffContext, review_id: int) -> Optional[m.Review]:
    stmt = _review_scope(ctx, select(m.Review).where(m.Review.id == review_id))
    return (await session.execute(stmt.with_for_update().execution_options(populate_existing=True))
            ).scalar_one_or_none()


async def _review_answer(session: AsyncSession, review_id: int) -> JSONResponse:
    row = (await session.execute(_review_query().where(m.Review.id == review_id)
                                 .execution_options(populate_existing=True))).one()
    return admin_json(_review_row(*row))


@router.post("/reviews/{review_id}/reply", name="admin_review_reply", dependencies=[Depends(same_origin_json)])
async def review_reply(review_id: int, request: Request, session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(reviewers)) -> JSONResponse:
    body = await read_body(request)
    try:
        text = clean_long_text(body.get("text"), REPLY_MAX) or None  # "" removes the reply
    except Bad as bad:
        return invalid({"text": bad.code})
    review = await _review_locked(session, ctx, review_id)
    if review is None:
        await session.rollback()
        return not_found()
    if review.reply != text:
        await audit.write(session, ctx.staff_id, "reply", "review", review.id,
                          {"reply": {"from": review.reply, "to": text}})
        await session.execute(update(m.Review).where(m.Review.id == review.id).values(
            reply=text, replied_by=ctx.staff_id if text else None, updated_at=func.clock_timestamp()))
    await session.commit()
    return await _review_answer(session, review_id)


@router.post("/reviews/{review_id}/hide", name="admin_review_hide", dependencies=[Depends(same_origin_json)])
async def review_hide(review_id: int, request: Request, session: AsyncSession = Depends(get_session),
                      ctx: StaffContext = Depends(reviewers)) -> JSONResponse:
    try:
        hidden = clean_bool((await read_body(request)).get("hidden"))
    except Bad as bad:
        return invalid({"hidden": bad.code})
    review = await _review_locked(session, ctx, review_id)
    if review is None:
        await session.rollback()
        return not_found()
    if review.hidden != hidden:
        await audit.write(session, ctx.staff_id, "hide" if hidden else "show", "review", review.id,
                          {"hidden": {"from": review.hidden, "to": hidden}})
        await session.execute(update(m.Review).where(m.Review.id == review.id).values(
            hidden=hidden, updated_at=func.clock_timestamp()))
    await session.commit()
    return await _review_answer(session, review_id)
