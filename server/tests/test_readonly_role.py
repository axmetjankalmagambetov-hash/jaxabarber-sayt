import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from jaxa_api.models import PII_TABLES, READONLY_TABLES

pytestmark = pytest.mark.db


async def test_readonly_cannot_select_customers(session):
    await session.execute(text("SET LOCAL ROLE jaxa_readonly"))
    assert (await session.execute(text("select count(*) from products"))).scalar_one() == 6
    for table in PII_TABLES:
        with pytest.raises(DBAPIError) as err:
            async with session.begin_nested():
                await session.execute(text(f"select 1 from {table} limit 1"))
        assert "permission denied" in str(err.value)


def test_readonly_list_has_no_personal_data():
    assert not set(READONLY_TABLES) & set(PII_TABLES)
