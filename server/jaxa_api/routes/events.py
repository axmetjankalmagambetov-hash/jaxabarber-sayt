"""POST /api/events (stage 6A): page views and booking clicks for the admin's numbers. No IP, no user id, no cookie
read; slugs that do not exist are stored as null."""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..db import get_session
from ..services.bot_texts import LANGS
from ..services.ratelimit import client_key, hit
from .guard import same_origin_json

router = APIRouter(prefix="/api")
KINDS = ("page_view", "booking_click")
LIMIT, WINDOW_S = 60, 60
PATH_MAX = 200


async def _id(session: AsyncSession, model: Any, slug: Any) -> Optional[int]:
    if not isinstance(slug, str) or not slug:
        return None
    return (await session.execute(select(model.id).where(model.slug == slug[:100]))).scalar_one_or_none()


@router.post("/events", dependencies=[Depends(same_origin_json)])
async def post_event(request: Request, session: AsyncSession = Depends(get_session)) -> Response:
    try:
        body = json.loads(await request.body())
    except (ValueError, UnicodeDecodeError):
        body = None
    if not isinstance(body, dict) or body.get("kind") not in KINDS:
        return JSONResponse({"error": "validation"}, status_code=422)
    allowed = await hit(session, client_key(request, "event"), LIMIT, WINDOW_S)
    await session.commit()
    if not allowed:
        return JSONResponse({"error": "rate_limited"}, status_code=429)
    path = body.get("path")
    session.add(m.Event(kind=body["kind"], master_id=await _id(session, m.Master, body.get("masterSlug")),
                        product_id=await _id(session, m.Product, body.get("productSlug")),
                        path=path[:PATH_MAX] if isinstance(path, str) and path else None,
                        lang=body.get("lang") if body.get("lang") in LANGS else None))
    await session.commit()
    return Response(status_code=204)
