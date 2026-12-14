"""URL allow-list and security headers. The same rules live in web/obsidian-ice-design/js/safe.js and vercel.json."""
from __future__ import annotations

import re
from typing import Iterable, Optional
from urllib.parse import urlsplit

DEFAULT_HOSTS = frozenset({"t.me"})
_CONTROL = re.compile(r"[\x00-\x20\x7f\\]")
_FRAGMENT = re.compile(r"^#[A-Za-z][\w-]*$")


def safe_url(url: object, allowed_hosts: Iterable[str] = DEFAULT_HOSTS) -> Optional[str]:
    """The URL itself when it is safe to put in an href/src, else None.

    Allowed: same-site relative paths (`./x`, `/x`, not `//x`), in-page anchors (`#masters`) and `https:` URLs on an
    allowed host. Rejected: every other scheme (`javascript:`, `data:`, `http:` ...), protocol-relative `//host`,
    any whitespace, control character or backslash anywhere (browsers strip or rewrite those)."""
    if not isinstance(url, str) or not url or _CONTROL.search(url):
        return None
    if url.startswith("./") or (url.startswith("/") and not url.startswith("//")):
        return url
    if url.startswith("#"):
        return url if _FRAGMENT.match(url) else None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    hosts = {h.lower() for h in allowed_hosts if h}
    if parts.scheme == "https" and parts.hostname and parts.hostname.lower() in hosts and not parts.username \
            and not parts.password and parts.port in (None, 443):
        return url
    return None


def media_host(public_base_url: str) -> Optional[str]:
    """Host of S3_PUBLIC_BASE_URL (https only), or None."""
    if not public_base_url:
        return None
    parts = urlsplit(public_base_url.strip())
    return parts.hostname.lower() if parts.scheme == "https" and parts.hostname else None


def content_security_policy(media: Optional[str] = None) -> str:
    img = "img-src 'self'" + (f" https://{media}" if media else "")
    return "; ".join([
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",  # style="" attributes in the markup; no <style> tags are added
        "font-src 'self'",
        img,
        "connect-src 'self'",
        "worker-src 'self'",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self' https://t.me",
        "object-src 'none'",
    ])


def security_headers(media: Optional[str] = None) -> dict[str, str]:
    return {
        "Content-Security-Policy": content_security_policy(media),
        "Strict-Transport-Security": "max-age=31536000",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Cross-Origin-Opener-Policy": "same-origin",
    }
