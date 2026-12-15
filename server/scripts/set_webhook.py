"""Tell Telegram where the sales bot lives (run once, after the API is on Livops and the env values are set).

    .venv\\Scripts\\python server\\scripts\\set_webhook.py

Reads SALES_BOT_TOKEN, TG_WEBHOOK_SECRET and API_PUBLIC_URL (the API's https origin) from the environment / .env and
calls setWebhook with API_PUBLIC_URL + /api/tg/webhook. Prints only "ok" or a short error code (never the token)."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jaxa_api.config import ConfigError, load_settings  # noqa: E402
from jaxa_api.services.telegram import TelegramClient  # noqa: E402


async def main() -> int:
    try:
        settings = load_settings()
    except ConfigError as exc:
        print(f"xato: {exc}")
        return 2
    base = settings.api_public_url.strip().rstrip("/")
    if not settings.sales_bot_on:
        print("xato: SALES_BOT_TOKEN yozilmagan")
        return 2
    if not base.startswith("https://"):
        print("xato: API_PUBLIC_URL https:// bilan boshlanishi kerak")
        return 2
    client = TelegramClient(settings.sales_bot_token)
    try:
        res = await client.set_webhook(f"{base}/api/tg/webhook", settings.tg_webhook_secret)
    finally:
        await client.aclose()
    print("ok" if res.ok else f"xato: {res.error}")
    return 0 if res.ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
