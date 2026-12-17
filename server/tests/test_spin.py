"""Stage 7 A3: product gallery and the 360° spin. Frame cleaning without a database; routes with the bucket stubbed."""
import base64
import io

import pytest
from PIL import Image

from jaxa_api.services import media, spin


def frame(side=1000, colour=(30, 60, 90), exif=False, fmt="WEBP") -> str:
    img = Image.new("RGB", (side, side), colour)
    buf = io.BytesIO()
    kw = {}
    if exif:
        e = Image.Exif()
        e[0x010F] = "PhoneMaker"
        kw["exif"] = e
    img.save(buf, fmt, quality=80, **kw)
    return base64.b64encode(buf.getvalue()).decode()


def frames(n=36, **kw):
    return [frame(**kw)] * n


def test_spin_needs_36_frames_each_size():
    out = spin.clean_frames(frames())
    assert set(out) == {1000, 600} and all(len(v) == 36 for v in out.values())
    assert Image.open(io.BytesIO(out[600][0])).size == (600, 600)
    for bad in (frames(35), frames(37), None, "x"):
        with pytest.raises(media.MediaError) as err:
            spin.clean_frames(bad)
        assert err.value.code == "count"


def test_spin_frames_reencoded_without_exif():
    out = spin.clean_frames(frames(fmt="JPEG", exif=True))
    data = out[1000][0]
    assert Image.open(io.BytesIO(data)).format == "WEBP" and b"PhoneMaker" not in data


def test_non_square_frame_is_cropped_to_the_centre():
    buf = io.BytesIO()
    Image.new("RGB", (1200, 800), (1, 2, 3)).save(buf, "WEBP")
    out = spin.clean_frames([base64.b64encode(buf.getvalue()).decode()] * 36)
    assert Image.open(io.BytesIO(out[1000][0])).size == (1000, 1000)


@pytest.mark.parametrize("bad,code", [
    (base64.b64encode(b"<svg><script>alert(1)</script></svg>").decode(), "type"),
    ("not base64 !!", "type"),
    (base64.b64encode(b"\xff" * (300 * 1024 + 1)).decode(), "size"),
    (12, "size"),
])
def test_spin_rejects_big_or_non_image_frames(bad, code):
    with pytest.raises(media.MediaError) as err:
        spin.clean_frames(frames(35) + [bad])
    assert err.value.code == code


# --------------------------------------------------------------------------- routes (database)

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


@pytest.mark.db
async def test_spin_and_gallery_reach_the_catalog(client, session, bucket):
    from admin_helpers import ORIGIN_HEADERS as H, id_of, staff_cookie
    from jaxa_api import models as m
    _, ck = await staff_cookie(session, "manager")
    pid = await id_of(session, m.Product, "carbon-shampoo")
    r = await client.post(f"/api/admin/products/{pid}/spin", json={"frames": frames(side=640)}, headers=H, cookies=ck)
    assert r.status_code == 201, r.text
    base = r.json()["spin"]["base"]
    assert base.startswith("https://cdn.example/b/spin/") and len(bucket) == 72
    photos = ["https://cdn.example/b/media/2026/12/a-1600.webp", "https://cdn.example/b/media/2026/12/b-1600.webp"]
    r = await client.put(f"/api/admin/products/{pid}/gallery", json={"photos": photos}, headers=H, cookies=ck)
    assert r.status_code == 200 and r.json()["gallery"] == photos
    bad = await client.put(f"/api/admin/products/{pid}/gallery", json={"photos": ["https://evil.example/x.webp"]},
                           headers=H, cookies=ck)
    assert bad.status_code == 422
    product = next(p for p in (await client.get("/api/catalog")).json()["products"] if p["id"] == "carbon-shampoo")
    assert product["spin"] == {"base": base, "count": 36} and product["gallery"] == photos
    assert (await client.request("DELETE", f"/api/admin/products/{pid}/spin", json={}, headers=H,
                                 cookies=ck)).json()["spin"] is None


@pytest.mark.db
async def test_spin_frames_checked_before_upload(client, session, bucket):
    from admin_helpers import ORIGIN_HEADERS as H, id_of, staff_cookie
    from jaxa_api import models as m
    _, ck = await staff_cookie(session, "owner")
    pid = await id_of(session, m.Product, "carbon-shampoo")
    r = await client.post(f"/api/admin/products/{pid}/spin", json={"frames": frames(10)}, headers=H, cookies=ck)
    assert r.status_code == 422 and r.json()["fields"] == {"frames": "count"} and bucket == {}
