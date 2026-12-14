"""Public read routes: /api/health and /api/catalog."""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..db import get_engine, get_session
from ..security import media_host
from ..serializers import catalog_payload

log = logging.getLogger("jaxa_api")
router = APIRouter(prefix="/api")

HEALTH_TIMEOUT_S = 3.0
CATALOG_CACHE = "public, max-age=0, s-maxage=60, stale-while-revalidate=300"


async def _ping() -> None:
    async with get_engine().connect() as conn:
        await conn.execute(text("select 1"))


@router.get("/health")
async def health() -> JSONResponse:
    version = get_settings().git_sha or "dev"
    try:
        await asyncio.wait_for(_ping(), timeout=HEALTH_TIMEOUT_S)
    except Exception as exc:  # noqa: BLE001  (any failure = database down; log the type only)
        log.warning("health: database check failed (%s)", type(exc).__name__)
        return JSONResponse({"ok": False, "db": "down"}, status_code=503, headers={"Cache-Control": "no-store"})
    return JSONResponse({"ok": True, "db": "ok", "version": version}, headers={"Cache-Control": "no-store"})


@router.get("/catalog")
async def catalog(request: Request, session: AsyncSession = Depends(get_session)) -> Response:
    payload = await catalog_payload(session, media_host(get_settings().s3_public_base_url))
    etag = f'"{payload["version"]}"'
    headers = {"ETag": etag, "Cache-Control": CATALOG_CACHE}
    if etag in [t.strip() for t in request.headers.get("if-none-match", "").split(",")]:
        return Response(status_code=304, headers=headers)
    return JSONResponse(payload, headers=headers)
