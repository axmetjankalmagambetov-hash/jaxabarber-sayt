"""On Livops the server tells Telegram its own webhook address at startup, with the token and secret it holds itself,
so the owner never has to type the secret twice (2026-12-16: a hand-typed copy did not match -> every update 403)."""
import pytest

from jaxa_api.config import load_settings
from jaxa_api.services import webhook_autoset
from tests_helpers import FakeTelegram

SECRET = "s" * 40


def settings(monkeypatch, env="production", url="https://jaxabarber-v9ec.livops.app", token="123:TEST"):
    monkeypatch.setenv("APP_ENV", env)
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost/db")
    monkeypatch.setenv("TG_WEBHOOK_SECRET", SECRET)
    monkeypatch.setenv("API_PUBLIC_URL", url)
    if token:
        monkeypatch.setenv("SALES_BOT_TOKEN", token)
    else:
        monkeypatch.delenv("SALES_BOT_TOKEN", raising=False)
    return load_settings(_env_file=None)


def test_runs_only_in_production_with_bot_and_https(monkeypatch):
    assert webhook_autoset.should_set(settings(monkeypatch))
    assert not webhook_autoset.should_set(settings(monkeypatch, env="test"))
    assert not webhook_autoset.should_set(settings(monkeypatch, env="local"))
    assert not webhook_autoset.should_set(settings(monkeypatch, token=""))
    assert not webhook_autoset.should_set(settings(monkeypatch, url="http://x.uz"))


@pytest.mark.asyncio
async def test_sets_own_url_and_secret(monkeypatch):
    tg = FakeTelegram()
    ok = await webhook_autoset.set_own_webhook(settings(monkeypatch, url="https://a.livops.app/"), tg)
    assert ok
    assert tg.webhooks == [("https://a.livops.app/api/tg/webhook", SECRET)]
