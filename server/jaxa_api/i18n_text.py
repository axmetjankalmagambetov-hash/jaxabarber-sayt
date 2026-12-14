"""Pick one language out of a multilingual jsonb value."""
from __future__ import annotations

from typing import Any, Optional

FALLBACK = ("qq", "uz")


def pick(text: Optional[dict[str, Any]], lang: str) -> str:
    """text[lang], else qq, else uz, else "" (empty strings count as missing)."""
    if not text:
        return ""
    for key in (lang, *FALLBACK):
        value = text.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""
