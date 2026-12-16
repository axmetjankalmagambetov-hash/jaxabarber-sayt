"""GET /api/site-config: the card for transfers (stage 5b) comes from PAY_CARD_NUMBER / PAY_CARD_HOLDER."""
from jaxa_api import db as db_module
from jaxa_api.config import load_settings
from jaxa_api.db import make_engine
from jaxa_api.routes import site_config
from tests_helpers import DEAD_ASYNC_URL


def use(monkeypatch, number: str, holder: str = "NAMUNA EGASI"):
    monkeypatch.setenv("PAY_CARD_NUMBER", number)
    monkeypatch.setenv("PAY_CARD_HOLDER", holder)
    settings = load_settings(_env_file=None)
    monkeypatch.setattr(site_config, "get_settings", lambda: settings)


async def test_site_config_card_null_when_unset(monkeypatch, plain_client):
    use(monkeypatch, "")
    db_module.set_engine(make_engine(DEAD_ASYNC_URL))
    assert (await plain_client.get("/api/site-config")).json()["card"] is None


async def test_site_config_card_grouped(monkeypatch, plain_client):
    use(monkeypatch, " 8600 1234-1234 1234 ")
    db_module.set_engine(make_engine(DEAD_ASYNC_URL))
    assert (await plain_client.get("/api/site-config")).json()["card"] == {
        "number": "8600 1234 1234 1234", "holder": "NAMUNA EGASI"}
