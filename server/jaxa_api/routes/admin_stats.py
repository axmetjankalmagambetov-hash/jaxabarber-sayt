"""GET /api/admin/stats?range=day|week|month: owner and manager (owner's decision, 2026-12-17)."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..services import stats
from .admin_common import MANAGER, OWNER, StaffContext, admin_json, invalid, require_role

router = APIRouter(prefix="/api/admin")


@router.get("/stats")
async def get_stats(range: str = "day", ctx: StaffContext = Depends(require_role(OWNER, MANAGER)),
                    session: AsyncSession = Depends(get_session)) -> JSONResponse:
    if range not in stats.RANGES:
        return invalid({"range": "format"})
    return admin_json(await stats.compute(session, range, datetime.now(timezone.utc)))
