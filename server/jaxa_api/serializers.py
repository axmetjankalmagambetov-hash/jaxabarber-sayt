"""GET /api/catalog payload: the same shape and field names as web/obsidian-ice-design/data/catalog.js, all four
languages included. Derived fields are computed here, never stored or taken from a client."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models as m
from .booking_links import master_link
from .security import DEFAULT_HOSTS, safe_url
from .services.spin import FRAMES as SPIN_FRAMES

CATALOG_KEYS = (
    "salon", "highlights", "masters", "workCategories", "works", "bundles", "hairTypes", "shopCategories",
    "shopCollections", "products", "courses",
)


def discount_pct(price: int, old_price: Optional[int]) -> Optional[int]:
    """Whole percent off old_price, rounded half up; None when there is no real discount."""
    if not old_price or old_price <= price:
        return None
    return (200 * (old_price - price) + old_price) // (2 * old_price)


def bundle_prices(item_prices: list[tuple[int, int]], discount: int) -> tuple[int, int]:
    """(originalPrice, price). originalPrice = sum of price x qty. price = originalPrice x (100 - discount) / 100,
    rounded DOWN to whole 1 000 so'm (180 000 -15% = 153 000; 210 000 -15% = 178 500 -> 178 000)."""
    original = sum(price * qty for price, qty in item_prices)
    return original, (original * (100 - discount)) // 100_000 * 1000


async def _rows(session: AsyncSession, model: Any, *where: Any) -> list[Any]:
    stmt = select(model).where(*where).order_by(model.sort, *model.__mapper__.primary_key)
    return list((await session.execute(stmt)).scalars().all())


async def catalog_payload(session: AsyncSession, media: Optional[str] = None) -> dict[str, Any]:
    """media = host of S3_PUBLIC_BASE_URL. Every link and image goes through safe_url(): a bad one becomes None."""
    hosts = set(DEFAULT_HOSTS) | ({media} if media else set())

    def url(value: Any) -> Optional[str]:
        return safe_url(value, hosts)

    settings = {s.key: s.value for s in (await session.execute(select(m.Setting))).scalars().all()}
    salon_s = settings.get("salon") or {}
    delivery = settings.get("delivery") or {}
    filters = settings.get("shop_filters") or {}
    booking_url = url(salon_s.get("booking_url"))
    booking_bot = (settings.get("booking") or {}).get("bot_username")

    cats = await _rows(session, m.Category, m.Category.active.is_(True))
    cat_slug = {c.id: c.slug for c in cats}
    masters = await _rows(session, m.Master, m.Master.active.is_(True))
    master_slug = {x.id: x.slug for x in masters}
    products = await _rows(session, m.Product, m.Product.active.is_(True))
    product_by_id = {p.id: p for p in products}
    works = await _rows(session, m.MasterWork, m.MasterWork.active.is_(True))
    work_slug = {w.id: w.slug for w in works}
    services = await _rows(session, m.MasterService, m.MasterService.active.is_(True))
    portfolio = await _rows(session, m.MasterPortfolio)
    bundles = await _rows(session, m.Bundle, m.Bundle.active.is_(True))
    bundle_items = await _rows(session, m.BundleItem)
    courses = await _rows(session, m.Course, m.Course.active.is_(True))
    product_media = (await session.execute(select(m.ProductMedia).order_by(m.ProductMedia.sort, m.ProductMedia.id))).scalars().all()

    def master_json(x: m.Master) -> dict[str, Any]:
        return {
            "id": x.slug, "name": x.name, "sample": x.sample, "badgeType": x.badge_type,
            "experienceYears": x.experience_years, "startingPrice": x.starting_price,
            "rating": None if x.rating is None else f"{x.rating:.1f}", "bookingUrl": url(master_link(booking_bot, x.bot_slug)),
            "monogram": x.monogram, "avatar": url(x.avatar), "tint": x.tint, "schedule": x.schedule,
            "workIds": [work_slug[p.work_id] for p in portfolio if p.master_id == x.id and p.work_id in work_slug],
            "specialties": x.specialties, "role": x.role, "bio": x.bio,
            "services": [
                {"id": s.id, "name": s.name, "minutes": s.minutes, "price": s.price}
                for s in services if s.master_id == x.id
            ],
        }

    def product_json(p: m.Product) -> dict[str, Any]:
        return {
            "id": p.slug, "category": cat_slug.get(p.category_id), "collection": list(p.collections),
            "hairTypes": list(p.hair_types), "sample": p.sample, "inStock": p.stock_count > 0,
            "stockCount": p.stock_count, "price": p.price, "oldPrice": p.old_price,
            "discountPct": discount_pct(p.price, p.old_price), "volume": p.volume, "tint": p.tint, "image": url(p.image),
            "name": p.name, "description": p.description, "notes": p.notes,
            "gallery": [u for u in (url(x.path) for x in product_media if x.product_id == p.id and x.kind == "gallery") if u],
            "spin": next(({"base": u, "count": SPIN_FRAMES} for x in product_media
                          if x.product_id == p.id and x.kind == "spin" and (u := url(x.path))), None),
        }

    out_bundles = []
    for b in bundles:
        items = [i for i in bundle_items if i.bundle_id == b.id]
        if not items or any(i.product_id not in product_by_id for i in items):
            continue  # a bundle with a hidden product is not sold
        original, price = bundle_prices([(product_by_id[i.product_id].price, i.qty) for i in items], b.discount_pct)
        out_bundles.append({
            "id": b.slug, "sample": b.sample, "discountPct": b.discount_pct,
            "productIds": [product_by_id[i.product_id].slug for i in items],
            "originalPrice": original, "price": price, "tint": b.tint, "title": b.title, "subtitle": b.subtitle,
        })

    payload: dict[str, Any] = {
        "salon": {
            "slug": salon_s.get("slug"), "name": salon_s.get("name"), "address": salon_s.get("address"),
            "hours": salon_s.get("hours"), "bookingUrl": booking_url, "shopUrl": url(salon_s.get("shop_url")), "botHandle": salon_s.get("bot_handle") or "",
            "freeDeliveryThreshold": delivery.get("free_threshold"), "mediaHost": media,
        },
        "highlights": [{**h, "target": url(h.get("target"))} for h in settings.get("highlights") or []],
        "masters": [master_json(x) for x in masters],
        "workCategories": [c.slug for c in cats if c.kind == "work"],
        "works": [
            {
                "id": w.slug, "category": cat_slug.get(w.category_id), "masterId": master_slug.get(w.master_id),
                "productId": product_by_id[w.product_id].slug if w.product_id in product_by_id else None,
                "sample": w.sample, "image": url(w.image), "durationMin": w.duration_min, "title": w.title,
                "desc": w.description,
            }
            for w in works
        ],
        "bundles": out_bundles,
        "hairTypes": list(filters.get("hair_types") or []),
        "shopCategories": [{"id": c.slug, "tint": c.tint} for c in cats if c.kind == "product"],
        # names typed in the admin; a category without one keeps the site's own label (stage 7)
        "categoryNames": {kind: {c.slug: c.name for c in cats if c.kind == kind and c.name} for kind in ("product", "work")},
        "shopCollections": list(filters.get("collections") or []),
        "products": [product_json(p) for p in products],
        "courses": [
            {
                "id": c.slug, "sample": c.sample, "mentorId": master_slug.get(c.mentor_master_id), "price": c.price,
                "oldPrice": c.old_price, "lessonsCount": c.lessons_count, "duration": c.duration,
                "format": c.format, "level": c.level, "certificate": c.certificate, "cover": url(c.cover),
                "title": c.title, "desc": c.description, "modules": c.modules,
            }
            for c in courses
        ],
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    payload["version"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    payload["generatedAt"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return payload
