import pytest

from jaxa_api.config import ConfigError, asyncpg_url, load_settings


def test_missing_database_url_names_the_variable(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ConfigError) as err:
        load_settings(_env_file=None)
    assert "DATABASE_URL" in str(err.value)


def test_error_never_shows_the_value(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql://user:secret-pass@host/db")
    with pytest.raises(ConfigError) as err:
        load_settings(_env_file=None)
    assert "secret-pass" not in str(err.value)


def test_host_urls_become_asyncpg():
    assert asyncpg_url("postgres://u:p@h:5432/d") == "postgresql+asyncpg://u:p@h:5432/d"
    assert asyncpg_url("postgresql://u:p@h/d") == "postgresql+asyncpg://u:p@h/d"


def test_production_hides_docs(monkeypatch):
    from jaxa_api.main import create_app

    monkeypatch.setenv("APP_ENV", "production")
    app = create_app(load_settings(_env_file=None))
    assert app.docs_url is None and app.openapi_url is None
