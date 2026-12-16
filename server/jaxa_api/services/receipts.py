"""Card-transfer receipt pictures (stage 5b). The type is decided by decoding, never by the declared type or a name.
Output: JPEG, longest side <= 1600 px, quality 85, no EXIF or other metadata (phone model, place, time are dropped)."""
from __future__ import annotations

import base64
import binascii
import io
import warnings

from PIL import Image, ImageOps

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 1600
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ReceiptError(Exception):
    def __init__(self, code: str):  # 'format' | 'type' | 'size'
        super().__init__(code)
        self.code = code


def _open(raw: bytes) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(raw))
            if img.format not in ALLOWED_FORMATS:
                raise ReceiptError("type")
            if img.width * img.height > MAX_PIXELS:
                raise ReceiptError("size")
            img.verify()
            img = Image.open(io.BytesIO(raw))  # verify() leaves the image unusable
            img.load()
    except ReceiptError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ReceiptError("size") from None
    except Exception:  # noqa: BLE001  (any decoder failure = not a picture we accept)
        raise ReceiptError("type") from None
    return img


def unpack_receipt(data_b64: str) -> bytes:
    """Cheap part (request parsing): base64 -> raw bytes, size checked. Raises ReceiptError."""
    if not isinstance(data_b64, str) or len(data_b64) > (MAX_BYTES * 4) // 3 + 8:
        raise ReceiptError("size" if isinstance(data_b64, str) else "format")
    try:
        raw = base64.b64decode(data_b64, validate=True)
    except (binascii.Error, ValueError):
        raise ReceiptError("format") from None
    if len(raw) > MAX_BYTES:
        raise ReceiptError("size")
    return raw


def clean_receipt(raw: bytes) -> bytes:
    """Heavy part (after the rate limit, in a worker thread): raw picture -> clean JPEG. Raises ReceiptError."""
    img = _open(raw)
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85, optimize=True)
    return out.getvalue()


def decode_receipt(data_b64: str, declared_type: str) -> bytes:
    """base64 picture -> clean JPEG bytes. declared_type is informational only. Raises ReceiptError."""
    return clean_receipt(unpack_receipt(data_b64))
