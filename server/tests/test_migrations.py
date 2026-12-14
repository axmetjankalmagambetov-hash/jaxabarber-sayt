import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from conftest import run_alembic
from jaxa_api import models
from jaxa_api.catalog_source import export_catalog_js
from jaxa_api.config import asyncpg_url
from jaxa_api.seed import seed
from sqlalchemy.ext.asyncio import async_sessionmaker

pytestmark = pytest.mark.db


async def _tables(url: str) -> set[str]:
    eng = create_async_engine(asyncpg_url(url))
    async with eng.connect() as conn:
        rows = await conn.execute(text("select tablename from pg_tables where schemaname = 'public'"))
        names = {r[0] for r in rows}
    await eng.dispose()
    return names


async def test_upgrade_downgrade_upgrade(db_url, engine):
    await engine.dispose()  # pooled connections remember old table ids
    run_alembic("upgrade", "head")
    assert set(models.Base.metadata.tables) <= await _tables(db_url)
    run_alembic("downgrade", "base")
    assert await _tables(db_url) <= {"alembic_version"}
    run_alembic("upgrade", "head")
    assert set(models.Base.metadata.tables) <= await _tables(db_url)

    # put the seed back for the tests that run after this one
    eng = create_async_engine(asyncpg_url(db_url))
    async with async_sessionmaker(eng, expire_on_commit=False)() as session:
        await seed(session, export_catalog_js())
        await session.commit()
    await eng.dispose()
    await engine.dispose()
