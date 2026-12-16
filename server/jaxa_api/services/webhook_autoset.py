"""At startup on Livops: tell Telegram this server's webhook address, using the token and secret the server itself
holds, so the secret Telegram sends back always matches (no hand-typed second copy). Logs only "ok" or an error code."""
from __future__ import annotations

import logging
from typing import Optional

from ..config import Settings
from .telegram import TelegramClient

log = logging.getLogger("jaxa_api.webhook")


def should_set(settings: Settings) -> bool:
    return (settings.app_env == "production" and settings.sales_bot_on
            and settings.api_public_url.strip().startswith("https://"))


async def set_own_webhook(settings: Settings, client: Optional[TelegramClient] = None) -> bool:
    own = client is None
    client = client or TelegramClient(settings.sales_bot_token)
    try:
        url = settings.api_public_url.strip().rstrip("/") + "/api/tg/webhook"
        res = await client.set_webhook(url, settings.tg_webhook_secret)
    finally:
        if own:
            await client.aclose()
    if res.ok:
        log.warning("webhook: set ok")
    else:
        log.warning("webhook: set failed (%s)", res.error)
    return res.ok
