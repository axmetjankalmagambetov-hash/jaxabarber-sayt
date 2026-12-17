"""Stage 7 A3: admin photo uploads. The cleaner is tested without a database; the route with the bucket stubbed."""
import io

import pytest
from PIL import Image

from jaxa_api.services import media

MB = 1024 * 1024


def picture(w=2400, h=1600, fmt="JPEG", **save) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (40, 90, 160)).save(buf, fmt, **save)
    return buf.getvalue()


def gps_jpeg() -> bytes:
    img = Image.new("RGB", (800, 600), (200, 30, 30))
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # Make
    exif[0x8825] = {1: "N", 2: (41.0, 33.0, 0.0), 3: "E", 4: (59.0, 36.0, 0.0)}  # GPSInfo: Nukus
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


def test_webp_two_sizes():
    out = media.clean_photo(picture())
    assert set(out) == {480, 1600}
    for width, data in out.items():
        img = Image.open(io.BytesIO(data))
        assert img.format == "WEBP" and img.width == width and img.height == round(1600 * width / 2400)


def test_small_picture_is_not_enlarged():
    out = media.clean_photo(picture(300, 200, "PNG"))
    assert Image.open(io.BytesIO(out[1600])).width == 300


def test_exif_gps_removed():
    raw = gps_jpeg()
    assert Image.open(io.BytesIO(raw)).getexif()
    for data in media.clean_photo(raw).values():
        img = Image.open(io.BytesIO(data))
        assert not img.getexif() and "icc_profile" not in img.info and b"PhoneMaker" not in data


@pytest.mark.parametrize("raw", [
    b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    b"<!doctype html><html><script>alert(1)</script></html>",
    b"GIF89a" + b"\x00" * 100,
    b"",
])
def test_rejects_svg_and_html_and_junk(raw):
    with pytest.raises(media.MediaError) as err:
        media.clean_photo(raw)
    assert err.value.code == "type"


def test_polyglot_tail_is_dropped():
    """A real JPEG with HTML glued to its end decodes fine, but only the re-encoded pixels are kept."""
    out = media.clean_photo(picture(640, 480) + b"<script>alert(1)</script>")
    assert all(b"<script>" not in data for data in out.values())


def test_rejects_over_4mb():
    with pytest.raises(media.MediaError) as err:
        media.clean_photo(b"\xff" * (4 * MB + 1))
    assert err.value.code == "size"


def test_rejects_40mp_bomb():
    raw = picture(8000, 6000, "PNG")  # 48 MP, tiny file (one colour)
    assert len(raw) < 4 * MB
    with pytest.raises(media.MediaError) as err:
        media.clean_photo(raw)
    assert err.value.code == "size"


def test_keys_layout():
    keys = media.new_keys()
    assert keys[480].startswith("media/") and keys[480].endswith("-480.webp")
    assert keys[1600] == keys[480].replace("-480.webp", "-1600.webp")


def test_livops_variable_names_are_read(monkeypatch):
    from jaxa_api.config import Settings
    for k, v in {"APP_ENV": "test", "DATABASE_URL": "postgresql+asyncpg://x/y", "S3_ENDPOINT": "https://s3.example",
                 "S3_BUCKET": "b", "S3_ACCESS_KEY": "a", "S3_SECRET_KEY": "s",
                 "S3_PUBLIC_URL": "https://cdn.example/b"}.items():
        monkeypatch.setenv(k, v)
    s = Settings(_env_file=None)
    assert s.media_on and s.s3_public_base_url == "https://cdn.example/b" and s.s3_endpoint_url == "https://s3.example"


# --------------------------------------------------------------------------- the route (database)

@pytest.fixture
def bucket(monkeypatch):
    from jaxa_api.services import storage
    from tests_helpers import use_env
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40, S3_ENDPOINT="https://s3.example", S3_BUCKET="b",
                   S3_ACCESS_KEY="a", S3_SECRET_KEY="s", S3_PUBLIC_URL="https://cdn.example/b")
    stored = {}

    async def fake_put(key, data, content_type="image/webp"):
        stored[key] = data
    monkeypatch.setattr(storage, "put", fake_put)
    yield stored
    done()


def upload_headers(ctype="image/jpeg"):
    from admin_helpers import ORIGIN_HEADERS
    return {**ORIGIN_HEADERS, "content-type": ctype}


@pytest.mark.db
async def test_upload_stores_two_webp_files(client, session, bucket):
    from admin_helpers import staff_cookie
    _, ck = await staff_cookie(session, "master", "azamat")
    r = await client.post("/api/admin/media", content=picture(1200, 900), headers=upload_headers(), cookies=ck)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["url1600"] == f"https://cdn.example/b/{body['key']}" and len(bucket) == 2
    assert all(Image.open(io.BytesIO(d)).format == "WEBP" for d in bucket.values())


@pytest.mark.db
async def test_upload_refuses_json_customers_and_html(client, session, bucket):
    from admin_helpers import ORIGIN_HEADERS, customer_cookie, staff_cookie
    _, ck = await staff_cookie(session, "manager")
    assert (await client.post("/api/admin/media", json={}, headers=ORIGIN_HEADERS, cookies=ck)).status_code == 415
    r = await client.post("/api/admin/media", content=b"<html></html>", headers=upload_headers(), cookies=ck)
    assert r.status_code == 422 and r.json()["fields"] == {"file": "type"}
    _, cust = await customer_cookie(session, name="Mijoz")
    r = await client.post("/api/admin/media", content=picture(100, 100), headers=upload_headers(), cookies=cust)
    assert r.status_code == 403 and bucket == {}
