"""The logged-in customer's own data (stage 6A): profile, orders, favourites, addresses. Every query is filtered by
the session's customer id; another customer's rows answer 404, never 403 (no hint that they exist)."""
from __future__ import annotations

import json
import unicodedata
from typing import Any, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..services.bot_texts import LANGS
from ..services.orders import order_view
from .auth import current_customer
from .guard import same_origin_json

router = APIRouter(prefix="/api/me")
ORDERS_LIMIT = 50
ADDRESS_LIMIT = 5
MERGE_LIMIT = 100


def _json(body: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(body, status_code=status, headers={"Cache-Control": "no-store"})


UNAUTHORIZED = {"error": "unauthorized"}


def mask_phone(phone: Optional[str]) -> Optional[str]:
    if not phone:
        return None
    digits = phone.lstrip("+")
    if len(digits) == 12 and digits.startswith("998"):
        return f"+998 ** *** {digits[8:10]} {digits[10:]}"
    return "+" + digits[0] + "*" * (len(digits) - 3) + digits[-2:]


def _clean(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return " ".join(unicodedata.normalize("NFC", value).split())


async def _body(request: Request) -> dict[str, Any]:
    try:
        body = json.loads(await request.body() or b"{}")
    except (ValueError, UnicodeDecodeError):
        return {}
    return body if isinstance(body, dict) else {}


async def _role(session: AsyncSession, tg_id: int) -> str:
    role = (await session.execute(select(m.Staff.role).where(
        m.Staff.tg_id == tg_id, m.Staff.active.is_(True)))).scalar_one_or_none()
    return role or "customer"


async def _profile(session: AsyncSession, c: m.Customer) -> dict[str, Any]:
    return {"loggedIn": True, "name": c.name, "phone": c.phone, "phoneMasked": mask_phone(c.phone), "lang": c.lang or "qq",
            "role": await _role(session, c.tg_id)}


# --------------------------------------------------------------------------- profile

@router.get("")
async def me(session: AsyncSession = Depends(get_session),
             customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:  # 200, not 401: the site asks on every page load (no red line in the browser console)
        return _json({"loggedIn": False})
    return _json(await _profile(session, customer))


@router.patch("", dependencies=[Depends(same_origin_json)])
async def patch_me(request: Request, session: AsyncSession = Depends(get_session),
                   customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    body, errors = await _body(request), {}
    if "name" in body:
        name = _clean(body["name"])
        if name is None or not 2 <= len(name) <= 60:
            errors["name"] = "length"
        else:
            customer.name = name
    if "lang" in body:
        if body["lang"] not in LANGS:
            errors["lang"] = "unknown"
        else:
            customer.lang = body["lang"]
    if errors:
        await session.rollback()
        return _json({"error": "validation", "fields": errors}, 422)
    await session.commit()
    return _json(await _profile(session, customer))


# --------------------------------------------------------------------------- orders

@router.get("/orders")
async def my_orders(session: AsyncSession = Depends(get_session),
                    customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    rows = (await session.execute(select(m.Order).where(m.Order.customer_id == customer.id)
                                  .order_by(m.Order.id.desc()).limit(ORDERS_LIMIT))).scalars().all()
    return _json({"orders": [await order_view(session, o) for o in rows]})


# --------------------------------------------------------------------------- favourites

async def _fav_slugs(session: AsyncSession, customer_id: int) -> list[str]:
    return list((await session.execute(
        select(m.Product.slug).join(m.Favorite, m.Favorite.product_id == m.Product.id)
        .where(m.Favorite.customer_id == customer_id).order_by(m.Favorite.created_at, m.Product.slug))).scalars())


async def _product_ids(session: AsyncSession, slugs: list[str]) -> list[int]:
    return list((await session.execute(select(m.Product.id).where(
        m.Product.slug.in_(slugs), m.Product.active.is_(True)))).scalars())


async def _add_favs(session: AsyncSession, customer_id: int, ids: list[int]) -> None:
    if ids:
        await session.execute(pg_insert(m.Favorite).values(
            [{"customer_id": customer_id, "product_id": pid} for pid in ids]).on_conflict_do_nothing())


@router.get("/favorites")
async def favourites(session: AsyncSession = Depends(get_session),
                     customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    return _json({"slugs": await _fav_slugs(session, customer.id)})


@router.put("/favorites/{slug}", dependencies=[Depends(same_origin_json)])
async def add_favourite(slug: str, session: AsyncSession = Depends(get_session),
                        customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    ids = await _product_ids(session, [slug[:100]])
    if not ids:
        return _json({"error": "not_found"}, 404)
    await _add_favs(session, customer.id, ids)
    await session.commit()
    return _json({"ok": True})


@router.delete("/favorites/{slug}", dependencies=[Depends(same_origin_json)])
async def remove_favourite(slug: str, session: AsyncSession = Depends(get_session),
                           customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    pid = select(m.Product.id).where(m.Product.slug == slug[:100]).scalar_subquery()
    await session.execute(delete(m.Favorite).where(m.Favorite.customer_id == customer.id,
                                                   m.Favorite.product_id == pid))
    await session.commit()
    return _json({"ok": True})


@router.post("/favorites/merge", dependencies=[Depends(same_origin_json)])
async def merge_favourites(request: Request, session: AsyncSession = Depends(get_session),
                           customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    """The browser's saved favourites, once after login. Unknown slugs are skipped."""
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    slugs = (await _body(request)).get("slugs")
    if not isinstance(slugs, list) or len(slugs) > MERGE_LIMIT or not all(isinstance(s, str) for s in slugs):
        return _json({"error": "validation", "fields": {"slugs": "format"}}, 422)
    await _add_favs(session, customer.id, await _product_ids(session, sorted({s[:100] for s in slugs})))
    await session.commit()
    return _json({"slugs": await _fav_slugs(session, customer.id)})


# --------------------------------------------------------------------------- addresses

def _address(a: m.Address) -> dict[str, Any]:
    return {"id": a.id, "label": a.label, "text": a.text}


@router.get("/addresses")
async def addresses(session: AsyncSession = Depends(get_session),
                    customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    rows = (await session.execute(select(m.Address).where(m.Address.customer_id == customer.id)
                                  .order_by(m.Address.id))).scalars().all()
    return _json({"addresses": [_address(a) for a in rows]})


@router.post("/addresses", dependencies=[Depends(same_origin_json)])
async def add_address(request: Request, session: AsyncSession = Depends(get_session),
                      customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    body = await _body(request)
    text_, label = _clean(body.get("text")), _clean(body.get("label")) if body.get("label") is not None else None
    errors = {}
    if text_ is None or not 5 <= len(text_) <= 200:
        errors["text"] = "length"
    if body.get("label") is not None and (label is None or len(label) > 40):
        errors["label"] = "length"
    if errors:
        return _json({"error": "validation", "fields": errors}, 422)
    await session.execute(select(m.Customer.id).where(m.Customer.id == customer.id).with_for_update())
    count = (await session.execute(select(func.count()).select_from(m.Address).where(
        m.Address.customer_id == customer.id))).scalar_one()
    if count >= ADDRESS_LIMIT:
        await session.rollback()
        return _json({"error": "limit", "limit": ADDRESS_LIMIT}, 409)
    row = m.Address(customer_id=customer.id, label=label or None, text=text_)
    session.add(row)
    await session.commit()
    return _json(_address(row), 201)


@router.delete("/addresses/{address_id}", dependencies=[Depends(same_origin_json)])
async def remove_address(address_id: int, session: AsyncSession = Depends(get_session),
                         customer: Optional[m.Customer] = Depends(current_customer)) -> JSONResponse:
    if customer is None:
        return _json(UNAUTHORIZED, 401)
    gone = (await session.execute(delete(m.Address).where(m.Address.id == address_id,
                                                          m.Address.customer_id == customer.id)
                                  .returning(m.Address.id))).scalar_one_or_none()
    await session.commit()
    return _json({"ok": True}) if gone else _json({"error": "not_found"}, 404)
