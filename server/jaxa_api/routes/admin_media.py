"""POST /api/admin/media: one photo as the raw request body (image/jpeg|png|webp, <= 4 MB). Staff only (masters
upload their works' photos). The picture is re-encoded (services/media.py) and stored as two WebP files."""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..db import get_session
from ..services import media, storage
from ..services.ratelimit import hit
from .admin_common import ALL_STAFF, StaffContext, admin_json, invalid, require_role
from .guard import same_origin_image

router = APIRouter(prefix="/api/admin")
LIMIT, WINDOW_S = 30, 600


async def _read_capped(request: Request, cap: int) -> bytes | None:
    """The body, or None once it passes cap (a missing or false Content-Length cannot get round the limit)."""
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > cap:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("/media", dependencies=[Depends(same_origin_image)])
async def upload(request: Request, ctx: StaffContext = Depends(require_role(*ALL_STAFF)),
                 session: AsyncSession = Depends(get_session)) -> JSONResponse:
    if not get_settings().media_on:
        return admin_json({"error": "storage_off"}, 503)
    allowed = await hit(session, f"media:{ctx.staff_id}", LIMIT, WINDOW_S)
    await session.commit()
    if not allowed:
        return admin_json({"error": "rate_limited"}, 429)
    raw = await _read_capped(request, media.MAX_BYTES)
    if raw is None:
        return invalid({"file": "size"})
    try:
        files = await asyncio.to_thread(media.clean_photo, raw)
    except media.MediaError as err:
        return invalid({"file": err.code})
    keys = media.new_keys()
    try:
        await asyncio.gather(*(storage.put(keys[w], files[w]) for w in media.WIDTHS))
    except Exception:  # noqa: BLE001  (bucket down or keys wrong: no details, they may name the bucket)
        return admin_json({"error": "storage_failed"}, 502)
    return admin_json({"key": keys[1600], "url480": storage.public_url(keys[480]),
                       "url1600": storage.public_url(keys[1600])}, 201)
