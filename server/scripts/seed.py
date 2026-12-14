"""Load web/obsidian-ice-design/data/catalog.js into the database (idempotent; safe to run again).

Run from the repo root after the migrations:
    .venv\\Scripts\\python server\\scripts\\seed.py
Uses DATABASE_URL_DIRECT (or DATABASE_URL) from .env. Prints only counts, never the address.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.ext.asyncio import async_sessionmaker  # noqa: E402

from jaxa_api.catalog_source import export_catalog_js  # noqa: E402
from jaxa_api.config import get_settings  # noqa: E402
from jaxa_api.db import make_engine  # noqa: E402
from jaxa_api.seed import seed  # noqa: E402


async def main() -> None:
    data = export_catalog_js()
    engine = make_engine(get_settings().async_direct_url)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            counts = await seed(session, data)
            await session.commit()
    finally:
        await engine.dispose()
    print("seed ok:", ", ".join(f"{k} {v}" for k, v in counts.items()))


if __name__ == "__main__":
    asyncio.run(main())
