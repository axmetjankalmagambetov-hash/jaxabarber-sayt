"""The hidden editor (P7): the master changes his own site; the server checks who he is and what he may change."""
import io
import json
import re
from pathlib import Path

import pytest

import auth
import build
from content import FileStore
from sayt_app import make_app

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "ustalar" / "jaxabarber" / "data.json"
PASSWORD = "test-parol-12345"
SITE = {"slug": "jaxabarber", "frames": 120, "assets": "test"}


@pytest.fixture(scope="module")
def password_hash():
    return auth.hash_password(PASSWORD)


@pytest.fixture
def client(tmp_path, password_hash):
    env = {"SESSION_SECRET": "s" * 32, "EDITOR_LOGIN": "jaxa", "EDITOR_PASSWORD_HASH": password_hash}
    data = tmp_path / "data.json"
    data.write_text(DATA.read_text(encoding="utf-8"), encoding="utf-8")
    store = FileStore(tmp_path / "store.json")
    return Client(make_app(data, SITE, store=store, env=env), store, data)


class Client:
    def __init__(self, app, store, data):
        self.app, self.store, self.data, self.cookie = app, store, data, ""

    def call(self, method, path, body=None, origin="http://localhost:8010", query=""):
        raw = json.dumps(body).encode() if body is not None else b""
        environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "HTTP_HOST": "localhost:8010",
                   "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw), "REMOTE_ADDR": "10.0.0.1",
                   "HTTP_COOKIE": self.cookie}
        if origin:
            environ["HTTP_ORIGIN"] = origin
        result = {}

        def start_response(status, headers):
            result["status"], result["headers"] = int(status.split()[0]), headers
        payload = b"".join(self.app(environ, start_response))
        for key, value in result["headers"]:
            if key == "Set-Cookie":
                self.cookie = value.split(";")[0]
        result["body"] = payload.decode()
        result["json"] = json.loads(payload) if dict(result["headers"]).get("Content-Type", "").startswith("application/json") else None
        return result

    def login(self, password=PASSWORD):
        return self.call("POST", "/api/editor/login", {"login": "Jaxa", "password": password})


def test_login_sets_a_safe_session_cookie(client):
    answer = client.login()
    assert answer["status"] == 200 and answer["json"]["role"] == "editor"
    cookie = dict(answer["headers"])["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
    assert client.call("GET", "/api/editor/state")["json"]["user"] == "jaxa"


def test_wrong_password_five_times_locks_for_15_minutes(client):
    for _ in range(5):
        assert client.login("notogri-parol")["status"] == 401
    answer = client.login()  # even the right password now waits
    assert answer["status"] == 401 and "15 daqiqa" in answer["json"]["error"]


def test_nothing_without_a_session_or_from_another_site(client):
    assert client.call("GET", "/api/editor/state")["status"] == 401
    assert client.call("POST", "/api/editor/draft", {"rev": 0, "changes": {"name": "X"}})["status"] == 401
    client.login()
    evil = client.call("POST", "/api/editor/draft", {"rev": 0, "changes": {"name": "X"}}, origin="https://evil.example")
    assert evil["status"] == 403
    assert client.call("POST", "/api/editor/draft", {"rev": 0, "changes": {"name": "X"}}, origin=None)["status"] == 403


def test_edit_publish_and_visitors_see_it(client):
    client.login()
    rev = client.call("GET", "/api/editor/state")["json"]["rev"]
    changes = {"bio": {"uz": "Yangi matn. Har bir mijozga e'tibor.", "qq": "Jańa tekst."},
               "text.web_final_title": {"uz": "Hoziroq yoziling"},
               "services": [{"id": 1, "name": {"uz": "Soch olish"}, "minutes": 40, "price": 70000}],
               "hours": [{"open": "10:00", "close": "20:00"}] * 6 + [{"open": None, "close": None}]}
    answer = client.call("POST", "/api/editor/draft", {"rev": rev, "changes": changes})
    assert answer["status"] == 200, answer
    assert "bio" in answer["json"]["changed"]
    page = client.call("GET", "/")["body"]
    assert "Yangi matn" not in page  # a draft is only for the master
    draft_page = client.call("GET", "/", query="tahrir=1")
    assert "Yangi matn" in draft_page["body"] and dict(draft_page["headers"])["Cache-Control"] == "private, no-store"
    assert client.call("POST", "/api/editor/publish", {"rev": answer["json"]["rev"]})["status"] == 200
    client.cookie = ""  # a visitor
    page = client.call("GET", "/")
    assert "Yangi matn. Har bir mijozga eʼtibor." in page["body"] and "Hoziroq yoziling" in page["body"]
    assert f"70{build.NARROW}000" in page["body"] and f"60{build.NARROW}000" not in page["body"]
    assert "s-maxage=60" in dict(page["headers"])["Cache-Control"]
    assert "Jańa tekst." in client.call("GET", "/qq/")["body"]


def test_what_the_master_types_is_escaped_and_checked(client):
    client.login()
    rev = client.call("GET", "/api/editor/state")["json"]["rev"]
    answer = client.call("POST", "/api/editor/draft", {"rev": rev, "changes": {"name": "<script>alert(1)</script>"}})
    assert answer["status"] == 200
    page = client.call("GET", "/", query="tahrir=1")["body"]
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page
    rev = answer["json"]["rev"]
    for bad in ({"phone": "12345"}, {"experience_years": 500}, {"bio": {"uz": "x" * 401}},
                {"hours": [{"open": "20:00", "close": "09:00"}] * 7}, {"instagram": "bad name!"}):
        assert client.call("POST", "/api/editor/draft", {"rev": rev, "changes": bad})["status"] == 400, bad


def test_numbers_and_reviews_from_customers_are_never_editable(client):
    client.login()
    rev = client.call("GET", "/api/editor/state")["json"]["rev"]
    for forbidden in ({"rating": 5.0}, {"visits": 9999}, {"reviews": []}, {"start": "x"}, {"sample": False}):
        assert client.call("POST", "/api/editor/draft", {"rev": rev, "changes": forbidden})["status"] == 400, forbidden


def test_a_master_in_the_bot_changes_prices_in_the_bot(client):
    data = json.loads(client.data.read_text(encoding="utf-8")) | {"start": "s_jaxabarber"}
    client.data.write_text(json.dumps(data), encoding="utf-8")
    client.login()
    state = client.call("GET", "/api/editor/state")["json"]
    locked = {f["key"] for f in state["schema"] if f["locked"]}
    assert locked == {"services", "hours", "rules"}
    answer = client.call("POST", "/api/editor/draft", {"rev": state["rev"], "changes": {"services": []}})
    assert answer["status"] == 400 and "botda" in answer["json"]["error"]


def test_a_stale_save_is_refused_and_versions_can_be_restored(client):
    client.login()
    rev = client.call("GET", "/api/editor/state")["json"]["rev"]
    first = client.call("POST", "/api/editor/draft", {"rev": rev, "changes": {"name": "Birinchi"}})["json"]["rev"]
    assert client.call("POST", "/api/editor/draft", {"rev": rev, "changes": {"name": "Eski"}})["status"] == 409
    client.call("POST", "/api/editor/publish", {"rev": first})
    second = client.call("POST", "/api/editor/draft", {"rev": client.call("GET", "/api/editor/state")["json"]["rev"],
                                                       "changes": {"name": "Ikkinchi"}})["json"]["rev"]
    client.call("POST", "/api/editor/publish", {"rev": second})
    versions = client.call("GET", "/api/editor/versions")["json"]["versions"]
    assert len(versions) == 1
    restored = client.call("POST", "/api/editor/restore", {"rev": versions[0]["rev"]})["json"]["rev"]
    client.call("POST", "/api/editor/publish", {"rev": restored})
    assert '<span class="name__in">Birinchi</span>' in client.call("GET", "/")["body"]


def test_the_master_changes_his_password(client):
    client.login()
    assert client.call("POST", "/api/editor/password", {"old": "notogri", "new": "yangi-parol-2026"})["status"] == 400
    assert client.call("POST", "/api/editor/password", {"old": PASSWORD, "new": "yangi-parol-2026"})["status"] == 200
    client.cookie = ""
    assert client.login()["status"] == 401
    assert client.login("yangi-parol-2026")["status"] == 200


def test_the_page_survives_a_broken_store(tmp_path, password_hash):
    class Broken:
        def get(self, key):
            raise ConnectionError("store down")
        set = delete = incr = get

    env = {"SESSION_SECRET": "s" * 32, "EDITOR_LOGIN": "jaxa", "EDITOR_PASSWORD_HASH": password_hash}
    app = make_app(DATA, SITE, store=Broken(), env=env)
    page = Client(app, None, DATA).call("GET", "/ru/")
    assert page["status"] == 200 and "Стрижка" in page["body"]


def test_no_secret_in_the_built_site_and_no_editor_code_for_visitors(tmp_path):
    out = build.build("jaxabarber", dist=tmp_path, editor=True)
    assert (out / "api" / "sayt.py").exists() and (out / "api" / "_sayt" / "templates" / "usta.html").exists()
    config = json.loads((out / "vercel.json").read_text(encoding="utf-8"))
    assert {"source": "/qq/", "destination": "/api/sayt?lang=qq"} in config["rewrites"]
    assert not (out / "index.html").exists()  # the function renders the pages
    real_hash = re.compile(r"scrypt\$\d+\$\d+\$\d+\$[A-Za-z0-9_-]{16,}\$[A-Za-z0-9_-]{16,}")
    for path in out.rglob("*"):
        if path.is_file() and path.suffix in (".py", ".json", ".html", ".js", ".txt"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert not real_hash.search(text) and not re.search(r"SESSION_SECRET=\S", text), path
    page = Client(make_app(DATA, SITE, store=None, env={}), None, DATA).call("GET", "/")["body"]  # a visitor
    assert "editor.js" not in page


def test_profile_links_are_cleaned_up(client):
    client.login()
    rev = client.call("GET", "/api/editor/state")["json"]["rev"]
    answer = client.call("POST", "/api/editor/draft", {"rev": rev, "changes": {
        "telegram": "https://t.me/jaxa_barber", "youtube": "https://youtube.com/@jaxangirabdimuratov?si=P8ZyXGNJ"}})
    assert answer["status"] == 200, answer
    values = client.call("GET", "/api/editor/state")["json"]["values"]
    assert values["telegram"] == "jaxa_barber" and values["youtube"] == "https://www.youtube.com/@jaxangirabdimuratov"
    rev = answer["json"]["rev"]
    for bad in ({"telegram": "ab"}, {"youtube": "https://youtu.be/dQw4w9WgXcQ"}, {"youtube": "https://evil.example/@x"}):
        assert client.call("POST", "/api/editor/draft", {"rev": rev, "changes": bad})["status"] == 400, bad


def test_a_draft_url_is_never_cached_even_without_a_session(client):
    page = client.call("GET", "/", query="tahrir=1")  # a stranger opening the editor URL
    assert dict(page["headers"])["Cache-Control"] == "private, no-store"


WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 24  # the first bytes of a WebP file are enough for the type check


def test_the_master_uploads_his_photo_and_it_shows_in_both_circles(client):
    assert client.call("POST", "/api/editor/upload", None)["status"] == 401  # no session, no upload
    client.login()
    raw_call = client.call  # upload sends raw bytes, not JSON

    def upload(data, kind="image/webp"):
        environ_body = data
        import io as _io
        environ = {"REQUEST_METHOD": "POST", "PATH_INFO": "/api/editor/upload", "QUERY_STRING": "", "HTTP_HOST": "localhost:8010",
                   "CONTENT_LENGTH": str(len(environ_body)), "wsgi.input": _io.BytesIO(environ_body), "REMOTE_ADDR": "10.0.0.1",
                   "HTTP_COOKIE": client.cookie, "HTTP_ORIGIN": "http://localhost:8010", "CONTENT_TYPE": kind}
        out = {}
        body = b"".join(client.app(environ, lambda status, headers: out.update(status=int(status.split()[0]))))
        return out["status"], json.loads(body)

    assert upload(b"<html>not a picture</html>")[0] == 400
    assert upload(b"\xff\xd8\xff" + b"0" * (700 * 1024))[0] == 400  # too big
    status, answer = upload(WEBP)
    assert status == 200 and re.fullmatch(r"foto/[0-9a-f]{16}\.webp", answer["path"])
    picture = raw_call("GET", "/" + answer["path"])
    assert picture["status"] == 200 and dict(picture["headers"])["Cache-Control"].endswith("immutable")
    rev = raw_call("GET", "/api/editor/state")["json"]["rev"]
    assert raw_call("POST", "/api/editor/draft", {"rev": rev, "changes": {"photo": "foto/../../etc"}})["status"] == 400
    draft = raw_call("POST", "/api/editor/draft", {"rev": rev, "changes": {"photo": answer["path"]}})
    raw_call("POST", "/api/editor/publish", {"rev": draft["json"]["rev"]})
    client.cookie = ""
    page = raw_call("GET", "/")["body"]
    assert page.count(f'src="/{answer["path"]}"') >= 2  # the header circle and the big circle in "About"
    assert raw_call("GET", "/foto/0123456789abcdef.webp")["status"] == 404
