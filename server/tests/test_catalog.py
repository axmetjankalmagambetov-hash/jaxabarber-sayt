import pytest
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from jaxa_api import models as m
from jaxa_api.serializers import CATALOG_KEYS, bundle_prices, discount_pct

KEY_MAP = {
    "salon": "SALON_INFO", "highlights": "HIGHLIGHTS", "masters": "MASTERS", "workCategories": "WORK_CATEGORIES",
    "works": "PORTFOLIO_WORKS", "bundles": "BUNDLES", "hairTypes": "HAIR_TYPES", "shopCategories": "SHOP_CATEGORIES",
    "shopCollections": "SHOP_COLLECTIONS", "products": "PRODUCTS", "courses": "COURSES",
}


def _without_service_ids(masters):
    """The only documented difference: service ids are database ids (the site only uses them as keys)."""
    return [{**ms, "services": [{k: v for k, v in s.items() if k != "id"} for s in ms["services"]]} for ms in masters]


def test_bundle_price_rule():
    # price = originalPrice x (100 - discount) / 100, rounded DOWN to whole 1 000 so'm
    assert bundle_prices([(95000, 1), (85000, 1)], 15) == (180000, 153000)
    assert bundle_prices([(115000, 1), (95000, 1)], 15) == (210000, 178000)  # 178 500 -> 178 000
    assert bundle_prices([(95000, 1), (85000, 1), (255000, 1)], 15) == (435000, 369000)  # 369 750 -> 369 000
    assert bundle_prices([(50000, 2)], 0) == (100000, 100000)


def test_discount_pct_rule():
    assert discount_pct(255000, 290000) == 12
    assert discount_pct(310000, 360000) == 14
    assert discount_pct(79000, 90000) == 12
    assert discount_pct(95000, None) is None and discount_pct(100, 90) is None


@pytest.mark.db
async def test_catalog_matches_catalog_js(client, catalog_js):
    r = await client.get("/api/catalog")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {*CATALOG_KEYS, "categoryNames", "version", "generatedAt"}
    assert body["categoryNames"] == {"product": {}, "work": {}}
    for key, js_key in KEY_MAP.items():
        got, want = body[key], catalog_js[js_key]
        if key == "salon":
            assert got.pop("mediaHost") is None  # S3_PUBLIC_BASE_URL is not set in tests
        if key == "masters":
            got, want = _without_service_ids(got), _without_service_ids(want)
            for ms in body["masters"]:
                ids = [s["id"] for s in ms["services"]]
                assert len(ids) == len(set(ids))
        if key == "products":  # stage 7: extra photos and the 360 spin are added in the admin, not in catalog.js
            assert all(p.pop("gallery") == [] and p.pop("spin") is None for p in got)
        assert got == want, key


@pytest.mark.db
async def test_bad_image_url_is_dropped(client, session):
    await session.execute(update(m.Product).where(m.Product.slug == "carbon-shampoo").values(image="javascript:x"))
    await session.execute(update(m.Master).where(m.Master.slug == "azamat").values(avatar="//evil.com/a.webp"))
    await session.flush()
    body = (await client.get("/api/catalog")).json()
    assert next(p for p in body["products"] if p["id"] == "carbon-shampoo")["image"] is None
    assert next(x for x in body["masters"] if x["id"] == "azamat")["avatar"] is None


@pytest.mark.db
async def test_inactive_rows_hidden(client, session):
    await session.execute(update(m.Product).where(m.Product.slug == "carbon-shampoo").values(active=False))
    await session.execute(update(m.Master).where(m.Master.slug == "azamat").values(active=False))
    await session.flush()
    body = (await client.get("/api/catalog")).json()
    assert "carbon-shampoo" not in [p["id"] for p in body["products"]]
    assert "azamat" not in [x["id"] for x in body["masters"]]
    # every bundle with the hidden product is hidden too; a work that pointed to it loses only the tag
    assert all("carbon-shampoo" not in b["productIds"] for b in body["bundles"])
    assert [b["id"] for b in body["bundles"]] == []
    assert next(w for w in body["works"] if w["id"] == "work-classic-cut")["productId"] is None


@pytest.mark.db
async def test_etag_304(client):
    first = await client.get("/api/catalog")
    etag = first.headers["etag"]
    assert first.headers["cache-control"] == "public, max-age=0, s-maxage=60, stale-while-revalidate=300"
    again = await client.get("/api/catalog", headers={"If-None-Match": etag})
    assert again.status_code == 304 and again.content == b""


@pytest.mark.db
async def test_mxik_code_check_rejects_16_digits(session):
    await session.execute(update(m.Product).where(m.Product.slug == "carbon-shampoo").values(mxik_code="1" * 17))
    await session.flush()
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(
                update(m.Product).where(m.Product.slug == "carbon-shampoo").values(mxik_code="1" * 16)
            )


@pytest.mark.db
async def test_order_number_comes_from_sequence(session):
    o = m.Order(delivery_method="pickup", subtotal=0, total=0)
    session.add(o)
    await session.flush()
    await session.refresh(o)
    assert o.number.startswith("JB-") and len(o.number) == 8 and o.payment_method == "cash"


@pytest.mark.db
async def test_snapshot_matches_api(client):
    """The committed snapshot (the site's offline copy) must be what the API serves; else rerun make_snapshot.py."""
    import json
    from pathlib import Path

    snap_file = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design" / "data" / "catalog.snapshot.json"
    snap = json.loads(snap_file.read_text(encoding="utf-8"))
    body = (await client.get("/api/catalog")).json()
    for key in CATALOG_KEYS:
        got, want = body[key], snap[key]
        if key == "masters":
            got, want = _without_service_ids(got), _without_service_ids(want)
        assert got == want, key


@pytest.mark.db
async def test_connected_master_books_with_own_link(client):
    masters = {x["id"]: x for x in (await client.get("/api/catalog")).json()["masters"]}
    assert masters["azamat"]["bookingUrl"] == "https://t.me/salon_nawbet_bot?start=s_master-azamat_w"
    assert masters["dawlet"]["bookingUrl"] is None  # not connected: the site shows "Jaqında"
    assert masters["jaxa"]["bookingUrl"] is None


@pytest.mark.db
async def test_salon_links_are_the_bots(client):
    salon = (await client.get("/api/catalog")).json()["salon"]
    assert salon["bookingUrl"] == "https://t.me/salon_nawbet_bot"
    assert salon["shopUrl"] == "https://t.me/jaxabarbersatiw_bot"
    assert "jaxa_barber" not in (await client.get("/api/catalog")).text  # a personal account: never on the site


@pytest.mark.db
async def test_bad_bot_slug_gives_null(client, session):
    await session.execute(update(m.Master).where(m.Master.slug == "azamat").values(bot_slug="x&start=evil"))
    await session.flush()
    masters = {x["id"]: x for x in (await client.get("/api/catalog")).json()["masters"]}
    assert masters["azamat"]["bookingUrl"] is None
