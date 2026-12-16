"""Site settings (owner only, stage 7): GET all editable keys, PUT one key. Each key has its own validator; a PUT
sends only that key's editable fields and they are merged into the stored value (internal fields such as the salon
slug stay). payment_card replaces the env vars of stage 5b (null = card transfers off)."""
from __future__ import annotations

import re
from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..security import DEFAULT_HOSTS, safe_url
from ..seed import LEGAL_KEYS
from ..services import audit
from ..services.payment_card import KEY as CARD_KEY
from ..services.payment_card import payment_card
from .admin_common import (
    OWNER, Bad, StaffContext, admin_json, clean_bool, clean_i18n, clean_int, clean_text, invalid, not_found,
    read_body, require_role,
)
from .guard import same_origin_json

router = APIRouter(prefix="/api/admin")
owner_only = require_role(OWNER)
_PHONE = re.compile(r"^\+998\d{9}$")
_INSTAGRAM = re.compile(r"^https://(www\.)?instagram\.com/[A-Za-z0-9._]{1,30}/?$")
MAX_MONEY = 100_000_000


def _phone(v: Any) -> Optional[str]:
    if v is None or v == "":
        return None
    if not isinstance(v, str):
        raise Bad("type")
    digits = "+" + "".join(ch for ch in v if ch.isdigit())
    if not _PHONE.match(digits):
        raise Bad("format")
    return digits


def _map(v: Any) -> Optional[dict[str, float]]:
    if v is None:
        return None
    if not isinstance(v, dict) or set(v) != {"lat", "lon"}:
        raise Bad("type")
    lat, lon = v["lat"], v["lon"]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in (lat, lon)):
        raise Bad("type")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise Bad("range")
    return {"lat": float(lat), "lon": float(lon)}


def _instagram(v: Any) -> Optional[str]:
    if v is None or v == "":
        return None
    if not isinstance(v, str) or not _INSTAGRAM.match(v):
        raise Bad("format")
    return v


def _tme(v: Any) -> Optional[str]:
    if v is None or v == "":
        return None
    url = safe_url(v, DEFAULT_HOSTS)
    if url is None or not url.startswith("https://t.me/") or len(url) > 200:
        raise Bad("url")
    return url


def _fee(v: Any) -> Optional[int]:
    return clean_int(v, 0, MAX_MONEY)


# key -> {field: validator}; personal = audit-masked fields
SCHEMAS: dict[str, dict[str, Callable[[Any], Any]]] = {
    "salon": {
        "name": lambda v: clean_text(v, 60, required=True),
        "address": lambda v: clean_i18n(v, 120),
        "hours": lambda v: clean_text(v, 40),
        "phone": _phone,
        "map": _map,
        "instagram": _instagram,
        "booking_url": _tme,
        "shop_url": _tme,
    },
    "delivery": {"fee": _fee, "free_threshold": _fee, "enabled": clean_bool},
    "legal": {key: (lambda v: clean_text(v, 160)) for key in LEGAL_KEYS},
    "low_stock_threshold": {"value": lambda v: clean_int(v, 0, 1000, required=True)},
}
PERSONAL = {"legal": frozenset({"address", "phone"}), CARD_KEY: frozenset({"holder"})}
SCALAR_KEYS = frozenset({"low_stock_threshold"})  # stored as a bare value, sent as {"value": x}
DEFAULT_LOW_STOCK = 3


async def _value(session: AsyncSession, key: str) -> Any:
    row = (await session.execute(select(m.Setting.value).where(m.Setting.key == key))).first()
    return row[0] if row else None


async def _all(session: AsyncSession) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, schema in SCHEMAS.items():
        stored = await _value(session, key)
        if key in SCALAR_KEYS:
            out[key] = {"value": stored if stored is not None else DEFAULT_LOW_STOCK}
        else:
            stored = stored if isinstance(stored, dict) else {}
            out[key] = {f: stored.get(f) for f in schema}
    out[CARD_KEY] = await payment_card(session)
    return out


@router.get("/settings", name="admin_settings_all")
async def all_settings(session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    return admin_json(await _all(session))


async def _store(session: AsyncSession, key: str, value: Any, staff_id: int) -> None:
    await session.execute(pg_insert(m.Setting).values(key=key, value=value, updated_by=staff_id)
                          .on_conflict_do_update(index_elements=[m.Setting.key],
                                                 set_={"value": value, "updated_by": staff_id,
                                                       "updated_at": func.clock_timestamp()}))


def _clean_card(body: dict[str, Any]) -> tuple[Optional[dict[str, str]], dict[str, str]]:
    """{"card": null} turns transfers off; {"card": {"number", "holder"}} sets the card."""
    if "card" not in body:
        return None, {"card": "required"}
    card = body["card"]
    if card is None:
        return None, {}
    if not isinstance(card, dict):
        return None, {"card": "type"}
    errors: dict[str, str] = {}
    number = card.get("number")
    digits = "".join(ch for ch in number if ch.isdigit()) if isinstance(number, str) else ""
    if len(digits) != 16 or (isinstance(number, str) and re.search(r"[^\d\s-]", number)):
        errors["number"] = "format"
    try:
        holder = clean_text(card.get("holder"), 60, required=True)
    except Bad as bad:
        errors["holder"], holder = bad.code, None
    return ({"number": digits, "holder": holder} if not errors else None), errors


@router.put("/settings/{key}", name="admin_settings_put", dependencies=[Depends(same_origin_json)])
async def put_setting(key: str, request: Request, session: AsyncSession = Depends(get_session),
                      ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    body = await read_body(request)
    if key == CARD_KEY:
        card, errors = _clean_card(body)
        if errors:
            return invalid(errors)
        before = await payment_card(session)
        if before != card:
            await _store(session, CARD_KEY, card, ctx.staff_id)
            await audit.write(session, ctx.staff_id, "update", "setting", CARD_KEY,
                              {"card": {"from": before, "to": card}}, PERSONAL[CARD_KEY])
        await session.commit()
        return admin_json({"card": await payment_card(session)})
    schema = SCHEMAS.get(key)
    if schema is None:
        return not_found()
    unknown = {f: "not_allowed" for f in body if f not in schema}
    clean: dict[str, Any] = {}
    errors = dict(unknown)
    for field, check in schema.items():
        if field not in body:
            continue
        try:
            clean[field] = check(body[field])
        except Bad as bad:
            errors[field] = bad.code
    if errors:
        return invalid(errors)
    stored = await _value(session, key)
    if key in SCALAR_KEYS:
        before, after = {"value": stored}, clean
        new_value: Any = clean.get("value", stored)
    else:
        base = stored if isinstance(stored, dict) else {}
        before = {f: base.get(f) for f in clean}
        after = clean
        new_value = {**base, **clean}
    diff = audit.changes(before, after, PERSONAL.get(key, frozenset()))
    if diff:
        await _store(session, key, new_value, ctx.staff_id)
        await audit.write(session, ctx.staff_id, "update", "setting", key, diff)
    await session.commit()
    return admin_json((await _all(session))[key])
