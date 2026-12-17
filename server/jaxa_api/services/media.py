"""Admin photo uploads (stage 7 A3). The picture is decoded and re-encoded with Pillow: the original bytes are never
stored, so EXIF (place, phone, time), ICC profiles and anything appended to the file (HTML, scripts) are dropped.
Output: WebP 480 px and 1600 px wide (quality 82; a smaller picture is not enlarged)."""
from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone

from PIL import Image, ImageOps

from .receipts import ReceiptError, _open

MAX_BYTES = 4 * 1024 * 1024
WIDTHS = (480, 1600)
QUALITY = 82
CONTENT_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


class MediaError(Exception):
    def __init__(self, code: str):  # 'type' | 'size'
        super().__init__(code)
        self.code = code


def _webp(img: Image.Image, width: int) -> bytes:
    out = img
    if img.width > width:
        out = img.resize((width, max(1, round(img.height * width / img.width))), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, "WEBP", quality=QUALITY, method=4, exif=b"", icc_profile=None)
    return buf.getvalue()


def clean_photo(raw: bytes) -> dict[int, bytes]:
    """{480: webp bytes, 1600: webp bytes}. Raises MediaError('type' | 'size')."""
    if len(raw) > MAX_BYTES:
        raise MediaError("size")
    try:
        img = _open(raw)
    except ReceiptError as err:
        raise MediaError("size" if err.code == "size" else "type") from None
    alpha = img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info
    img = ImageOps.exif_transpose(img).convert("RGBA" if alpha else "RGB")
    img.info.clear()  # no EXIF / ICC / XMP travels into the output
    return {w: _webp(img, w) for w in WIDTHS}


def new_keys(now: datetime | None = None) -> dict[int, str]:
    now = now or datetime.now(timezone.utc)
    stem = f"media/{now:%Y/%m}/{uuid.uuid4()}"
    return {w: f"{stem}-{w}.webp" for w in WIDTHS}
