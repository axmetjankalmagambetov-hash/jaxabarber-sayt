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


async def _check_def(session, table: str, name: str) -> str:
    return (await session.execute(text(
        "select pg_get_constraintdef(oid) from pg_constraint where conrelid = cast(:t as regclass) and conname = :n"),
        {"t": table, "n": name})).scalar_one()


async def test_0006_card_transfer(session):
    assert await _columns(session, "payment_receipts") == {
        "id", "order_id", "image", "mime", "size", "tg_file_id", "created_at", "sent_at"}
    assert "card_transfer" in await _check_def(session, "orders", "ck_orders_payment_method")
    assert "card_transfer" in await _check_def(session, "payments", "ck_payments_provider")
    assert "checking" in await _check_def(session, "orders", "ck_orders_payment_status")
    assert "receipt" in await _check_def(session, "tg_messages", "ck_tg_messages_kind")
    uniques = {r[0] for r in await session.execute(text(
        "select conname from pg_constraint where conrelid = 'payment_receipts'::regclass and contype = 'u'"))}
    assert "uq_payment_receipts_order_id" in uniques


async def test_0007_auth(session):
    assert await _columns(session, "login_requests") == {
        "id", "token_hash", "browser_hash", "tg_id", "status", "customer_id", "created_at", "expires_at"}
    assert await _columns(session, "login_codes") == {
        "id", "customer_id", "code_hash", "tries", "created_at", "expires_at", "used_at"}
    assert await _columns(session, "sessions") == {
        "id", "token_hash", "customer_id", "created_at", "expires_at", "last_seen_at", "revoked_at"}
    indexes = {r[0] for r in await session.execute(text(
        "select indexname from pg_indexes where tablename = 'reviews'"))}
    assert {"uq_reviews_customer_product", "uq_reviews_customer_master"} <= indexes


async def test_0010_admin(session):
    assert "parts" in await _columns(session, "order_items")
    assert "spin" in await _check_def(session, "product_media", "ck_product_media_kind")
    indexes = {r[0] for r in await session.execute(text(
        "select indexname from pg_indexes where tablename = 'audit_log'"))}
    assert "ix_audit_log_created_at" in indexes


async def test_0011_stats_indexes(session):
    indexes = {r[0] for r in await session.execute(text("select indexname from pg_indexes"))}
    assert {"ix_orders_created_at", "ix_events_kind_created_at", "ix_course_applications_created_at"} <= indexes


async def test_new_bundle_order_line_keeps_its_parts(client, session):
    from test_orders import order_body, post
    r = await post(client, order_body(items=[{"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}]))
    parts = (await session.execute(text(
        "select oi.parts from order_items oi join orders o on o.id = oi.order_id where o.number = :n"),
        {"n": r.json()["number"]})).scalar_one()
    assert len(parts) == 2 and all(qty == 1 for _, qty in parts)
