"""Reviews of products (stage 6A) and masters (stage 6B). Writing needs login; one review per target.
Product: a delivered own order with the product (directly or inside a bundle). Master: the Navbat bot says this
customer's Telegram account has a completed visit at the master's bot business (`services/visited.py`); a master not
connected in the bot cannot be reviewed yet. Public names are short ("Aziz V.")."""
from __future__ import annotations

import json
import unicodedata
from typing import Any, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import exists, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..services.ratelimit import hit
from ..services.visited import visited
from .auth import current_customer
from .guard import same_origin_json

router = APIRouter(prefix="/api")
LIST_LIMIT = 50
TEXT_MAX = 1000
WRITE_LIMIT, WRITE_WINDOW_S = 10, 3600


def _json(body: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(body, status_code=status, headers={"Cache-Control": "no-store"})


def short_name(name: Optional[str]) -> str:
    words = (name or "").split()
    if not words:
        return "—"
    return words[0] + (" " + words[1][0] + "." if len(words) > 1 else "")


TARGETS = ("product", "master")


async def _product_id(session: AsyncSession, slug: str) -> Optional[int]:
    return (await session.execute(select(m.Product.id).where(m.Product.slug == slug[:100]))).scalar_one_or_none()


async def _master(session: AsyncSession, slug: str) -> Optional[m.Master]:
    return (await session.execute(select(m.Master).where(m.Master.slug == slug[:100], m.Master.active.is_(True)))
            ).scalar_one_or_none()


async def _target(session: AsyncSession, target: str, slug: str) -> tuple[Optional[int], Optional[m.Master]]:
    """(id of the product or master, the master row for target=master); id None = not found."""
    if target == "product":
        return await _product_id(session, slug), None
    master = await _master(session, slug)
    return (master.id if master else None), master


def _column(target: str) -> Any:
    return m.Review.product_id if target == "product" else m.Review.master_id


async def can_review_master(customer: m.Customer, master: m.Master) -> Optional[bool]:
    """None = the bot could not be asked (the site says "try later")."""
    if not master.bot_slug:
        return False
    return await visited(customer.tg_id, master.bot_slug)


async def can_review_product(session: AsyncSession, customer_id: int, product_id: int) -> bool:
    in_bundle = select(m.BundleItem.bundle_id).where(m.BundleItem.product_id == product_id)
    return bool((await session.execute(select(exists().where(
        m.OrderItem.order_id == m.Order.id, m.Order.customer_id == customer_id, m.Order.status == "delivered",
        or_(m.OrderItem.product_id == product_id, m.OrderItem.bundle_id.in_(in_bundle)))))).scalar())


async def _reviewed(session: AsyncSession, customer_id: int, target: str, target_id: int) -> bool:
    return bool((await session.execute(select(exists().where(
        m.Review.customer_id == customer_id, m.Review.target_kind == target, _column(target) == target_id)))).scalar())


@router.get("/reviews")
async def list_reviews(target: str = "", slug: str = "", session: AsyncSession = Depends(get_session),
                       customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if target not in TARGETS or not slug:
        return _json({"error": "validation"}, 422)
    tid, master = await _target(session, target, slug)
    if tid is None:
        return _json({"error": "not_found"}, 404)
    visible = (_column(target) == tid, m.Review.target_kind == target, m.Review.hidden.is_(False))
    count, avg = (await session.execute(select(func.count(), func.avg(m.Review.rating)).where(*visible))).one()
    rows = (await session.execute(select(m.Review, m.Customer.name).join(m.Customer, m.Customer.id == m.Review.customer_id)
                                  .where(*visible).order_by(m.Review.created_at.desc(), m.Review.id.desc())
                                  .limit(LIST_LIMIT))).all()
    body: dict[str, Any] = {
        "reviews": [{"id": r.id, "name": short_name(name), "rating": r.rating, "text": r.text, "reply": r.reply,
                     "date": r.created_at.date().isoformat()} for r, name in rows],
        "count": count, "average": round(float(avg), 1) if avg is not None else None,
    }
    if customer is not None:
        reviewed = await _reviewed(session, customer.id, target, tid)
        mine: dict[str, Any] = {"canReview": False, "reviewed": reviewed}
        if not reviewed and target == "product":
            mine["canReview"] = await can_review_product(session, customer.id, tid)
        elif not reviewed and master is not None:
            await session.commit()  # no transaction held open while the bot answers (up to 3 s)
            answer = await can_review_master(customer, master)
            mine["canReview"] = bool(answer)
            mine["checkFailed"] = answer is None
        body["mine"] = mine
    return _json(body)


@router.post("/reviews", dependencies=[Depends(same_origin_json)])
async def post_review(request: Request, session: AsyncSession = Depends(get_session),
                      customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json({"error": "unauthorized"}, 401)
    try:
        body = json.loads(await request.body())
    except (ValueError, UnicodeDecodeError):
        body = None
    if not isinstance(body, dict):
        return _json({"error": "validation", "fields": {"body": "format"}}, 422)
    errors: dict[str, str] = {}
    target = body.get("target")
    if target not in TARGETS:
        errors["target"] = "unsupported"
    rating = body.get("rating")
    if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
        errors["rating"] = "range"
    raw = body.get("text", "")
    text_ = unicodedata.normalize("NFC", raw).strip() if isinstance(raw, str) else None
    if text_ is None or len(text_) > TEXT_MAX:
        errors["text"] = "length"
    slug = body.get("slug")
    if not isinstance(slug, str) or not slug:
        errors["slug"] = "required"
    if errors:
        return _json({"error": "validation", "fields": errors}, 422)
    tid, master = await _target(session, target, slug)
    if tid is None:
        return _json({"error": "not_found"}, 404)
    if not await hit(session, f"review:{customer.id}", WRITE_LIMIT, WRITE_WINDOW_S):
        await session.commit()
        return _json({"error": "rate_limited"}, 429)
    await session.commit()
    if await _reviewed(session, customer.id, target, tid):
        return _json({"error": "already_reviewed"}, 409)
    if target == "product":
        eligible: Optional[bool] = await can_review_product(session, customer.id, tid)
    else:
        await session.commit()
        eligible = await can_review_master(customer, master)
    if eligible is None:
        return _json({"error": "bot_unavailable"}, 503)
    if not eligible:
        return _json({"error": "not_eligible"}, 403)
    row = m.Review(customer_id=customer.id, target_kind=target, rating=rating, text=text_,
                   **({"product_id": tid} if target == "product" else {"master_id": tid}))
    session.add(row)
    try:
        await session.commit()
    except IntegrityError:  # a parallel second review
        await session.rollback()
        return _json({"error": "already_reviewed"}, 409)
    return _json({"id": row.id}, 201)
