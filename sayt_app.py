"""The site as a small WSGI app: pages rendered from data.json + the editor's overrides, and the editor's API.

Same code on Vercel (api/sayt.py, a Python function behind rewrites; static files stay static) and locally
(preview.py, which also serves the static files). Standard library + Jinja2 only.

    GET  /  /qq/  /ru/            the page (or /api/sayt?lang=uz|qq|ru through a rewrite)
    GET  ...?tahrir=1             the DRAFT page, only with an editor session (private, never cached)
    POST /api/editor/login        {login, password}            -> session cookie
    POST /api/editor/logout
    GET  /api/editor/state        schema + current values + what changed
    POST /api/editor/draft        {rev, changes: {key: value}}  -> the draft
    POST /api/editor/publish      {rev}                         -> visitors see it (CDN: within ~60 s)
    POST /api/editor/discard
    GET  /api/editor/versions
    POST /api/editor/restore      {rev}                         -> that version becomes the draft
    POST /api/editor/password     {old, new} (master) | {new} (owner: resets the master's password)
    POST /api/editor/upload       raw WebP / JPEG body (shrunk in the browser) -> {path: "foto/<hash>.webp"}
    GET  /foto/<hash>.webp        an uploaded picture (immutable, cached for a year)

Public pages are cached by the CDN (s-maxage=60, stale-while-revalidate), so a cold function start is never on a
visitor's path. If the store cannot be reached, the page is rendered from data.json alone (never an error page).
"""
import json
import mimetypes
import os
import sys
import traceback
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs

import auth
import build
import content

PAGE_CACHE = "public, max-age=0, s-maxage=60, stale-while-revalidate=86400"
LANG_PATHS = {"/": "uz", "/index.html": "uz", "/qq": "qq", "/qq/": "qq", "/ru": "ru", "/ru/": "ru"}
MAX_BODY = 64 * 1024


def make_app(data_path: Path, site: dict, *, static_dir: Path | None = None, store=None, env=None):
    env = os.environ if env is None else env
    slug, secret = site["slug"], env.get("SESSION_SECRET")
    store = store if store is not None else content.store_from_env(env)
    texts_base = build.load_texts()
    template = build.environment().get_template("usta.html")

    def load_data() -> dict:
        return json.loads(Path(data_path).read_text(encoding="utf-8"))

    def respond(start_response, status: str, body: bytes, headers: list) -> list:
        start_response(status, headers + [("Content-Length", str(len(body))), ("X-Content-Type-Options", "nosniff")])
        return [body]

    def as_json(start_response, status: str, payload: dict, extra: list | None = None) -> list:
        body = json.dumps(payload, ensure_ascii=False).encode()
        return respond(start_response, status, body, [("Content-Type", "application/json; charset=utf-8"),
                                                      ("Cache-Control", "no-store"), ("X-Robots-Tag", "noindex")]
                       + (extra or []))

    def session_of(environ) -> dict | None:
        cookie = SimpleCookie(environ.get("HTTP_COOKIE", ""))
        return auth.read_session(cookie[auth.COOKIE].value if auth.COOKIE in cookie else None, secret)

    def cookie_header(environ, token: str, max_age: int) -> tuple:
        host = environ.get("HTTP_HOST", "").split(":")[0]
        secure = "" if host in ("localhost", "127.0.0.1") else "; Secure"
        return ("Set-Cookie", f"{auth.COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}{secure}")

    def same_origin(environ) -> bool:
        origin = environ.get("HTTP_ORIGIN")
        if not origin:
            return False
        host = environ.get("HTTP_X_FORWARDED_HOST") or environ.get("HTTP_HOST", "")
        return origin.split("://", 1)[-1] == host

    def client(environ) -> str:
        forwarded = environ.get("HTTP_X_FORWARDED_FOR", "")
        return (forwarded.split(",")[0].strip() or environ.get("HTTP_X_REAL_IP") or environ.get("REMOTE_ADDR") or "?")[:64]

    def body_of(environ) -> dict:
        try:
            size = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            size = 0
        if size > MAX_BODY:
            raise content.Invalid("Juda katta soʻrov")
        raw = environ["wsgi.input"].read(size) if size else b""
        try:
            data = json.loads(raw or b"{}")
        except ValueError:
            raise content.Invalid("Notoʻgʻri soʻrov") from None
        if not isinstance(data, dict):
            raise content.Invalid("Notoʻgʻri soʻrov")
        return data

    # ------------------------------------------------------------------ pages
    def page(environ, start_response, lang: str, query: dict) -> list:
        data = load_data()
        session = session_of(environ)
        editing = bool(session) and "tahrir" in query
        fields = {}
        if store is not None:
            try:
                box = content.Content(store, slug)
                fields = (box.working() if editing else box.published())["fields"]
            except Exception:  # noqa: BLE001 - a store outage must never take the page down
                traceback.print_exc()
                fields = {}
        data, text_overrides = content.apply(data, fields)
        texts = {code: dict(values) for code, values in texts_base.items()}
        for key, by_lang in text_overrides.items():
            for code, text in by_lang.items():
                if code in texts and text:
                    texts[code][key] = text
        ctx = build.context(data, texts, lang, site["frames"], site["assets"])
        ctx["editing"] = editing
        html = template.render(**ctx).encode()
        headers = [("Content-Type", "text/html; charset=utf-8"),
                   ("Cache-Control", "private, no-store" if editing or "tahrir" in query else PAGE_CACHE)]
        if data.get("sample") or editing:
            headers.append(("X-Robots-Tag", "noindex, nofollow"))
        return respond(start_response, "200 OK", html, headers)

    # ------------------------------------------------------------------ the editor's API
    def api(environ, start_response, op: str) -> list:
        method = environ["REQUEST_METHOD"]
        if store is None or not secret:
            return as_json(start_response, "503 Service Unavailable",
                           {"error": "Tahrirlash hali sozlanmagan (ombor yoki SESSION_SECRET yoʻq)."})
        if method == "POST" and not same_origin(environ):
            return as_json(start_response, "403 Forbidden", {"error": "Ruxsat yoʻq"})
        if op == "login" and method == "POST":
            body = body_of(environ)
            role, message = auth.login(env, store, slug, body.get("login", ""), body.get("password", ""), client(environ))
            if not role:
                return as_json(start_response, "401 Unauthorized", {"error": message})
            token = auth.make_session(body.get("login", "").strip().lower(), role, secret)
            return as_json(start_response, "200 OK", {"ok": True, "role": role},
                           [cookie_header(environ, token, auth.SESSION_HOURS * 3600)])
        session = session_of(environ)
        if not session:
            return as_json(start_response, "401 Unauthorized", {"error": "Avval kiring."})
        who, role = session["u"], session["r"]
        box, data = content.Content(store, slug), load_data()
        if op == "logout" and method == "POST":
            return as_json(start_response, "200 OK", {"ok": True}, [cookie_header(environ, "", 0)])
        if op == "state" and method == "GET":
            work = box.working()
            return as_json(start_response, "200 OK", {
                "role": role, "user": who, "rev": work["rev"], "changed": box.changed(),
                "schema": content.schema(data), "values": content.current(data, work["fields"]),
                "sample": bool(content.apply(data, work["fields"])[0].get("sample")),
                "reviews": [{"name": r.get("name"), "text": r.get("text"), "sample": bool(r.get("sample", data.get("sample")))}
                            for r in data.get("reviews") or []],
                "bot_linked": content.bot_linked(data), "versions": len(box.versions())})
        if op == "draft" and method == "POST":
            body = body_of(environ)
            changes = body.get("changes")
            if not isinstance(changes, dict) or not changes:
                raise content.Invalid("Oʻzgarish yoʻq")
            draft = box.save_draft(body.get("rev"), changes, data, who, owner=role == "owner")
            return as_json(start_response, "200 OK", {"ok": True, "rev": draft["rev"], "changed": box.changed()})
        if op == "publish" and method == "POST":
            new = box.publish(body_of(environ).get("rev"), who)
            return as_json(start_response, "200 OK", {"ok": True, "rev": new["rev"]})
        if op == "discard" and method == "POST":
            box.discard()
            return as_json(start_response, "200 OK", {"ok": True})
        if op == "versions" and method == "GET":
            return as_json(start_response, "200 OK", {"versions": box.versions()})
        if op == "restore" and method == "POST":
            draft = box.restore(body_of(environ).get("rev"), who)
            return as_json(start_response, "200 OK", {"ok": True, "rev": draft["rev"]})
        if op == "upload" and method == "POST":
            try:
                size = int(environ.get("CONTENT_LENGTH") or 0)
            except ValueError:
                size = 0
            if size > content.MAX_IMAGE:
                raise content.Invalid("Rasm juda katta (600 KB gacha)")
            path = content.save_image(store, slug, environ["wsgi.input"].read(size) if size else b"")
            return as_json(start_response, "200 OK", {"ok": True, "path": path})
        if op == "password" and method == "POST":
            body = body_of(environ)
            new = body.get("new") or ""
            if len(new) < 10:
                raise content.Invalid("Yangi parol kamida 10 ta belgi boʻlsin")
            if role == "editor":
                stored = auth.accounts(env, store, slug).get(who, (None, None))[1]
                if not auth.check_password(body.get("old") or "", stored):
                    raise content.Invalid("Eski parol notoʻgʻri")
            store.set(f"{slug}:auth", {"hash": auth.hash_password(new), "by": who})
            return as_json(start_response, "200 OK", {"ok": True})
        return as_json(start_response, "404 Not Found", {"error": "Topilmadi"})

    # ------------------------------------------------------------------ local static files (preview only)
    def static(environ, start_response, path: str) -> list | None:
        if static_dir is None:
            return None
        target = (Path(static_dir) / path.lstrip("/")).resolve()
        if not str(target).startswith(str(Path(static_dir).resolve())) or not target.is_file():
            return None
        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if target.suffix == ".avif":
            kind = "image/avif"
        return respond(start_response, "200 OK", target.read_bytes(), [("Content-Type", kind), ("Cache-Control", "no-cache")])

    def app(environ, start_response):
        path = environ.get("PATH_INFO") or "/"
        query = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
        try:
            op = path[len("/api/editor/"):] if path.startswith("/api/editor/") else (query.get("op") or [None])[0]
            if op:
                return api(environ, start_response, op)
            lang = (query.get("lang") or [None])[0] if path.startswith("/api/") else LANG_PATHS.get(path)
            if lang in ("uz", "qq", "ru"):
                return page(environ, start_response, lang, query)
            name = path[len("/foto/"):] if path.startswith("/foto/") else (query.get("foto") or [None])[0]
            if name:
                found = content.load_image(store, slug, name) if store is not None else None
                if not found:
                    return respond(start_response, "404 Not Found", b"Not found", [("Content-Type", "text/plain")])
                kind, raw = found
                return respond(start_response, "200 OK", raw, [("Content-Type", kind),
                                                               ("Cache-Control", "public, max-age=31536000, immutable")])
            served = static(environ, start_response, path)
            if served is not None:
                return served
            return respond(start_response, "404 Not Found", b"Not found", [("Content-Type", "text/plain")])
        except content.Invalid as error:
            return as_json(start_response, "400 Bad Request", {"error": str(error)})
        except content.Conflict:
            return as_json(start_response, "409 Conflict", {"error": "Boshqa joyda saqlandi. Sahifani yangilang."})
        except Exception:  # noqa: BLE001
            traceback.print_exc(file=sys.stderr)
            return as_json(start_response, "500 Internal Server Error", {"error": "Xatolik. Keyinroq urinib koʻring."})

    return app
