"""GET /api/site-config: the card for transfers (stage 5b; since stage 7 the `payment_card` setting wins over
PAY_CARD_NUMBER / PAY_CARD_HOLDER, see test_admin_settings.py). With the database down the card is off: an order
cannot be placed then anyway."""
from jaxa_api import db as db_module
from jaxa_api.config import load_settings
from jaxa_api.db import make_engine
from jaxa_api.services import payment_card
from tests_helpers import DEAD_ASYNC_URL


def use(monkeypatch, number: str, holder: str = "NAMUNA EGASI"):
    monkeypatch.setenv("PAY_CARD_NUMBER", number)
    monkeypatch.setenv("PAY_CARD_HOLDER", holder)
    settings = load_settings(_env_file=None)
    monkeypatch.setattr(payment_card, "get_settings", lambda: settings)


async def test_site_config_card_null_when_unset(monkeypatch, plain_client):
    use(monkeypatch, "")
    db_module.set_engine(make_engine(DEAD_ASYNC_URL))
    assert (await plain_client.get("/api/site-config")).json()["card"] is None


async def test_site_config_card_null_when_database_down(monkeypatch, plain_client):
    use(monkeypatch, "8600123412341234")
    db_module.set_engine(make_engine(DEAD_ASYNC_URL))
    assert (await plain_client.get("/api/site-config")).json()["card"] is None


def test_card_grouped_by_four():
    assert payment_card.grouped({"number": "8600123412341234", "holder": "NAMUNA EGASI"}) == {
        "number": "8600 1234 1234 1234", "holder": "NAMUNA EGASI"}


def test_card_setting_validation():
    assert payment_card.valid({"number": "8600123412341234", "holder": " A "}) == {
        "number": "8600123412341234", "holder": "A"}
    for bad in (None, {}, {"number": "8600 1234 1234 1234", "holder": "A"}, {"number": "123", "holder": "A"},
                {"number": "8600123412341234"}):
        assert payment_card.valid(bad) is None
