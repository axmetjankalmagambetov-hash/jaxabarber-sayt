"""audit_log rows for every admin write (stage 7). Written in the caller's transaction (never committed here).
diff = changed fields only. Entities that hold people (staff, orders, course applications, legal/card settings) pass
PERSONAL: their name / phone / address / holder values become "***". A card number always keeps only its last 4
digits. A product's or master's public name is not personal and stays readable."""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models as m

PERSONAL = frozenset({"name", "phone", "address", "holder", "customerName", "contact"})
CARD_KEYS = frozenset({"number", "cardNumber"})


def _last4(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    digits = "".join(ch for ch in value if ch.isdigit())
    return "****" + digits[-4:] if digits else "***"


def mask(value: Any, key: Optional[str] = None, personal: frozenset[str] = frozenset()) -> Any:
    """A copy of value with card numbers and the given personal keys masked, at any depth."""
    if key in CARD_KEYS:
        return _last4(value)
    if key in personal and value is not None:
        return "***"
    if isinstance(value, dict):
        return {k: mask(v, k, personal) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(v, None, personal) for v in value]
    return value


def changes(old: dict[str, Any], new: dict[str, Any], personal: frozenset[str] = frozenset()) -> dict[str, Any]:
    """{field: {"from": a, "to": b}} for the fields whose value differs, masked."""
    out: dict[str, Any] = {}
    for key, value in new.items():
        before = old.get(key)
        if before != value:
            out[key] = {"from": mask(before, key, personal), "to": mask(value, key, personal)}
    return out


async def write(session: AsyncSession, staff_id: int, action: str, entity: str, entity_id: Any,
                diff: Optional[dict[str, Any]] = None, personal: frozenset[str] = frozenset()) -> None:
    await session.execute(insert(m.AuditLog).values(
        staff_id=staff_id, action=action, entity=entity, entity_id=None if entity_id is None else str(entity_id),
        diff=mask(diff, None, personal) if diff is not None else None))
