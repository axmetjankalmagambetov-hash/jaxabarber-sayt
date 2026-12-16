"""Shared parts of /api/admin/* (stage 7): who the staff member is (require_role), JSON answers, body reading,
optimistic locking and field validators. Every admin route declares require_role(); a test walks the app and fails
when one does not."""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Optional

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m
from ..config import get_settings
from ..db import get_session
from ..security import DEFAULT_HOSTS, media_host, safe_url
from .auth import current_customer

OWNER, MANAGER, MASTER = "owner", "manager", "master"
ALL_STAFF = (OWNER, MANAGER, MASTER)
LANGS = ("qq", "uz", "ru", "en")


@dataclass(frozen=True)
class StaffContext:
    staff_id: int
    role: str
    master_id: Optional[int]

    @property
    def is_master(self) -> bool:
        return self.role == MASTER


def require_role(*roles: str) -> Callable[..., Any]:
    """A dependency: the active staff member of this session with one of roles, else 401 (no session) / 403."""
    allowed = frozenset(roles)

    async def dependency(session: AsyncSession = Depends(get_session),
                         customer: Optional[m.Customer] = Depends(current_customer)) -> StaffContext:
        if customer is None:
            raise HTTPException(status_code=401)
        staff = (await session.execute(select(m.Staff).where(m.Staff.tg_id == customer.tg_id,
                                                             m.Staff.active.is_(True)))).scalar_one_or_none()
        if staff is None or staff.role not in allowed:
            raise HTTPException(status_code=403, detail="forbidden")
        return StaffContext(staff.id, staff.role, staff.master_id)

    dependency.admin_roles = allowed  # type: ignore[attr-defined]  (read by the route-walk test)
    return dependency


def admin_json(body: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(body, status_code=status, headers={"Cache-Control": "no-store"})


def not_found() -> JSONResponse:
    return admin_json({"error": "not_found"}, 404)


def invalid(fields: dict[str, str]) -> JSONResponse:
    return admin_json({"error": "validation", "fields": fields}, 422)


async def read_body(request: Request) -> dict[str, Any]:
    try:
        body = json.loads(await request.body() or b"{}")
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=400)
    if not isinstance(body, dict):
        raise HTTPException(status_code=400)
    return body


def iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value is not None else None


def is_stale(row_updated_at: datetime, body: dict[str, Any]) -> bool:
    """True when the client's updatedAt is missing or differs from the row's (someone saved in between)."""
    sent = body.get("updatedAt")
    if not isinstance(sent, str):
        return True
    try:
        return datetime.fromisoformat(sent.replace("Z", "+00:00")) != row_updated_at
    except ValueError:
        return True


def stale() -> JSONResponse:
    return admin_json({"error": "stale"}, 409)


# --------------------------------------------------------------------------- validators
# Each returns the clean value or raises Bad(code). "" for an optional field means "clear it" (None).

class Bad(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def clean_text(value: Any, max_len: int, *, required: bool = False) -> Optional[str]:
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise Bad("required")
        return None
    if not isinstance(value, str):
        raise Bad("type")
    text = " ".join(unicodedata.normalize("NFC", value).split())
    if len(text) > max_len:
        raise Bad("length")
    return text


def clean_long_text(value: Any, max_len: int) -> str:
    """Multi-line text (descriptions): line breaks kept, spaces inside each line collapsed."""
    if not isinstance(value, str):
        raise Bad("type")
    lines = [" ".join(line.split()) for line in unicodedata.normalize("NFC", value).replace("\r", "").split("\n")]
    text = "\n".join(lines).strip()
    if len(text) > max_len:
        raise Bad("length")
    return text


def clean_i18n(value: Any, max_len: int, *, required: bool = False, multiline: bool = False) -> Optional[dict]:
    """{qq, uz, ru, en}: every key present in the result (missing = ""); required = qq or uz not empty."""
    if value is None:
        if required:
            raise Bad("required")
        return None
    if not isinstance(value, dict) or any(k not in LANGS for k in value):
        raise Bad("type")
    out: dict[str, str] = {}
    for lang in LANGS:
        raw = value.get(lang, "")
        if raw is None:
            raw = ""
        out[lang] = clean_long_text(raw, max_len) if multiline else (clean_text(raw, max_len) or "")
    if required and not (out["qq"] or out["uz"]):
        raise Bad("required")
    if not any(out.values()):
        return None
    return out


def clean_i18n_list(value: Any, max_items: int = 20, max_len: int = 160) -> Optional[dict]:
    """{lang: [text, ...]} (specialties, course modules)."""
    if value is None:
        return None
    if not isinstance(value, dict) or any(k not in LANGS for k in value):
        raise Bad("type")
    out: dict[str, list[str]] = {}
    for lang in LANGS:
        items = value.get(lang) or []
        if not isinstance(items, list) or len(items) > max_items:
            raise Bad("type")
        out[lang] = [t for t in (clean_text(i, max_len) for i in items) if t]
    return out if any(out.values()) else None


def clean_int(value: Any, lo: int, hi: int, *, required: bool = False) -> Optional[int]:
    if value is None or value == "":
        if required:
            raise Bad("required")
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise Bad("type")
    if not lo <= value <= hi:
        raise Bad("range")
    return value


def clean_bool(value: Any) -> bool:
    if not isinstance(value, bool):
        raise Bad("type")
    return value


_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")


def clean_slug(value: Any) -> str:
    if not isinstance(value, str) or not _SLUG.match(value):
        raise Bad("slug")
    return value


def clean_url(value: Any) -> Optional[str]:
    """A stored link or image: same-site path or https on an allowed host (t.me, the media bucket)."""
    if value is None or value == "":
        return None
    hosts = set(DEFAULT_HOSTS) | {h for h in (media_host(get_settings().s3_public_base_url),) if h}
    url = safe_url(value, hosts)
    if url is None or len(url) > 500:
        raise Bad("url")
    return url


_TINT = re.compile(r"^[#a-zA-Z0-9(),.% -]{1,60}$")


def clean_tint(value: Any) -> Optional[str]:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not _TINT.match(value):
        raise Bad("format")
    return value


def clean_tags(value: Any, max_items: int = 20, max_len: int = 40) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > max_items:
        raise Bad("type")
    out = []
    for item in value:
        if not isinstance(item, str) or not _SLUG.match(item) or len(item) > max_len:
            raise Bad("format")
        if item not in out:
            out.append(item)
    return out
