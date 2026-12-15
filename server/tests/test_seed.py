import pytest
from sqlalchemy import func, select

from jaxa_api import models as m
from jaxa_api.seed import seed

pytestmark = pytest.mark.db

EXPECTED = {m.Master: 3, m.MasterWork: 6, m.Product: 6, m.Bundle: 3, m.Course: 3}


async def _counts(session):
    out = {}
    for model in (*EXPECTED, m.MasterService, m.Category, m.BundleItem, m.MasterPortfolio, m.Setting):
        out[model.__tablename__] = (await session.execute(select(func.count()).select_from(model))).scalar_one()
    return out


async def test_seed_is_idempotent(session, catalog_js):
    before = await _counts(session)  # the engine fixture seeded once already
    assert {k: before[k.__tablename__] for k in EXPECTED} == {k: v for k, v in EXPECTED.items()}
    await seed(session, catalog_js)
    await seed(session, catalog_js)
    assert await _counts(session) == before


async def test_sample_flags_kept(session):
    rows = dict((await session.execute(select(m.Master.slug, m.Master.sample))).all())
    assert rows == {"jaxa": False, "dawlet": True, "azamat": True}


async def test_unknown_values_stay_null(session):
    salon = (await session.get(m.Setting, "salon")).value
    delivery = (await session.get(m.Setting, "delivery")).value
    assert salon["phone"] is None and salon["map"] is None and salon["instagram"] is None
    assert delivery["fee"] is None and delivery["free_threshold"] == 200000
    legal = (await session.get(m.Setting, "legal")).value
    assert legal == {"businessName": None, "ownerForm": None, "address": None, "taxId": None, "phone": None}
