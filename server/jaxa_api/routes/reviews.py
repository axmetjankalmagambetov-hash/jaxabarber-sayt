"""Product reviews (stage 6A). Writing needs login and a delivered own order with the product (directly or inside a
bundle); one review per product. Public names are short ("Aziz V."). Master reviews come in stage 6B."""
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


async def _product_id(session: AsyncSession, slug: str) -> Optional[int]:
    return (await session.execute(select(m.Product.id).where(m.Product.slug == slug[:100]))).scalar_one_or_none()


async def can_review_product(session: AsyncSession, customer_id: int, product_id: int) -> bool:
    in_bundle = select(m.BundleItem.bundle_id).where(m.BundleItem.product_id == product_id)
    return bool((await session.execute(select(exists().where(
        m.OrderItem.order_id == m.Order.id, m.Order.customer_id == customer_id, m.Order.status == "delivered",
        or_(m.OrderItem.product_id == product_id, m.OrderItem.bundle_id.in_(in_bundle)))))).scalar())


async def _reviewed(session: AsyncSession, customer_id: int, product_id: int) -> bool:
    return bool((await session.execute(select(exists().where(
        m.Review.customer_id == customer_id, m.Review.product_id == product_id)))).scalar())


@router.get("/reviews")
async def list_reviews(target: str = "", slug: str = "", session: AsyncSession = Depends(get_session),
                       customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if target != "product" or not slug:
        return _json({"error": "validation"}, 422)
    pid = await _product_id(session, slug)
    if pid is None:
        return _json({"error": "not_found"}, 404)
    visible = (m.Review.product_id == pid, m.Review.target_kind == "product", m.Review.hidden.is_(False))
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
        reviewed = await _reviewed(session, customer.id, pid)
        body["mine"] = {"canReview": not reviewed and await can_review_product(session, customer.id, pid),
                        "reviewed": reviewed}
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
    if body.get("target") != "product":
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
    pid = await _product_id(session, slug)
    if pid is None:
        return _json({"error": "not_found"}, 404)
    if not await hit(session, f"review:{customer.id}", WRITE_LIMIT, WRITE_WINDOW_S):
        await session.commit()
        return _json({"error": "rate_limited"}, 429)
    await session.commit()
    if await _reviewed(session, customer.id, pid):
        return _json({"error": "already_reviewed"}, 409)
    if not await can_review_product(session, customer.id, pid):
        return _json({"error": "not_eligible"}, 403)
    row = m.Review(customer_id=customer.id, target_kind="product", product_id=pid, rating=rating, text=text_)
    session.add(row)
    try:
        await session.commit()
    except IntegrityError:  # a parallel second review
        await session.rollback()
        return _json({"error": "already_reviewed"}, 409)
    return _json({"id": row.id}, 201)
