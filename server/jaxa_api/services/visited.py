"""Did this Telegram user visit this master? Asked from the Navbat bot (bot docs/11-SITE-BRIDGE.md §2 + §3).

Signed call: POST {BOT_API_URL}/site/visited, body {"aud":"bot","path":"/site/visited","ts","nonce","tgId","slug"},
header X-Signature = hex HMAC-SHA256(BOT_SHARED_SECRET, raw body). Answer {"visited": bool}.
`tg_id` must come from the customer's verified login, never from the visitor (bot audit 2026-12-15).
Any error, a 3 s timeout or a missing setting = None ("try later"): never eligible by mistake.
Answers are cached for 10 minutes per (tg id, slug): the bot allows 60 signed calls a minute for everyone."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Callable, Optional

import httpx

from ..config import get_settings

log = logging.getLogger("jaxa_api")
PATH = "/site/visited"
TIMEOUT_S = 3.0
CACHE_S = 600
CACHE_MAX = 5000
MIN_SECRET = 32

_cache: dict[tuple[int, str], tuple[float, bool]] = {}


def sign(secret: str, raw: bytes) -> str:
    return hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()


def body(tg_id: int, slug: str, now: float) -> bytes:
    data = {"aud": "bot", "path": PATH, "ts": int(now), "nonce": secrets.token_hex(16), "tgId": tg_id, "slug": slug}
    return json.dumps(data, separators=(",", ":")).encode()


def clear_cache() -> None:
    _cache.clear()


async def visited(tg_id: int, slug: str, *, http: Optional[httpx.AsyncClient] = None,
                  clock: Callable[[], float] = time.time) -> Optional[bool]:
    """True / False from the bot; None when it cannot be asked or did not answer properly."""
    settings = get_settings()
    base = settings.bot_api_url.strip().rstrip("/")
    secret = settings.bot_shared_secret.strip()
    if not base.startswith("https://") and settings.app_env == "production":
        return None
    if not base or len(secret) < MIN_SECRET or not slug:
        return None
    now = clock()
    key = (tg_id, slug)
    hit = _cache.get(key)
    if hit and hit[0] > now:
        return hit[1]
    raw = body(tg_id, slug, now)
    headers = {"Content-Type": "application/json", "X-Signature": sign(secret, raw)}
    client = http or httpx.AsyncClient(timeout=TIMEOUT_S)
    try:
        resp = await client.post(base + PATH, content=raw, headers=headers, timeout=TIMEOUT_S)
        answer = resp.json().get("visited") if resp.status_code == 200 else None
    except (httpx.HTTPError, ValueError, AttributeError) as exc:
        log.warning("visited check failed (%s)", type(exc).__name__)
        return None
    finally:
        if http is None:
            await client.aclose()
    if not isinstance(answer, bool):
        log.warning("visited check: bot answered %s", resp.status_code)
        return None
    if len(_cache) >= CACHE_MAX:
        _cache.clear()
    _cache[key] = (now + CACHE_S, answer)
    return answer
