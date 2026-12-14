"""Where the page gets its catalog (API -> this browser's last copy -> snapshot file), CSP, and hostile data."""
import copy

import pytest

from .conftest import snapshot_catalog

pytestmark = pytest.mark.site

PRICE = 123456
PRICE_TEXT = "123 456"
XSS = '<img src=x onerror="window.__xss=1">'

CSP_SPY = """
window.__csp = [];
document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));
"""


def _with_price(price=PRICE):
    data = copy.deepcopy(snapshot_catalog())
    data["products"][0]["price"] = price
    return data


def _source(p):
    return p.page.evaluate("document.documentElement.dataset.catalogSource")


def _shop_text(p):
    return p.page.locator("#shop").inner_text()


def test_renders_from_api(page_at):
    p = page_at(390, api=_with_price())
    assert _source(p) == "api"
    assert PRICE_TEXT in _shop_text(p)
    assert p.errors == []


def test_falls_back_to_cache_when_api_down(page_at):
    p = page_at(390, api=_with_price())
    assert _source(p) == "api"
    ctx = p.page.context
    ctx.unroute("**/api/catalog")
    ctx.route("**/api/catalog", lambda route: route.fulfill(status=500, json={"error": "internal"}))
    p.page.reload(wait_until="load")
    p.page.wait_for_function("document.documentElement.dataset.catalogSource !== undefined")
    assert _source(p) == "cache"
    assert PRICE_TEXT in _shop_text(p)  # the last good copy, not the snapshot


def test_falls_back_to_snapshot_first_visit_api_down(page_at):
    p = page_at(390, api="down")
    assert _source(p) == "snapshot"
    first = snapshot_catalog()["products"][0]["name"]["qq"]
    assert first in _shop_text(p)


def test_malformed_payload_counts_as_down(page_at):
    p = page_at(390, api={"salon": {}, "products": "nope"})
    assert _source(p) == "snapshot"


def test_no_csp_violations(page_at):
    p = page_at(390, init_script=CSP_SPY)
    page = p.page
    page.mouse.wheel(0, 4000)
    page.wait_for_timeout(1500)
    page.locator("[data-open-product]").first.click()
    page.wait_for_timeout(2500)  # the 3D product viewer loads three.js here
    assert page.evaluate("window.__csp") == []
    assert p.errors == []


def test_xss_payload_rendered_as_text(page_at):
    data = _with_price()
    prod = data["products"][0]
    prod["name"] = {lang: XSS for lang in ("qq", "uz", "ru", "en")}
    prod["image"] = "javascript:window.__xss=2"
    data["masters"][0]["bookingUrl"] = "javascript:window.__xss=3"
    dialogs = []
    p = page_at(390, api=data)
    page = p.page
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    page.wait_for_timeout(500)
    assert page.locator(".product-title").first.inner_text() == XSS
    assert page.evaluate("window.__xss") is None
    assert page.locator('#shop img[src="x"]').count() == 0
    assert page.locator('a[href^="javascript:"], img[src^="javascript:"]').count() == 0
    page.locator("[data-open-product]").first.click()
    page.wait_for_timeout(800)
    assert page.evaluate("window.__xss") is None and dialogs == []
