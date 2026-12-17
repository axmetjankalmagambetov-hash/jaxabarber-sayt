"""Shop statistics for the admin (stage 7 part B). Aggregates only, never personal data. Periods follow the
Tashkent calendar (UTC+5, no daylight saving): day = today, week = since Monday, month = since the 1st."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TZ = timezone(timedelta(hours=5), "Asia/Tashkent")  # fixed offset: no tzdata on Windows, no DST there
RANGES = ("day", "week", "month")
STATUSES = ("new", "preparing", "ready", "delivered", "cancelled")
DEFAULT_LOW_STOCK = 3


def period(rng: str, now: datetime) -> tuple[datetime, datetime, list[str]]:
    """(start, end) as aware datetimes and the bar labels: hours for a day, dates for a week / month."""
    local = now.astimezone(TZ)
    today = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if rng == "day":
        return today, today + timedelta(days=1), [f"{h:02d}" for h in range(24)]
    if rng == "week":
        start = today - timedelta(days=today.weekday())
        days = 7
    else:
        start = today.replace(day=1)
        nxt = (start + timedelta(days=32)).replace(day=1)
        days = (nxt - start).days
    return start, start + timedelta(days=days), [(start + timedelta(days=i)).date().isoformat() for i in range(days)]


async def _low_stock_threshold(session: AsyncSession) -> int:
    v = (await session.execute(text("select value from settings where key = 'low_stock_threshold'"))).scalar()
    return v if isinstance(v, int) and not isinstance(v, bool) else DEFAULT_LOW_STOCK


async def compute(session: AsyncSession, rng: str, now: datetime) -> dict[str, Any]:
    start, end, labels = period(rng, now)
    p = {"s": start, "e": end}
    bucket = ("to_char(created_at at time zone 'Asia/Tashkent', 'HH24')" if rng == "day"
              else "to_char((created_at at time zone 'Asia/Tashkent')::date, 'YYYY-MM-DD')")

    counts = {s: 0 for s in STATUSES}
    revenue = 0
    for status, n, total in await session.execute(text(
            "select status, count(*), coalesce(sum(total), 0) from orders"
            " where created_at >= :s and created_at < :e group by status"), p):
        counts[status] = n
        if status == "delivered":
            revenue = int(total)

    per = {label: 0 for label in labels}
    for label, total in await session.execute(text(
            f"select {bucket} as b, sum(total) from orders where status = 'delivered'"
            " and created_at >= :s and created_at < :e group by b"), p):
        if label in per:
            per[label] = int(total)

    top = [{"title": title, "qty": int(qty)} for title, qty in await session.execute(text(
        "select (array_agg(oi.title order by oi.id desc))[1], sum(oi.qty) as q"
        " from order_items oi join orders o on o.id = oi.order_id"
        " where o.status <> 'cancelled' and o.created_at >= :s and o.created_at < :e"
        " group by oi.kind, coalesce(oi.product_id, oi.bundle_id, -oi.id)"
        " order by q desc, min(oi.id) limit 5"), p)]

    threshold = await _low_stock_threshold(session)
    low = [{"title": name, "stock": stock} for name, stock in await session.execute(text(
        "select name, stock_count from products where active and stock_count <= :t"
        " order by stock_count, sort, id limit 10"), {"t": threshold})]

    views = (await session.execute(text(
        "select count(*) from events where kind = 'page_view' and created_at >= :s and created_at < :e"), p)).scalar_one()
    clicks = [{"master": name, "count": int(n)} for name, n in await session.execute(text(
        "select m.name, count(*) as n from events e left join masters m on m.id = e.master_id"
        " where e.kind = 'booking_click' and e.created_at >= :s and e.created_at < :e"
        " group by m.name order by n desc, m.name nulls last"), p)]
    leads = (await session.execute(text(
        "select count(*) from course_applications where created_at >= :s and created_at < :e"), p)).scalar_one()

    delivered = counts["delivered"]
    return {
        "range": rng, "from": start.date().isoformat(), "to": (end - timedelta(days=1)).date().isoformat(),
        "revenue": revenue, "orders": {**counts, "total": sum(counts.values())},
        "averageOrder": revenue // delivered if delivered else 0,
        "series": [{"label": k, "revenue": v} for k, v in per.items()],
        "topProducts": top, "lowStock": low, "lowStockThreshold": threshold,
        "pageViews": int(views), "bookingClicks": clicks, "courseApplications": int(leads),
    }
