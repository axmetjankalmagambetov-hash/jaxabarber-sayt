"""Pure parts of login (stage 6A): cookie names and flags, code hashing."""
from jaxa_api.config import load_settings
from jaxa_api.services import auth


def test_session_cookie_flags_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SESSION_SECRET", "p" * 40)
    monkeypatch.setenv("SITE_URL", "https://x.example")
    c = auth.cookie_opts(load_settings(_env_file=None))
    assert c.session == "__Host-jb_session" and c.login == "__Host-jb_login" and c.secure is True


def test_session_cookie_local_names(monkeypatch):
    c = auth.cookie_opts(load_settings(_env_file=None))  # APP_ENV=test
    assert c.session == "jb_session" and c.login == "jb_login" and c.secure is False


def test_code_hash_depends_on_secret(monkeypatch):
    from tests_helpers import use_env
    done = use_env(monkeypatch, SESSION_SECRET="a" * 40)
    one = auth.code_hash("123456")
    done()
    done = use_env(monkeypatch, SESSION_SECRET="b" * 40)
    try:
        assert auth.code_hash("123456") != one and "123456" not in one
    finally:
        done()


def test_tokens_are_long_and_random():
    a, b = auth.new_token(), auth.new_token()
    assert a != b and len(a) >= 43


def test_mask_phone():
    from jaxa_api.routes.me import mask_phone
    assert mask_phone("+998901112233") == "+998 ** *** 22 33"
    assert mask_phone("+71234567890") == "+7********90"
    assert mask_phone(None) is None


def test_review_short_name():
    from jaxa_api.routes.reviews import short_name
    assert short_name("Aziz Valiyev") == "Aziz V." and short_name("Aziz") == "Aziz" and short_name(None) == "—"
