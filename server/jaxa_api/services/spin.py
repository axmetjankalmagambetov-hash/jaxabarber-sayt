"""360° product spin (stage 7 A3). The admin's browser cuts 36 frames from a short phone video (the video never leaves
the phone) and sends them as base64 WebP/JPEG, square, about 1000 px. Each frame is decoded and re-encoded with Pillow
(no EXIF, nothing appended survives) into two sizes stored as spin/<uuid>/<size>/NN.webp."""
from __future__ import annotations

import base64
import binascii
import io
import uuid

from PIL import Image, ImageOps

from .media import MediaError
from .receipts import ReceiptError, _open

FRAMES = 36
SIZES = (1000, 600)
MAX_FRAME_BYTES = 300 * 1024
QUALITY = 80


def _frame(data_b64: object) -> Image.Image:
    if not isinstance(data_b64, str) or len(data_b64) > (MAX_FRAME_BYTES * 4) // 3 + 8:
        raise MediaError("size")
    try:
        raw = base64.b64decode(data_b64, validate=True)
    except (binascii.Error, ValueError):
        raise MediaError("type") from None
    if len(raw) > MAX_FRAME_BYTES:
        raise MediaError("size")
    try:
        img = _open(raw)
    except ReceiptError as err:
        raise MediaError("size" if err.code == "size" else "type") from None
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.info.clear()
    return img


def _webp(img: Image.Image, side: int) -> bytes:
    out = img if img.size == (side, side) else ImageOps.fit(img, (side, side), Image.Resampling.LANCZOS)  # centre square
    buf = io.BytesIO()
    out.save(buf, "WEBP", quality=QUALITY, method=4, exif=b"", icc_profile=None)
    return buf.getvalue()


def clean_frames(frames: object) -> dict[int, list[bytes]]:
    """{1000: [36 webp], 600: [36 webp]}. Raises MediaError('count' | 'size' | 'type')."""
    if not isinstance(frames, list) or len(frames) != FRAMES:
        raise MediaError("count")
    images = [_frame(f) for f in frames]
    return {s: [_webp(img, s) for img in images] for s in SIZES}


def new_base() -> str:
    return f"spin/{uuid.uuid4()}"


def frame_key(base: str, size: int, n: int) -> str:
    return f"{base}/{size}/{n:02d}.webp"
