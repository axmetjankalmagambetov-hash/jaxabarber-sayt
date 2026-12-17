"""Product photos beyond the main one, and the 360° spin (stage 7 A3). Owner and manager.
GET  /api/admin/products/{id}/media            -> {gallery: [url...], spin: {base, count} | null}
PUT  /api/admin/products/{id}/gallery          {photos: [url...]}  (<= 4 links on the media bucket, in order)
POST /api/admin/products/{id}/spin             {frames: [36 base64 frames]}  -> stores 2 x 36 WebP, replaces the spin
DELETE /api/admin/products/{id}/spin           -> the product shows its photos again (files stay in the bucket)"""
from __future__ import annotations

import asyncio
from typing import Any, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import get_settings
from ..db import get_session
from ..services import audit, media, spin, storage
from ..services.ratelimit import hit
from .admin_common import (
    MANAGER, OWNER, Bad, StaffContext, admin_json, clean_url, invalid, not_found, read_body, require_role,
)
from .guard import same_origin_json

router = APIRouter(prefix="/api/admin")
staff = require_role(OWNER, MANAGER)
MAX_GALLERY = 4
SPIN_LIMIT, SPIN_WINDOW_S = 10, 600


async def _product(session: AsyncSession, pid: int) -> Optional[m.Product]:
    return await session.get(m.Product, pid)


async def media_of(session: AsyncSession, pid: int) -> dict[str, Any]:
    rows = (await session.execute(select(m.ProductMedia).where(m.ProductMedia.product_id == pid)
                                  .order_by(m.ProductMedia.sort, m.ProductMedia.id))).scalars().all()
    spin_row = next((r for r in rows if r.kind == "spin"), None)
    return {"gallery": [r.path for r in rows if r.kind == "gallery"],
            "spin": {"base": spin_row.path, "count": spin.FRAMES} if spin_row else None}


@router.get("/products/{pid}/media")
async def get_media(pid: int, ctx: StaffContext = Depends(staff),
                    session: AsyncSession = Depends(get_session)) -> JSONResponse:
    if await _product(session, pid) is None:
        return not_found()
    return admin_json(await media_of(session, pid))


@router.put("/products/{pid}/gallery", dependencies=[Depends(same_origin_json)])
async def put_gallery(pid: int, request: Request, ctx: StaffContext = Depends(staff),
                      session: AsyncSession = Depends(get_session)) -> JSONResponse:
    if await _product(session, pid) is None:
        return not_found()
    body = await read_body(request)
    photos = body.get("photos")
    if not isinstance(photos, list) or len(photos) > MAX_GALLERY:
        return invalid({"photos": "count"})
    try:
        clean = [clean_url(p) for p in photos]
    except Bad as err:
        return invalid({"photos": err.code})
    if any(p is None for p in clean):
        return invalid({"photos": "url"})
    before = await media_of(session, pid)
    await session.execute(delete(m.ProductMedia).where(m.ProductMedia.product_id == pid,
                                                       m.ProductMedia.kind == "gallery"))
    for i, path in enumerate(clean):
        session.add(m.ProductMedia(product_id=pid, kind="gallery", path=path, sort=i))
    await audit.write(session, ctx.staff_id, "update", "product_gallery", pid,
                      {"gallery": {"from": len(before["gallery"]), "to": len(clean)}})
    await session.commit()
    return admin_json(await media_of(session, pid))


@router.post("/products/{pid}/spin", dependencies=[Depends(same_origin_json)])
async def post_spin(pid: int, request: Request, ctx: StaffContext = Depends(staff),
                    session: AsyncSession = Depends(get_session)) -> JSONResponse:
    if not get_settings().media_on:
        return admin_json({"error": "storage_off"}, 503)
    if await _product(session, pid) is None:
        return not_found()
    allowed = await hit(session, f"spin:{ctx.staff_id}", SPIN_LIMIT, SPIN_WINDOW_S)
    await session.commit()
    if not allowed:
        return admin_json({"error": "rate_limited"}, 429)
    body = await read_body(request)
    try:
        files = await asyncio.to_thread(spin.clean_frames, body.get("frames"))
    except media.MediaError as err:
        return invalid({"frames": err.code})
    base = spin.new_base()
    try:
        for size, frames in files.items():
            await asyncio.gather(*(storage.put(spin.frame_key(base, size, n), data) for n, data in enumerate(frames)))
    except Exception:  # noqa: BLE001  (bucket down or keys wrong: no details)
        return admin_json({"error": "storage_failed"}, 502)
    await session.execute(delete(m.ProductMedia).where(m.ProductMedia.product_id == pid, m.ProductMedia.kind == "spin"))
    session.add(m.ProductMedia(product_id=pid, kind="spin", path=storage.public_url(base), sort=0))
    await audit.write(session, ctx.staff_id, "update", "product_spin", pid, {"spin": {"from": None, "to": base}})
    await session.commit()
    return admin_json(await media_of(session, pid), 201)


@router.delete("/products/{pid}/spin", dependencies=[Depends(same_origin_json)])
async def delete_spin(pid: int, ctx: StaffContext = Depends(staff),
                      session: AsyncSession = Depends(get_session)) -> JSONResponse:
    if await _product(session, pid) is None:
        return not_found()
    await session.execute(delete(m.ProductMedia).where(m.ProductMedia.product_id == pid, m.ProductMedia.kind == "spin"))
    await audit.write(session, ctx.staff_id, "delete", "product_spin", pid)
    await session.commit()
    return admin_json(await media_of(session, pid))
