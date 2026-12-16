"""Booking links into the Navbat bot. A master connected there is his own business with his own slug
(bot docs/08-V2-PRODUCT.md §24); the site opens him with t.me/<bot>?start=s_<slug>_w (`_w` = came from the site)."""
from __future__ import annotations

import re
from typing import Optional

_BOT = re.compile(r"^[A-Za-z][A-Za-z0-9_]{4,31}$")
_SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")
_LINK = re.compile(r"^https://t\.me/([A-Za-z][A-Za-z0-9_]{4,31})\?start=s_([a-z0-9-]{1,40})_w$")


def master_link(bot_username: Optional[str], bot_slug: Optional[str]) -> Optional[str]:
    """The master's own booking link, or None when either part is missing or not a valid name."""
    if not bot_username or not bot_slug or not _BOT.match(bot_username) or not _SLUG.match(bot_slug):
        return None
    return f"https://t.me/{bot_username}?start=s_{bot_slug}_w"


def parse_master_link(url: Optional[str]) -> Optional[tuple[str, str]]:
    """(bot_username, slug) from a master link written in catalog.js; None for any other link."""
    found = _LINK.match(url or "")
    if not found or master_link(*found.groups()) is None:
        return None
    return found.group(1), found.group(2)
