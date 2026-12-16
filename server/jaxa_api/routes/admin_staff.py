"""Staff management (owner only, stage 7). A new staff member is picked from customers who logged in to the site in
the last 7 days (name + masked phone: nobody types Telegram ids). Removing = deactivating. The last active owner can
be neither removed nor demoted (the admin never locks itself out)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..services import audit
from .admin_common import (
    MASTER, OWNER, ALL_STAFF, StaffContext, admin_json, invalid, iso, is_stale, not_found, read_body, require_role,
    stale,
)
from .guard import same_origin_json
from .me import mask_phone

router = APIRouter(prefix="/api/admin")
owner_only = require_role(OWNER)
CANDIDATE_DAYS = 7
PERSONAL = frozenset({"name"})


def _row(s: m.Staff) -> dict[str, Any]:
    return {"id": s.id, "name": s.name, "role": s.role, "masterId": s.master_id, "active": s.active,
            "updatedAt": iso(s.updated_at)}


async def _owners_locked(session: AsyncSession) -> list[int]:
    """Ids of active owners, row-locked: two owners removing each other at once cannot both succeed."""
    return list((await session.execute(select(m.Staff.id).where(m.Staff.role == OWNER, m.Staff.active.is_(True))
                                       .order_by(m.Staff.id).with_for_update())).scalars())


async def _master_ok(session: AsyncSession, master_id: Any) -> bool:
    if isinstance(master_id, bool) or not isinstance(master_id, int):
        return False
    return (await session.execute(select(m.Master.id).where(m.Master.id == master_id))).first() is not None


@router.get("/staff", name="admin_staff_list")
async def list_staff(session: AsyncSession = Depends(get_session),
                     ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    rows = (await session.execute(select(m.Staff).order_by(m.Staff.active.desc(), m.Staff.sort, m.Staff.id))).scalars()
    return admin_json({"items": [_row(s) for s in rows]})


@router.get("/staff/candidates", name="admin_staff_candidates")
async def candidates(session: AsyncSession = Depends(get_session),
                     ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    since = datetime.now(timezone.utc) - timedelta(days=CANDIDATE_DAYS)
    active_tg = select(m.Staff.tg_id).where(m.Staff.active.is_(True))
    rows = (await session.execute(select(m.Customer).where(m.Customer.last_login_at >= since,
                                                           m.Customer.tg_id.not_in(active_tg))
                                  .order_by(m.Customer.last_login_at.desc()).limit(50))).scalars()
    return admin_json({"items": [{"customerId": c.id, "name": c.name, "phoneMasked": mask_phone(c.phone),
                                  "lastLoginAt": iso(c.last_login_at)} for c in rows]})


def _role_errors(role: Any, master_id: Any, master_ok: bool) -> dict[str, str]:
    if role not in ALL_STAFF:
        return {"role": "unknown"}
    if role == MASTER and not master_ok:
        return {"masterId": "required" if master_id is None else "not_found"}
    return {}


@router.post("/staff", name="admin_staff_add", dependencies=[Depends(same_origin_json)])
async def add_staff(request: Request, session: AsyncSession = Depends(get_session),
                    ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    body = await read_body(request)
    role, master_id = body.get("role"), body.get("masterId")
    errors = _role_errors(role, master_id, await _master_ok(session, master_id))
    customer = None
    if isinstance(body.get("customerId"), int) and not isinstance(body.get("customerId"), bool):
        customer = (await session.execute(select(m.Customer).where(m.Customer.id == body["customerId"]))
                    ).scalar_one_or_none()
    if customer is None:
        errors["customerId"] = "not_found"
    if errors:
        return invalid(errors)
    assert customer is not None
    master_id = master_id if role == MASTER else None
    name = (customer.name or "").strip() or "—"
    row = (await session.execute(select(m.Staff).where(m.Staff.tg_id == customer.tg_id).with_for_update())
           ).scalar_one_or_none()
    if row is not None and row.active:
        item = _row(row)  # before the rollback: it expires the row
        await session.rollback()
        return admin_json({"error": "already_staff", "item": item}, 409)
    if row is None:
        row = m.Staff(tg_id=customer.tg_id, name=name, role=role, master_id=master_id)
        session.add(row)
    else:  # a former staff member comes back
        row.name, row.role, row.master_id, row.active = name, role, master_id, True
        row.updated_at = func.clock_timestamp()
    await session.flush()
    await session.refresh(row)
    await audit.write(session, ctx.staff_id, "create", "staff", row.id,
                      {"name": name, "role": role, "masterId": master_id}, PERSONAL)
    out = _row(row)
    await session.commit()
    return admin_json(out, 201)


@router.patch("/staff/{staff_id}", name="admin_staff_update", dependencies=[Depends(same_origin_json)])
async def update_staff(staff_id: int, request: Request, session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    body = await read_body(request)
    owners = await _owners_locked(session)
    row = (await session.execute(select(m.Staff).where(m.Staff.id == staff_id).with_for_update()
                                 .execution_options(populate_existing=True))).scalar_one_or_none()
    if row is None:
        await session.rollback()
        return not_found()
    if is_stale(row.updated_at, body):
        await session.rollback()
        return stale()
    role = body.get("role", row.role)
    master_id = body.get("masterId", row.master_id) if role == MASTER else None
    active = body.get("active", row.active)
    errors = _role_errors(role, master_id, await _master_ok(session, master_id))
    if not isinstance(active, bool):
        errors["active"] = "type"
    if errors:
        await session.rollback()
        return invalid(errors)
    if row.id in owners and len(owners) == 1 and (role != OWNER or not active):
        await session.rollback()
        return admin_json({"error": "last_owner"}, 409)
    new = {"role": role, "masterId": master_id, "active": active}
    diff = audit.changes({"role": row.role, "masterId": row.master_id, "active": row.active}, new)
    if diff:
        row.role, row.master_id, row.active = role, master_id, active
        row.updated_at = func.clock_timestamp()
        await session.flush()
        await session.refresh(row)
        await audit.write(session, ctx.staff_id, "update", "staff", row.id, diff)
    out = _row(row)
    await session.commit()
    return admin_json(out)


@router.delete("/staff/{staff_id}", name="admin_staff_remove", dependencies=[Depends(same_origin_json)])
async def remove_staff(staff_id: int, session: AsyncSession = Depends(get_session),
                       ctx: StaffContext = Depends(owner_only)) -> JSONResponse:
    owners = await _owners_locked(session)
    row = (await session.execute(select(m.Staff).where(m.Staff.id == staff_id).with_for_update()
                                 .execution_options(populate_existing=True))).scalar_one_or_none()
    if row is None:
        await session.rollback()
        return not_found()
    if row.id in owners and len(owners) == 1:
        await session.rollback()
        return admin_json({"error": "last_owner"}, 409)
    if row.active:
        row.active = False
        row.updated_at = func.clock_timestamp()
        await session.flush()
        await session.refresh(row)
        await audit.write(session, ctx.staff_id, "deactivate", "staff", row.id, {"active": {"from": True, "to": False}})
    out = _row(row)
    await session.commit()
    return admin_json(out)
