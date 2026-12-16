"""GET /api/site-config: what the forms need besides the catalog. Answers even when the database is down
(then delivery fee and legal facts are null, and the site shows "narxi kelishiladi" / "[...]")."""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import select

from .. import models as m
from ..config import get_settings
from ..db import get_engine
from ..seed import LEGAL_KEYS

log = logging.getLogger("jaxa_api")
router = APIRouter(prefix="/api")
DB_TIMEOUT_S = 3.0


async def _settings() -> dict[str, Any]:
    async with get_engine().connect() as conn:
        rows = await conn.execute(select(m.Setting.key, m.Setting.value).where(m.Setting.key.in_(("delivery", "legal"))))
        return {key: value for key, value in rows}


def _card() -> Optional[dict[str, str]]:
    """The card for transfers (stage 5b), number grouped by 4; None when PAY_CARD_NUMBER is empty."""
    settings = get_settings()
    if not settings.card_on:
        return None
    digits = settings.card_digits
    return {"number": " ".join(digits[i:i + 4] for i in range(0, len(digits), 4)),
            "holder": settings.pay_card_holder.strip()}


@router.get("/site-config")
async def site_config() -> JSONResponse:
    try:
        values = await asyncio.wait_for(_settings(), timeout=DB_TIMEOUT_S)
    except Exception as exc:  # noqa: BLE001
        log.warning("site-config: database read failed (%s)", type(exc).__name__)
        values = {}
    delivery = values.get("delivery") or {}
    legal = values.get("legal") or {}
    body = {
        "testMode": get_settings().app_env != "production",
        "deliveryFee": delivery.get("fee"),
        "freeDeliveryThreshold": delivery.get("free_threshold"),
        "deliveryEnabled": delivery.get("enabled", True),
        "legal": {key: legal.get(key) for key in LEGAL_KEYS},
        "card": _card(),
    }
    return JSONResponse(body, headers={"Cache-Control": "no-store"})
