"""The card customers transfer money to (stage 5b, editable in the admin since stage 7).

The `payment_card` setting wins: {"number": 16 digits, "holder": text} = card on, null = card off (cash only).
No setting row yet = the old env vars PAY_CARD_NUMBER / PAY_CARD_HOLDER. A change shows on the site without a restart."""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import select

from .. import models as m
from ..config import get_settings

KEY = "payment_card"


def valid(value: Any) -> Optional[dict[str, str]]:
    if not isinstance(value, dict):
        return None
    number, holder = value.get("number"), value.get("holder")
    if not isinstance(number, str) or len(number) != 16 or not number.isdigit() or not isinstance(holder, str):
        return None
    return {"number": number, "holder": holder.strip()}


async def payment_card(db: Any) -> Optional[dict[str, str]]:
    """{"number": digits, "holder": text} or None. db = an AsyncSession or AsyncConnection."""
    row = (await db.execute(select(m.Setting.value).where(m.Setting.key == KEY))).first()
    if row is not None:
        return valid(row[0])
    settings = get_settings()
    if not settings.card_on:
        return None
    return {"number": settings.card_digits, "holder": settings.pay_card_holder.strip()}


def grouped(card: dict[str, str]) -> dict[str, str]:
    digits = card["number"]
    return {"number": " ".join(digits[i:i + 4] for i in range(0, len(digits), 4)), "holder": card["holder"]}
