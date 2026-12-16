"""Load the catalog.js data into the database. Idempotent: rows are matched by slug (services and chips by their
place in the list) and updated in place, so running it twice changes nothing. `sample` flags are kept.

Settings are only inserted when missing: values the owner later changes in the admin panel are never overwritten.
Values the owner has not given (phone, map, Instagram, delivery fee) stay null.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from . import models as m
from .booking_links import parse_master_link


async def _upsert(session: AsyncSession, model: Any, keys: list[str], values: dict[str, Any]) -> int:
    stmt = insert(model).values(**values)
    stmt = stmt.on_conflict_do_update(
        index_elements=keys, set_={k: stmt.excluded[k] for k in values if k not in keys}
    ).returning(model.id)
    return (await session.execute(stmt)).scalar_one()


def _rating(value: Any) -> Optional[Decimal]:
    return None if value in (None, "") else Decimal(str(value))


async def _sync_children(session: AsyncSession, model: Any, parent_col: str, parent_id: int,
                         rows: list[dict[str, Any]]) -> None:
    """Match children by sort position: update in place, add missing, drop extra."""
    existing = (await session.execute(
        select(model).where(getattr(model, parent_col) == parent_id).order_by(model.sort, model.id)
    )).scalars().all()
    for i, row in enumerate(rows):
        if i < len(existing):
            for k, v in row.items():
                setattr(existing[i], k, v)
            existing[i].sort = i
        else:
            session.add(model(**{parent_col: parent_id, "sort": i, **row}))
    for extra in existing[len(rows):]:
        await session.delete(extra)


LEGAL_KEYS = ("businessName", "ownerForm", "address", "taxId", "phone")


async def seed(session: AsyncSession, data: dict[str, Any]) -> dict[str, int]:
    salon = data["SALON_INFO"]
    own_links = {ms["id"]: parse_master_link(ms.get("bookingUrl")) for ms in data["MASTERS"]}
    bot_username = next((x[0] for x in own_links.values() if x), None)

    # settings (insert only)
    defaults = {
        "salon": {
            "slug": salon["slug"],
            "name": salon["name"],
            "address": salon["address"],
            "hours": salon["hours"],
            "booking_url": salon["bookingUrl"],
            "shop_url": salon.get("shopUrl"),
            "bot_handle": salon.get("botHandle") or "",
            "phone": None,
            "map": None,
            "instagram": None,
        },
        "delivery": {"fee": None, "free_threshold": salon["freeDeliveryThreshold"], "enabled": True},
        "highlights": data["HIGHLIGHTS"],
        "booking": {"bot_username": bot_username, "default_slug": None},
        "legal": dict.fromkeys(LEGAL_KEYS),  # oferta / maxfiylik facts: the owner fills them in the admin (stage 7)
        "shop_filters": {"hair_types": data["HAIR_TYPES"], "collections": data["SHOP_COLLECTIONS"]},
    }
    for key, value in defaults.items():
        await session.execute(insert(m.Setting).values(key=key, value=value).on_conflict_do_nothing())

    # categories (the 'all' chip included, in site order)
    cat_ids: dict[tuple[str, str], int] = {}
    for i, slug in enumerate(data["WORK_CATEGORIES"]):
        cat_ids[("work", slug)] = await _upsert(
            session, m.Category, ["kind", "slug"], {"kind": "work", "slug": slug, "sort": i, "tint": None}
        )
    for i, chip in enumerate(data["SHOP_CATEGORIES"]):
        cat_ids[("product", chip["id"])] = await _upsert(
            session, m.Category, ["kind", "slug"],
            {"kind": "product", "slug": chip["id"], "sort": i, "tint": chip.get("tint")},
        )

    # masters + services
    master_ids: dict[str, int] = {}
    for i, ms in enumerate(data["MASTERS"]):
        master_ids[ms["id"]] = mid = await _upsert(session, m.Master, ["slug"], {
            "slug": ms["id"], "name": ms["name"], "sample": bool(ms.get("sample")), "badge_type": ms.get("badgeType"),
            "experience_years": ms.get("experienceYears"), "rating": _rating(ms.get("rating")),
            "avatar": ms.get("avatar"), "monogram": ms.get("monogram"), "tint": ms.get("tint"),
            "schedule": ms.get("schedule"), "role": ms.get("role"), "bio": ms.get("bio"),
            "specialties": ms.get("specialties"), "starting_price": ms.get("startingPrice"), "sort": i,
            "bot_slug": own_links[ms["id"]][1] if own_links[ms["id"]] else None,
        })
        await _sync_children(session, m.MasterService, "master_id", mid, [
            {"name": sv["name"], "minutes": sv["minutes"], "price": sv["price"]} for sv in ms.get("services", [])
        ])

    # products
    product_ids: dict[str, int] = {}
    for i, p in enumerate(data["PRODUCTS"]):
        product_ids[p["id"]] = await _upsert(session, m.Product, ["slug"], {
            "slug": p["id"], "category_id": cat_ids[("product", p["category"])],
            "collections": list(p.get("collection") or []), "hair_types": list(p.get("hairTypes") or []),
            "sample": bool(p.get("sample")), "price": p["price"], "old_price": p.get("oldPrice"),
            "stock_count": p.get("stockCount") or 0, "volume": p.get("volume"), "tint": p.get("tint"),
            "image": p.get("image"), "name": p["name"], "description": p.get("description"),
            "notes": p.get("notes"), "sort": i,
        })

    # works + each master's card list (workIds)
    work_ids: dict[str, int] = {}
    for i, w in enumerate(data["PORTFOLIO_WORKS"]):
        work_ids[w["id"]] = await _upsert(session, m.MasterWork, ["slug"], {
            "slug": w["id"], "master_id": master_ids.get(w.get("masterId") or ""),
            "category_id": cat_ids[("work", w["category"])], "product_id": product_ids.get(w.get("productId") or ""),
            "title": w["title"], "description": w.get("desc"), "image": w.get("image"),
            "duration_min": w.get("durationMin"), "sample": bool(w.get("sample")), "sort": i,
        })
    for ms in data["MASTERS"]:
        mid = master_ids[ms["id"]]
        await session.execute(delete(m.MasterPortfolio).where(m.MasterPortfolio.master_id == mid))
        rows = [{"master_id": mid, "work_id": work_ids[slug], "sort": i} for i, slug in enumerate(ms.get("workIds") or [])]
        if rows:  # core insert: the ORM would clash with rows it still remembers from a previous run
            await session.execute(insert(m.MasterPortfolio).values(rows))

    # bundles (price is never stored)
    for i, b in enumerate(data["BUNDLES"]):
        bid = await _upsert(session, m.Bundle, ["slug"], {
            "slug": b["id"], "sample": bool(b.get("sample")), "discount_pct": b.get("discountPct") or 0,
            "tint": b.get("tint"), "title": b["title"], "subtitle": b.get("subtitle"), "sort": i,
        })
        await session.execute(delete(m.BundleItem).where(m.BundleItem.bundle_id == bid))
        await session.execute(insert(m.BundleItem).values([
            {"bundle_id": bid, "product_id": product_ids[slug], "qty": 1, "sort": j}
            for j, slug in enumerate(b["productIds"])
        ]))

    # courses
    for i, c in enumerate(data["COURSES"]):
        await _upsert(session, m.Course, ["slug"], {
            "slug": c["id"], "sample": bool(c.get("sample")), "mentor_master_id": master_ids.get(c.get("mentorId") or ""),
            "price": c["price"], "old_price": c.get("oldPrice"), "lessons_count": c.get("lessonsCount"),
            "duration": c.get("duration"), "format": c.get("format"), "level": c.get("level"),
            "certificate": bool(c.get("certificate")), "cover": c.get("cover"), "title": c["title"],
            "description": c.get("desc"), "modules": c.get("modules"), "sort": i,
        })

    await session.flush()
    return {
        "masters": len(master_ids), "works": len(work_ids), "products": len(product_ids),
        "bundles": len(data["BUNDLES"]), "courses": len(data["COURSES"]),
    }
