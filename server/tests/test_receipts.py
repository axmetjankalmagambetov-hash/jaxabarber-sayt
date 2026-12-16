"""Card-transfer receipt pictures: only real JPEG/PNG/WebP, size limits, re-encoded to a small JPEG without metadata."""
import base64
import io

import pytest
from PIL import Image

from jaxa_api.services.receipts import MAX_BYTES, ReceiptError, decode_receipt


def b64(img: Image.Image, fmt: str, **kw) -> str:
    buf = io.BytesIO()
    img.save(buf, fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode()


def code_of(data: str, declared: str = "image/jpeg") -> str:
    with pytest.raises(ReceiptError) as err:
        decode_receipt(data, declared)
    return err.value.code


def test_png_becomes_small_jpeg():
    out = decode_receipt(b64(Image.new("RGB", (3000, 2000), "white"), "PNG"), "image/png")
    assert out.startswith(b"\xff\xd8")
    assert max(Image.open(io.BytesIO(out)).size) == 1600


def test_exif_removed():
    img = Image.new("RGB", (400, 300), "white")
    exif = Image.Exif()
    exif[0x010F] = "SecretPhone"  # Make
    out = decode_receipt(b64(img, "JPEG", exif=exif.tobytes()), "image/jpeg")
    assert dict(Image.open(io.BytesIO(out)).getexif()) == {}
    assert b"SecretPhone" not in out


def test_webp_accepted():
    out = decode_receipt(b64(Image.new("RGB", (200, 200), "white"), "WEBP"), "image/webp")
    assert out.startswith(b"\xff\xd8")


def test_rejects_bad_base64():
    assert code_of("not base64 !!!") == "format"


def test_rejects_pdf_and_gif():
    assert code_of(base64.b64encode(b"%PDF-1.7 hello").decode()) == "type"
    assert code_of(b64(Image.new("RGB", (50, 50)), "GIF"), "image/jpeg") == "type"


def test_rejects_over_8mb():
    assert code_of(base64.b64encode(b"\xff\xd8" + b"0" * MAX_BYTES).decode()) == "size"


def test_rejects_decompression_bomb():
    big = Image.new("1", (8000, 6000))  # 48 MP, tiny as a 1-bit PNG
    assert code_of(b64(big, "PNG"), "image/png") == "size"
