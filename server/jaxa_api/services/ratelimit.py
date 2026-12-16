"""Fixed-window rate limiter kept in Postgres (works with several app instances, no Redis).

    allowed = await hit(session, client_key(request, "order"), limit=5, window_s=600)
"""
from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta, timezone

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings

CLEANUP_CHANCE = 0.01  # 1 call in 100 deletes windows older than a day
_HIT = text(
    "INSERT INTO rate_limits (key, window_start, count) VALUES (:key, :start, 1) "
    "ON CONFLICT (key, window_start) DO UPDATE SET count = rate_limits.count + 1 RETURNING count"
)
_CLEANUP = text("DELETE FROM rate_limits WHERE window_start < :cutoff")


def window_start(now: datetime, window_s: int) -> datetime:
    epoch = int(now.timestamp())
    return datetime.fromtimestamp(epoch - epoch % window_s, tz=timezone.utc)


async def hit(session: AsyncSession, key: str, limit: int, window_s: int, now: datetime | None = None) -> bool:
    """Count one request for key in the current window. True = allowed (count <= limit)."""
    now = now or datetime.now(timezone.utc)
    count = (await session.execute(_HIT, {"key": key, "start": window_start(now, window_s)})).scalar_one()
    if random.random() < CLEANUP_CHANCE:
        await session.execute(_CLEANUP, {"cutoff": now - timedelta(days=1)})
    return count <= limit


def client_ip(request: Request) -> str:
    """The client IP from the host's header only (TRUSTED_IP_HEADER); the socket address as a last resort."""
    header = get_settings().trusted_ip_header.lower()
    value = request.headers.get(header, "").split(",")[0].strip()
    return value or (request.client.host if request.client else "unknown")


def client_key(request: Request, scope: str) -> str:
    """scope + ':' + 16 hex chars of sha256(SESSION_SECRET + ip). The raw IP is never stored."""
    digest = hashlib.sha256((get_settings().session_secret + client_ip(request)).encode("utf-8")).hexdigest()
    return f"{scope}:{digest[:16]}"


async def count_of(session: AsyncSession, key: str, window_s: int, now: datetime | None = None) -> int:
    """The current window's count for key, without counting this call."""
    now = now or datetime.now(timezone.utc)
    row = await session.execute(text("SELECT count FROM rate_limits WHERE key = :key AND window_start = :start"),
                                {"key": key, "start": window_start(now, window_s)})
    return int(row.scalar_one_or_none() or 0)
