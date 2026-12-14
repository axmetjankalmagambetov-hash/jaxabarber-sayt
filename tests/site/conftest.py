"""Browser tests of the static site in web/obsidian-ice-design (pytest-playwright, installed MS Edge)."""
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SITE_DIR = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design"
PHONES = (360, 390, 412)
DESKTOP = 1440


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):  # keep test output clean
        pass


@pytest.fixture(scope="session")
def site_url():
    handler = functools.partial(_QuietHandler, directory=str(SITE_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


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

    def make(width, path="", init_script=None):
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
        p = Page(ctx.new_page())
        p.page.goto(site_url + path, wait_until="load")
        return p

    yield make
    for ctx in contexts:
        ctx.close()
