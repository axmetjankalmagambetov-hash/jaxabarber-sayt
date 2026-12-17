"""Checks every public POST passes before it touches the database (CSRF defence for a login-free form):
JSON body only (a plain HTML form cannot send it) and an Origin header equal to SITE_URL."""
from __future__ import annotations

import re

from fastapi import HTTPException, Request

from ..config import Settings, get_settings

_LOCAL_ORIGIN = re.compile(r"^http://(127\.0\.0\.1|localhost)(:\d{1,5})?$")


def origin_allowed(origin: str, settings: Settings) -> bool:
    """SITE_URL's origin only. Local origins (127.0.0.1 / localhost) only when APP_ENV=local, or when SITE_URL is
    empty outside production (tests, a first local run). Production without SITE_URL refuses every POST."""
    if not origin:
        return False
    site = settings.site_url.strip().rstrip("/")
    if site and origin == site:
        return True
    local_ok = settings.app_env == "local" or (not site and settings.app_env != "production")
    return local_ok and bool(_LOCAL_ORIGIN.match(origin))


async def same_origin_json(request: Request) -> None:
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415)
    if not origin_allowed(request.headers.get("origin", ""), get_settings()):
        raise HTTPException(status_code=403)


IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


async def same_origin_image(request: Request) -> None:
    """Admin photo uploads (stage 7): the raw picture is the body (no multipart parser), Origin = SITE_URL."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type not in IMAGE_TYPES:
        raise HTTPException(status_code=415)
    if not origin_allowed(request.headers.get("origin", ""), get_settings()):
        raise HTTPException(status_code=403)
