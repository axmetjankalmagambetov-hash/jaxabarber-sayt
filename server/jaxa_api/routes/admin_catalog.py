"""Catalog editing (stage 7): masters, their services and works, products, categories, bundles, courses.

One generic path for every kind, driven by FIELDS: list (inactive rows included), create, partial update with
optimistic locking (updatedAt), deactivate (no hard delete). A master sees and edits only rows of his own master
(scope enforced in SQL: another master's row answers 404). Every write leaves one audit_log row. Bundle prices are
never accepted: they are computed (serializers.bundle_prices). /api/catalog's ETag is a hash of its content, so any
change here changes it."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..serializers import bundle_prices
from ..services import audit
from .admin_common import (
    MANAGER, MASTER, OWNER, Bad, StaffContext, admin_json, clean_bool, clean_i18n, clean_i18n_list, clean_int,
    clean_slug, clean_tags, clean_text, clean_tint, clean_url, invalid, iso, is_stale, not_found, read_body,
    require_role, stale,
)
from .guard import same_origin_json

router = APIRouter(prefix="/api/admin")
MAX_MONEY = 100_000_000  # so'm
_MXIK = "0123456789"


def _money(v: Any, required: bool = False) -> Optional[int]:
    return clean_int(v, 0, MAX_MONEY, required=required)


def _rating(v: Any) -> Optional[Decimal]:
    if v is None or v == "":
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise Bad("type")
    try:
        value = Decimal(str(v)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise Bad("type")
    if not Decimal(0) <= value <= Decimal(5):
        raise Bad("range")
    return value


def _mxik(v: Any) -> Optional[str]:
    if v is None or v == "":
        return None
    if not isinstance(v, str) or len(v) != 17 or any(c not in _MXIK for c in v):
        raise Bad("format")
    return v


def _category_kind(v: Any) -> str:
    if v not in ("product", "work"):
        raise Bad("type")
    return v


@dataclass(frozen=True)
class F:
    api: str
    col: str
    clean: Callable[[Any], Any]
    required: bool = False
    create_only: bool = False
    owner_only: bool = False  # sample flags, ratings, bot links: the owner decides
    master_edit: bool = True  # False: a master may not set it on his own rows
    ref: Optional[tuple[Any, Optional[str]]] = None  # (model, category kind) for id references


def _t(n: int) -> Callable[[Any], Any]:
    return lambda v: clean_text(v, n)


def _i(n: int, multiline: bool = False) -> Callable[[Any], Any]:
    return lambda v: clean_i18n(v, n, multiline=multiline)


def _int(lo: int, hi: int) -> Callable[[Any], Any]:
    return lambda v: clean_int(v, lo, hi)


def _id(v: Any) -> Optional[int]:
    return clean_int(v, 1, 2**62)


SORT = F("sort", "sort", _int(0, 10_000), master_edit=False)
ACTIVE = F("active", "active", clean_bool, master_edit=False)
SAMPLE = F("sample", "sample", clean_bool, owner_only=True, master_edit=False)
SLUG = F("slug", "slug", clean_slug, required=True, create_only=True)


@dataclass(frozen=True)
class Kind:
    name: str
    model: Any
    fields: tuple[F, ...]
    roles: tuple[str, ...]
    scope_col: Optional[str] = None  # column compared with the master's own id
    master_can_create: bool = False
    extra: tuple[str, ...] = field(default_factory=tuple)  # handled by the kind's own code (bundle items)
    read_roles: tuple[str, ...] = ()  # extra roles that may only list the rows (masters pick a work category)


KINDS: dict[str, Kind] = {k.name: k for k in (
    Kind("masters", m.Master, (
        SLUG,
        F("name", "name", lambda v: clean_text(v, 80), required=True),
        SAMPLE,
        F("badgeType", "badge_type", _t(20), master_edit=False),
        F("experienceYears", "experience_years", _int(0, 80)),
        F("rating", "rating", _rating, owner_only=True, master_edit=False),
        F("avatar", "avatar", clean_url),
        F("monogram", "monogram", _t(4)),
        F("tint", "tint", clean_tint),
        F("schedule", "schedule", _t(80)),
        F("role", "role", _i(80)),
        F("bio", "bio", _i(600, multiline=True)),
        F("specialties", "specialties", clean_i18n_list),
        F("botSlug", "bot_slug", lambda v: None if v in (None, "") else clean_slug(v), owner_only=True,
          master_edit=False),
        F("startingPrice", "starting_price", _money),
        SORT, ACTIVE,
    ), (OWNER, MASTER), scope_col="id"),
    Kind("services", m.MasterService, (
        F("masterId", "master_id", _id, required=True, ref=(m.Master, None)),
        F("name", "name", lambda v: clean_i18n(v, 80, required=True), required=True),
        F("minutes", "minutes", lambda v: clean_int(v, 1, 600, required=True), required=True),
        F("price", "price", lambda v: _money(v, True), required=True),
        F("botServiceId", "bot_service_id", _id, owner_only=True, master_edit=False),
        F("sort", "sort", _int(0, 10_000)),
        F("active", "active", clean_bool),
    ), (OWNER, MASTER), scope_col="master_id", master_can_create=True),
    Kind("works", m.MasterWork, (
        SLUG,
        F("masterId", "master_id", _id, ref=(m.Master, None)),
        F("categoryId", "category_id", _id, required=True, ref=(m.Category, "work")),
        F("productId", "product_id", _id, ref=(m.Product, None)),
        F("title", "title", lambda v: clean_i18n(v, 80, required=True), required=True),
        F("description", "description", _i(600, multiline=True)),
        F("image", "image", clean_url),
        F("durationMin", "duration_min", _int(1, 600)),
        SAMPLE,
        F("sort", "sort", _int(0, 10_000)),
        F("active", "active", clean_bool),
    ), (OWNER, MASTER), scope_col="master_id", master_can_create=True),
    Kind("products", m.Product, (
        SLUG,
        F("categoryId", "category_id", _id, required=True, ref=(m.Category, "product")),
        F("collections", "collections", clean_tags),
        F("hairTypes", "hair_types", clean_tags),
        SAMPLE,
        F("price", "price", lambda v: _money(v, True), required=True),
        F("oldPrice", "old_price", _money),
        F("stockCount", "stock_count", lambda v: clean_int(v, 0, 100_000) or 0),
        F("volume", "volume", _t(40)),
        F("tint", "tint", clean_tint),
        F("image", "image", clean_url),
        F("name", "name", lambda v: clean_i18n(v, 80, required=True), required=True),
        F("description", "description", _i(600, multiline=True)),
        F("notes", "notes", _i(160)),
        F("mxikCode", "mxik_code", _mxik),
        F("packageCode", "package_code", _t(40)),
        F("vatPercent", "vat_percent", _int(0, 100)),
        SORT, ACTIVE,
    ), (OWNER, MANAGER)),
    Kind("categories", m.Category, (
        F("kind", "kind", _category_kind, required=True, create_only=True),
        SLUG,
        F("name", "name", _i(40)),
        F("tint", "tint", clean_tint),
        SORT, ACTIVE,
    ), (OWNER, MANAGER), read_roles=(MASTER,)),
    Kind("bundles", m.Bundle, (
        SLUG,
        SAMPLE,
        F("discountPct", "discount_pct", lambda v: clean_int(v, 0, 90) or 0),
        F("tint", "tint", clean_tint),
        F("title", "title", lambda v: clean_i18n(v, 80, required=True), required=True),
        F("subtitle", "subtitle", _i(600, multiline=True)),
        SORT, ACTIVE,
    ), (OWNER, MANAGER), extra=("items",)),
    Kind("courses", m.Course, (
        SLUG,
        SAMPLE,
        F("mentorMasterId", "mentor_master_id", _id, ref=(m.Master, None)),
        F("price", "price", lambda v: _money(v, True), required=True),
        F("oldPrice", "old_price", _money),
        F("lessonsCount", "lessons_count", _int(1, 500)),
        F("duration", "duration", _i(40)),
        F("format", "format", _i(80)),
        F("level", "level", _i(40)),
        F("certificate", "certificate", clean_bool),
        F("cover", "cover", clean_url),
        F("title", "title", lambda v: clean_i18n(v, 80, required=True), required=True),
        F("description", "description", _i(600, multiline=True)),
        F("modules", "modules", clean_i18n_list),
        SORT, ACTIVE,
    ), (OWNER, MANAGER)),
)}

IGNORED_KEYS = frozenset({"id", "updatedAt", "createdAt"})  # read-only fields a client may echo back


def _plain(value: Any) -> Any:
    if isinstance(value, Decimal):
        return f"{value:.1f}"
    if isinstance(value, list):
        return list(value)
    return value


def row_json(kind: Kind, row: Any) -> dict[str, Any]:
    out = {"id": row.id, "updatedAt": iso(row.updated_at), "createdAt": iso(row.created_at)}
    for f in kind.fields:
        out[f.api] = _plain(getattr(row, f.col))
    return out


async def _bundle_extra(session: AsyncSession, bundle: m.Bundle) -> dict[str, Any]:
    rows = (await session.execute(select(m.BundleItem.product_id, m.BundleItem.qty, m.Product.price)
                                  .join(m.Product, m.Product.id == m.BundleItem.product_id)
                                  .where(m.BundleItem.bundle_id == bundle.id).order_by(m.BundleItem.sort))).all()
    original, price = bundle_prices([(p, q) for _, q, p in rows], bundle.discount_pct)
    return {"items": [{"productId": pid, "qty": q} for pid, q, _ in rows], "originalPrice": original, "price": price}


async def _full(session: AsyncSession, kind: Kind, row: Any) -> dict[str, Any]:
    out = row_json(kind, row)
    if kind.name == "bundles":
        out.update(await _bundle_extra(session, row))
    return out


def _scoped(kind: Kind, ctx: StaffContext, stmt: Any) -> Any:
    if ctx.is_master and kind.scope_col:
        return stmt.where(getattr(kind.model, kind.scope_col) == ctx.master_id)
    return stmt


async def _ref_ok(session: AsyncSession, ref: tuple[Any, Optional[str]], value: int) -> bool:
    model, cat_kind = ref
    stmt = select(model.id).where(model.id == value)
    if cat_kind:
        stmt = stmt.where(model.kind == cat_kind)
    return (await session.execute(stmt)).first() is not None


async def _clean_body(session: AsyncSession, kind: Kind, ctx: StaffContext, body: dict[str, Any], *,
                      creating: bool) -> tuple[dict[str, Any], dict[str, str]]:
    """{column: value} of the fields sent (all required ones when creating) and {apiName: error}."""
    known = {f.api for f in kind.fields} | set(kind.extra) | IGNORED_KEYS
    errors = {k: "not_allowed" for k in body if k not in known}
    values: dict[str, Any] = {}
    for f in kind.fields:
        if f.api not in body:
            if creating and f.required and not (ctx.is_master and f.col == kind.scope_col):
                errors[f.api] = "required"
            continue
        if f.create_only and not creating:
            errors[f.api] = "not_allowed"
            continue
        if (f.owner_only and ctx.role != OWNER) or (ctx.is_master and not f.master_edit):
            errors[f.api] = "forbidden"
            continue
        try:
            value = f.clean(body[f.api])
            if f.required and value is None:
                raise Bad("required")
            if f.ref and value is not None and not await _ref_ok(session, f.ref, value):
                raise Bad("not_found")
        except Bad as bad:
            errors[f.api] = bad.code
            continue
        values[f.col] = value
    if ctx.is_master and kind.scope_col and kind.scope_col != "id":
        if values.get(kind.scope_col, ctx.master_id) != ctx.master_id:
            errors["masterId"] = "scope"
        if creating:
            values[kind.scope_col] = ctx.master_id
    return values, errors


async def _slug_taken(session: AsyncSession, kind: Kind, values: dict[str, Any]) -> bool:
    if "slug" not in values:
        return False
    stmt = select(kind.model.id).where(kind.model.slug == values["slug"])
    if kind.name == "categories":
        stmt = stmt.where(kind.model.kind == values.get("kind"))
    return (await session.execute(stmt)).first() is not None


async def _clean_items(session: AsyncSession, raw: Any) -> list[tuple[int, int]]:
    """Bundle items [{productId, qty}] -> [(product id, qty)]: 1..10 distinct existing products, qty 1..10."""
    if not isinstance(raw, list) or not 1 <= len(raw) <= 10:
        raise Bad("count")
    out: list[tuple[int, int]] = []
    for item in raw:
        if not isinstance(item, dict):
            raise Bad("type")
        pid, qty = _id(item.get("productId")), clean_int(item.get("qty", 1), 1, 10)
        if pid is None or qty is None or any(pid == p for p, _ in out):
            raise Bad("type")
        if not await _ref_ok(session, (m.Product, None), pid):
            raise Bad("not_found")
        out.append((pid, qty))
    return out


async def _save_items(session: AsyncSession, bundle_id: int, items: list[tuple[int, int]]) -> None:
    await session.execute(delete(m.BundleItem).where(m.BundleItem.bundle_id == bundle_id))
    await session.execute(insert(m.BundleItem).values([
        {"bundle_id": bundle_id, "product_id": pid, "qty": qty, "sort": i} for i, (pid, qty) in enumerate(items)]))


def _api_values(kind: Kind, values: dict[str, Any]) -> dict[str, Any]:
    by_col = {f.col: f.api for f in kind.fields}
    return {by_col[c]: _plain(v) for c, v in values.items()}


def _register(kind: Kind) -> None:
    roles = require_role(*kind.roles)
    read = require_role(*kind.roles, *kind.read_roles) if kind.read_roles else roles
    entity = kind.name

    @router.get(f"/{entity}", name=f"admin_{entity}_list")
    async def list_rows(session: AsyncSession = Depends(get_session),
                        ctx: StaffContext = Depends(read)) -> JSONResponse:
        stmt = _scoped(kind, ctx, select(kind.model)).order_by(kind.model.sort, kind.model.id)
        rows = (await session.execute(stmt)).scalars().all()
        return admin_json({"items": [await _full(session, kind, r) for r in rows]})

    @router.post(f"/{entity}", name=f"admin_{entity}_create", dependencies=[Depends(same_origin_json)])
    async def create_row(request: Request, session: AsyncSession = Depends(get_session),
                         ctx: StaffContext = Depends(roles)) -> JSONResponse:
        if ctx.is_master and not kind.master_can_create:
            return admin_json({"error": "forbidden"}, 403)
        body = await read_body(request)
        values, errors = await _clean_body(session, kind, ctx, body, creating=True)
        items: list[tuple[int, int]] = []
        if "items" in kind.extra:
            try:
                items = await _clean_items(session, body.get("items"))
            except Bad as bad:
                errors["items"] = bad.code
        if errors:
            return invalid(errors)
        if await _slug_taken(session, kind, values):
            return admin_json({"error": "slug_taken"}, 409)
        row = kind.model(**values)
        session.add(row)
        await session.flush()
        if items:
            await _save_items(session, row.id, items)
        await session.refresh(row)
        diff = _api_values(kind, values) | ({"items": [list(i) for i in items]} if items else {})
        await audit.write(session, ctx.staff_id, "create", entity, row.id, diff)
        out = await _full(session, kind, row)
        await session.commit()
        return admin_json(out, 201)

    async def _locked(session: AsyncSession, ctx: StaffContext, row_id: int) -> Any:
        stmt = _scoped(kind, ctx, select(kind.model).where(kind.model.id == row_id))
        return (await session.execute(stmt.with_for_update().execution_options(populate_existing=True))
                ).scalar_one_or_none()

    @router.patch(f"/{entity}/{{row_id}}", name=f"admin_{entity}_update", dependencies=[Depends(same_origin_json)])
    async def update_row(row_id: int, request: Request, session: AsyncSession = Depends(get_session),
                         ctx: StaffContext = Depends(roles)) -> JSONResponse:
        body = await read_body(request)
        row = await _locked(session, ctx, row_id)
        if row is None:
            await session.rollback()
            return not_found()
        if is_stale(row.updated_at, body):
            await session.rollback()
            return stale()
        values, errors = await _clean_body(session, kind, ctx, body, creating=False)
        items: Optional[list[tuple[int, int]]] = None
        if "items" in kind.extra and "items" in body:
            try:
                items = await _clean_items(session, body["items"])
            except Bad as bad:
                errors["items"] = bad.code
        if errors:
            await session.rollback()
            return invalid(errors)
        before = {f.api: _plain(getattr(row, f.col)) for f in kind.fields}
        diff = audit.changes(before, _api_values(kind, values))
        if items is not None:
            old_items = (await _bundle_extra(session, row))["items"]
            new_items = [{"productId": p, "qty": q} for p, q in items]
            if old_items != new_items:
                await _save_items(session, row.id, items)
                diff["items"] = {"from": old_items, "to": new_items}
        if diff:
            for col, value in values.items():
                setattr(row, col, value)
            row.updated_at = func.clock_timestamp()
            await session.flush()
            await session.refresh(row)
            await audit.write(session, ctx.staff_id, "update", entity, row.id, diff)
        out = await _full(session, kind, row)
        await session.commit()
        return admin_json(out)

    @router.delete(f"/{entity}/{{row_id}}", name=f"admin_{entity}_deactivate",
                   dependencies=[Depends(same_origin_json)])
    async def deactivate_row(row_id: int, session: AsyncSession = Depends(get_session),
                             ctx: StaffContext = Depends(roles)) -> JSONResponse:
        if ctx.is_master and not kind.master_can_create:
            return admin_json({"error": "forbidden"}, 403)
        row = await _locked(session, ctx, row_id)
        if row is None:
            await session.rollback()
            return not_found()
        if kind.name == "categories" and row.active and await _category_in_use(session, row):
            await session.rollback()
            return admin_json({"error": "in_use"}, 409)
        if row.active:
            row.active = False
            row.updated_at = func.clock_timestamp()
            await session.flush()
            await session.refresh(row)
            await audit.write(session, ctx.staff_id, "deactivate", entity, row.id, {"active": {"from": True,
                                                                                                "to": False}})
        out = await _full(session, kind, row)
        await session.commit()
        return admin_json(out)


async def _category_in_use(session: AsyncSession, cat: m.Category) -> bool:
    model = m.Product if cat.kind == "product" else m.MasterWork
    return (await session.execute(select(model.id).where(model.category_id == cat.id, model.active.is_(True))
                                  .limit(1))).first() is not None


for _kind in KINDS.values():
    _register(_kind)


@router.get("/bundles/{row_id}/price", name="admin_bundle_price")
async def bundle_price(row_id: int, session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(require_role(OWNER, MANAGER))) -> JSONResponse:
    """The bundle's price by the shared rule (the admin form shows it; the client never sends a price)."""
    bundle = (await session.execute(select(m.Bundle).where(m.Bundle.id == row_id))).scalar_one_or_none()
    if bundle is None:
        return not_found()
    extra = await _bundle_extra(session, bundle)
    return admin_json({"discountPct": bundle.discount_pct, "originalPrice": extra["originalPrice"],
                       "price": extra["price"]})
