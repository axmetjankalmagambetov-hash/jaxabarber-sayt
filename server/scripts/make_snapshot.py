"""Write web/obsidian-ice-design/data/catalog.snapshot.json: the copy the site shows when the API is down.

    .venv\\Scripts\\python server\\scripts\\make_snapshot.py               # from the database (DATABASE_URL in .env)
    .venv\\Scripts\\python server\\scripts\\make_snapshot.py --from-catalog-js   # from data/catalog.js, no database

Run it after catalog changes until the admin panel (stage 7) exists. The only difference between the two sources:
service ids are database ids in the first, catalog.js ids in the second (the site uses them only as keys)."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jaxa_api.serializers import CATALOG_KEYS  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design" / "data" / "catalog.snapshot.json"
JS_KEYS = {
    "salon": "SALON_INFO", "highlights": "HIGHLIGHTS", "masters": "MASTERS", "workCategories": "WORK_CATEGORIES",
    "works": "PORTFOLIO_WORKS", "bundles": "BUNDLES", "hairTypes": "HAIR_TYPES", "shopCategories": "SHOP_CATEGORIES",
    "shopCollections": "SHOP_COLLECTIONS", "products": "PRODUCTS", "courses": "COURSES",
}


def from_catalog_js() -> dict:
    from jaxa_api.catalog_source import export_catalog_js

    js = export_catalog_js()
    payload = {key: js[JS_KEYS[key]] for key in CATALOG_KEYS}
    payload["salon"] = {**payload["salon"], "mediaHost": None}
    payload["categoryNames"] = {"product": {}, "work": {}}  # stage 7: names typed in the admin
    payload["products"] = [{**p, "gallery": p.get("gallery", []), "spin": p.get("spin")} for p in payload["products"]]  # stage 7
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    payload["version"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    payload["generatedAt"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return payload


async def from_db() -> dict:
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from jaxa_api.config import get_settings
    from jaxa_api.db import make_engine
    from jaxa_api.security import media_host
    from jaxa_api.serializers import catalog_payload

    settings = get_settings()
    engine = make_engine(settings.async_database_url)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            return await catalog_payload(session, media_host(settings.s3_public_base_url))
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from-catalog-js", action="store_true", help="build from data/catalog.js (no database)")
    args = parser.parse_args()
    payload = from_catalog_js() if args.from_catalog_js else asyncio.run(from_db())
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(payload['products'])} products, {len(payload['masters'])} masters")


if __name__ == "__main__":
    main()
