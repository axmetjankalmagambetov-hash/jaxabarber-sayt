"""Engine and sessions. One engine per process, made on first use (so importing the app needs no database)."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from .config import Settings, get_settings

STATEMENT_TIMEOUT_MS = 5000
CONNECT_TIMEOUT_S = 3

_engine: Optional[AsyncEngine] = None
_sessionmaker: Optional[async_sessionmaker[AsyncSession]] = None


def make_engine(url: str) -> AsyncEngine:
    return create_async_engine(
        url,
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={
            "timeout": CONNECT_TIMEOUT_S,
            "statement_cache_size": 0,  # safe behind a transaction pooler (pgbouncer)
            "server_settings": {"statement_timeout": str(STATEMENT_TIMEOUT_MS), "application_name": "jaxa_api"},
        },
    )


def get_engine(settings: Optional[Settings] = None) -> AsyncEngine:
    global _engine, _sessionmaker
    if _engine is None:
        _engine = make_engine((settings or get_settings()).async_database_url)
        _sessionmaker = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


def set_engine(engine: Optional[AsyncEngine]) -> None:
    """Tests swap the engine (and None resets it)."""
    global _engine, _sessionmaker
    _engine = engine
    _sessionmaker = async_sessionmaker(engine, expire_on_commit=False) if engine is not None else None


async def get_session() -> AsyncIterator[AsyncSession]:
    get_engine()
    assert _sessionmaker is not None
    async with _sessionmaker() as session:
        yield session
