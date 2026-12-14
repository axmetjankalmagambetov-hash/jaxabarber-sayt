"""Test setup. Tests never use the real database: DATABASE_URL is forced to the throwaway TEST_DATABASE_URL
(GitHub Actions' postgres service) or to a dead address. DB tests are skipped when TEST_DATABASE_URL is unset."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

DEAD_URL = "postgresql://nobody:nothing@127.0.0.1:1/none"
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "")
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL or DEAD_URL
os.environ["DATABASE_URL_DIRECT"] = TEST_DATABASE_URL or DEAD_URL

import httpx  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker  # noqa: E402

from jaxa_api import db as db_module  # noqa: E402
from jaxa_api.catalog_source import export_catalog_js  # noqa: E402
from jaxa_api.config import asyncpg_url, get_settings  # noqa: E402
from jaxa_api.db import make_engine  # noqa: E402
from jaxa_api.main import create_app  # noqa: E402
from jaxa_api.seed import seed  # noqa: E402

SERVER_DIR = Path(__file__).resolve().parents[1]


def alembic_config() -> Config:
    cfg = Config(str(SERVER_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(SERVER_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", asyncpg_url(TEST_DATABASE_URL))
    cfg.attributes["configure_logger"] = False
    return cfg


def run_alembic(action: str, target: str) -> None:
    """alembic's env.py calls asyncio.run, so it runs in its own thread."""
    import threading

    errors: list[BaseException] = []

    def work() -> None:
        try:
            getattr(command, action)(alembic_config(), target)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    t = threading.Thread(target=work)
    t.start()
    t.join()
    if errors:
        raise errors[0]


@pytest.fixture(scope="session")
def catalog_js() -> dict:
    return export_catalog_js()


@pytest.fixture(scope="session")
def db_url() -> str:
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set (DB tests run on GitHub Actions)")
    return TEST_DATABASE_URL


@pytest.fixture(scope="session")
async def engine(db_url):
    run_alembic("upgrade", "head")
    eng = make_engine(asyncpg_url(db_url))
    async with async_sessionmaker(eng, expire_on_commit=False)() as session:
        await seed(session, export_catalog_js())
        await session.commit()
    yield eng
    await eng.dispose()


@pytest.fixture
async def session(engine):
    """A session inside a transaction that is rolled back after the test: tests may change rows freely."""
    async with engine.connect() as conn:
        trans = await conn.begin()
        maker = async_sessionmaker(bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint")
        async with maker() as s:
            yield s
        await trans.rollback()


@pytest.fixture
async def client(session: AsyncSession):
    app = create_app(get_settings())

    async def same_session():
        yield session

    app.dependency_overrides[db_module.get_session] = same_session
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
async def plain_client():
    """A client with no database override (health checks)."""
    app = create_app(get_settings())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    if db_module._engine is not None:
        await db_module._engine.dispose()
    db_module.set_engine(None)
