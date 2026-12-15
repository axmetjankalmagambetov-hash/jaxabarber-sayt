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


async def _columns(session, table: str) -> set[str]:
    rows = await session.execute(
        text("select column_name from information_schema.columns where table_schema = 'public' and table_name = :t"),
        {"t": table},
    )
    return {r[0] for r in rows}


async def test_0004_outbox_and_idempotency_columns(session):
    assert await _columns(session, "notify_outbox") == {
        "id", "kind", "payload", "status", "tries", "next_try_at", "last_error", "created_at", "sent_at"}
    assert {"request_hash", "free_delivery"} <= await _columns(session, "orders")
    assert {"idempotency_key", "request_hash"} <= await _columns(session, "course_applications")
    index = await session.execute(text("select indexdef from pg_indexes where indexname = 'ix_notify_outbox_status_next_try_at'"))
    assert "(status, next_try_at)" in index.scalar_one()
    checks = {r[0] for r in await session.execute(text(
        "select conname from pg_constraint where conrelid = 'notify_outbox'::regclass and contype = 'c'"))}
    assert {"ck_notify_outbox_kind", "ck_notify_outbox_status"} <= checks


async def test_outbox_rejects_unknown_kind(session):
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text("insert into notify_outbox (kind, payload) values ('spam', '{}')"))


async def test_0005_sales_bot_tables(session):
    assert await _columns(session, "tg_messages") == {"id", "kind", "ref_id", "chat_id", "message_id", "created_at"}
    assert await _columns(session, "staff_invites") == {
        "id", "token_hash", "role", "created_by", "created_at", "expires_at", "used_at"}
    assert await _columns(session, "order_follows") == {"id", "order_id", "token_hash", "created_at"}
    assert await _columns(session, "tg_updates") == {"update_id", "seen_at"}
    assert "status_changed_at" in await _columns(session, "orders")
    assert "status_changed_at" in await _columns(session, "course_applications")


async def test_tg_messages_one_copy_per_chat(session):
    from sqlalchemy.exc import IntegrityError
    await session.execute(text(
        "insert into tg_messages (kind, ref_id, chat_id, message_id) values ('order', 1, 10, 100)"))
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text(
                "insert into tg_messages (kind, ref_id, chat_id, message_id) values ('order', 1, 10, 101)"))
