"""POST /api/tg/webhook: updates of the sales bot from Telegram.

404 when the bot is off (no SALES_BOT_TOKEN); 403 unless the X-Telegram-Bot-Api-Secret-Token header equals
TG_WEBHOOK_SECRET (constant-time compare); 413 over 64 KB. Each update_id is handled once (Telegram retries).
After that the answer is always 200, so Telegram does not retry a request we already handled; errors are logged
by type only."""
from __future__ import annotations

import hmac
import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Settings
from ..db import get_session
from ..services.bot_handlers import handle_update
from ..services.telegram import TelegramClient

router = APIRouter(prefix="/api/tg")
log = logging.getLogger("jaxa_api.tg")
MAX_BODY = 64 * 1024
_SEEN = text("INSERT INTO tg_updates (update_id) VALUES (:id) ON CONFLICT DO NOTHING RETURNING update_id")
_client: Optional[TelegramClient] = None


def get_telegram(request: Request) -> TelegramClient:
    """One client per process (tests override this dependency)."""
    global _client
    if _client is None:
        _client = TelegramClient(request.app.state.settings.sales_bot_token)
    return _client


def _ok() -> JSONResponse:
    return JSONResponse({"ok": True}, status_code=200)


@router.post("/webhook", include_in_schema=False)
async def webhook(request: Request, session: AsyncSession = Depends(get_session),
                  client: TelegramClient = Depends(get_telegram)) -> JSONResponse:
    settings: Settings = request.app.state.settings
    if not settings.sales_bot_on:
        return JSONResponse({"error": "not_found"}, status_code=404)
    given = request.headers.get("x-telegram-bot-api-secret-token", "").encode("utf-8")
    if not hmac.compare_digest(given, settings.tg_webhook_secret.encode("utf-8")):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    body = await request.body()
    if len(body) > MAX_BODY:
        return JSONResponse({"error": "body_too_large"}, status_code=413)
    try:
        update = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return _ok()
    if not isinstance(update, dict) or not isinstance(update.get("update_id"), int):
        return _ok()
    try:
        first = (await session.execute(_SEEN, {"id": update["update_id"]})).first()
        await session.commit()
        if first is None:
            return _ok()  # a Telegram retry of an update we already handled
        await handle_update(session, client, settings, update)
    except Exception as exc:  # noqa: BLE001
        await session.rollback()
        log.error("webhook: %s", type(exc).__name__)
    return _ok()
