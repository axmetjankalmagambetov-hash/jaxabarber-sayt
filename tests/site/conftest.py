"""Browser tests of the site in web/obsidian-ice-design (pytest-playwright, installed MS Edge).

The page is served by the API app itself (SERVE_STATIC=1), so the tests see the real security headers (CSP).
There is no database here: /api/catalog is answered in the browser from the committed snapshot by default
(page_at(..., api=...) changes that: "down" = HTTP 500, "real" = no stand-in, a dict = that payload)."""
import json
import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

# never a real database here (main.py builds an app on import, which reads these)
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://nobody:x@127.0.0.1:1/none")

from jaxa_api.config import Settings
from jaxa_api.main import create_app

SITE_DIR = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design"
SNAPSHOT = SITE_DIR / "data" / "catalog.snapshot.json"
PHONES = (360, 390, 412)
DESKTOP = 1440


def snapshot_catalog() -> dict:
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def site_url():
    settings = Settings(_env_file=None, app_env="test", database_url="postgresql://nobody:x@127.0.0.1:1/none",
                        serve_static=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(settings), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 15
    while not server.started:
        if time.time() > deadline:
            raise RuntimeError("site server did not start")
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/"
    server.should_exit = True
    thread.join(timeout=5)


def _api_stand_in(ctx, api):
    if api == "real":
        return
    # stage 6A routes need the database: logged out, events accepted, no reviews (tests add their own routes later)
    ctx.route("**/api/me", lambda route: route.fulfill(status=200, json={"loggedIn": False}))
    ctx.route("**/api/events", lambda route: route.fulfill(status=204, body=""))
    ctx.route("**/api/reviews?*", lambda route: route.fulfill(
        status=200, json={"reviews": [], "count": 0, "average": None}))
    if api == "down":
        ctx.route("**/api/catalog", lambda route: route.fulfill(status=500, json={"error": "internal"}))
        return
    body = snapshot_catalog() if api == "snapshot" else api
    ctx.route("**/api/catalog", lambda route: route.fulfill(status=200, json=body))


class Page:
    """A page plus the console errors and page errors it collected."""

    def __init__(self, page):
        self.page = page
        self.errors = []
        page.on("console", lambda m: m.type == "error" and self.errors.append(f"console: {m.text}"))
        page.on("pageerror", lambda e: self.errors.append(f"pageerror: {e}"))


@pytest.fixture
def page_at(browser, site_url):
    """page_at(width, path="") -> Page: a fresh context at that width (phones get touch + mobile)."""
    contexts = []

    def make(width, path="", init_script=None, api="snapshot"):
        phone = width < 768
        ctx = browser.new_context(
            viewport={"width": width, "height": 800 if phone else 900},
            is_mobile=phone,
            has_touch=phone,
            device_scale_factor=2 if phone else 1,
        )
        contexts.append(ctx)
        if init_script:
            ctx.add_init_script(init_script)
        _api_stand_in(ctx, api)
        p = Page(ctx.new_page())
        p.page.goto(site_url + path, wait_until="load")
        p.page.wait_for_function("document.documentElement.dataset.catalogSource !== undefined", timeout=15000)
        return p

    yield make
    for ctx in contexts:
        ctx.close()
