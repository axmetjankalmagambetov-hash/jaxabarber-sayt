"""Smoke tests of the Obsidian Ice site on phones (360/390/412) and a desktop (1440)."""
import json

import pytest

from .conftest import DESKTOP, PHONES

pytestmark = pytest.mark.site

HTML_LANG = {"qq": "kaa", "uz": "uz", "ru": "ru", "en": "en"}  # data/i18n.js HTML_LANG


@pytest.mark.parametrize("width", [*PHONES, DESKTOP])
def test_page_loads_without_errors(page_at, width):
    p = page_at(width)
    assert p.page.locator("#hero").is_visible()
    p.page.wait_for_timeout(2500)  # let the lazy 3D chair load too
    assert p.errors == []


@pytest.mark.parametrize("width", PHONES)
def test_no_horizontal_overflow(page_at, width):
    p = page_at(width)
    over = p.page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert over <= 0


def test_language_switch(page_at):
    p = page_at(DESKTOP)
    page = p.page
    seen = set()
    for lang in ("qq", "uz", "ru", "en"):
        page.click("#lang-dropdown-btn")
        page.click(f"#lang-dropdown-menu [data-lang-btn='{lang}']")
        assert page.get_attribute("html", "lang") == HTML_LANG[lang]
        seen.add(page.text_content("#hero-title-line1"))
    assert len(seen) >= 3  # the hero title changes with the language
    assert p.errors == []


def _cart_count(page):
    return page.text_content("[data-cart-count]").strip()


def test_cart_add_and_qty(page_at):
    p = page_at(390)
    page = p.page
    page.locator("#shop [data-open-product]").first.click()
    page.click("#modal-add-cart-btn")
    page.keyboard.press("Escape")
    assert _cart_count(page) == "1"
    page.click("#cart-btn")
    page.locator("#cart-drawer [data-cart-inc]").first.click()
    assert _cart_count(page) == "2"
    page.locator("#cart-drawer [data-cart-dec]").first.click()
    page.locator("#cart-drawer [data-cart-dec]").first.click()
    assert _cart_count(page) == "0"
    assert p.errors == []


# Small targets that are allowed, each with a reason (none yet).
TAP_EXCEPTIONS = {}

_SMALL_TARGETS_JS = """
(sel) => {
  const out = [];
  document.querySelectorAll(sel).forEach((root) => {
    root.querySelectorAll('button, a').forEach((el) => {
      const r0 = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      // the hit area includes an invisible ::after tap zone (0.2.1), if there is one
      const af = getComputedStyle(el, '::after');
      const zone = af.content !== 'none' && af.position === 'absolute';
      const r = { width: Math.max(r0.width, zone ? parseFloat(af.width) || 0 : 0),
                  height: Math.max(r0.height, zone ? parseFloat(af.height) || 0 : 0) };
      if (!r0.width || !r0.height || cs.visibility === 'hidden' || el.closest('[hidden]')) return;
      if (el.closest('p')) return;  // inline text links inside paragraphs
      if (r.width < 44 || r.height < 44) {
        out.push((el.id || el.className || el.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
      }
    });
  });
  return out;
}
"""


def _small(page, sel):
    return [s for s in page.evaluate(_SMALL_TARGETS_JS, sel) if s.split(" ")[0] not in TAP_EXCEPTIONS]


def test_tap_targets_min_44px(page_at):
    p = page_at(390)
    page = p.page
    bad = _small(page, "header")
    # cart drawer with one item
    page.locator("#shop [data-open-product]").first.click()
    bad += _small(page, "#product-modal")
    page.click("#modal-add-cart-btn")
    page.keyboard.press("Escape")
    page.click("#cart-btn")
    bad += _small(page, "#cart-drawer")
    page.keyboard.press("Escape")
    page.locator("[data-open-master]").first.click()
    bad += _small(page, "#master-modal")
    page.keyboard.press("Escape")
    page.click("#header-account-btn")
    bad += _small(page, "#account-modal")
    assert bad == [], "\n".join(bad)


def test_master_modal_and_lightbox_open_close(page_at):
    p = page_at(DESKTOP)
    page = p.page
    page.locator("[data-open-master]").first.click()
    assert page.locator("#master-modal").is_visible()
    page.keyboard.press("Escape")
    assert page.locator("#master-modal").is_hidden()

    page.locator("#works [data-open-lightbox]").first.click()
    assert page.locator("#lightbox-modal").is_visible()
    first = page.text_content("#lightbox-title")
    page.keyboard.press("ArrowRight")
    assert page.text_content("#lightbox-title") != first
    page.keyboard.press("ArrowLeft")
    assert page.text_content("#lightbox-title") == first
    page.keyboard.press("Escape")
    assert page.locator("#lightbox-modal").is_hidden()
    assert p.errors == []


_LOAD_MARK = "window.addEventListener('load', () => { window.__loadAt = performance.now(); });"


def test_three_not_loaded_before_idle(page_at):
    p = page_at(390, init_script=_LOAD_MARK)
    page = p.page
    page.wait_for_timeout(3000)
    load_at = page.evaluate("window.__loadAt")
    three = page.evaluate(
        "performance.getEntriesByType('resource').filter(e => e.name.includes('three.module'))"
        ".map(e => e.startTime)"
    )
    assert load_at is not None
    assert three, "three.js was never loaded (the chair must still appear after idle)"
    assert min(three) >= load_at
    assert page.locator("#hero-chair-stage canvas").count() == 1
    assert p.errors == []


def test_no_password_storage(page_at):
    p = page_at(390)
    page = p.page
    page.evaluate(
        "localStorage.setItem('jaxa_barber_users_v1', '[{\"login\":\"a\",\"password\":\"x\"}]');"
        "localStorage.setItem('jaxa_barber_session_v1', '{\"name\":\"a\",\"login\":\"a\"}');"
    )
    page.reload(wait_until="load")
    page.click("#header-account-btn")  # owner's pick (variant B): the button stays, the modal says "coming soon"
    assert page.locator("#account-soon-view").is_visible()
    assert page.text_content("#account-soon-badge") == "JAQÍNDA"
    page.keyboard.press("Escape")
    store = json.loads(page.evaluate("JSON.stringify(Object.assign({}, localStorage))"))
    assert not [k for k in store if "users" in k or "session" in k]
    assert not [v for v in store.values() if "password" in v.lower() or "parol" in v.lower()]
    assert page.locator("#account-modal input[type=password]").count() == 0


@pytest.mark.parametrize("width", PHONES)
def test_product_prices_stay_inside_cards(page_at, width):
    p = page_at(width)
    out = p.page.evaluate(
        "[...document.querySelectorAll('.product-card')].filter(c => c.offsetParent).flatMap(c => {"
        "  const cr = c.getBoundingClientRect();"
        "  return [...c.querySelectorAll('.product-price, .product-old-price')]"
        "    .filter(e => e.getBoundingClientRect().right > cr.right + 0.5).map(e => e.textContent); })"
    )
    assert out == []


def test_toast_does_not_cover_cart_total(page_at):
    p = page_at(390)
    page = p.page
    page.locator("#shop [data-open-product]").first.click()
    page.click("#modal-add-cart-btn")
    page.keyboard.press("Escape")
    page.click("#cart-btn")
    toast = page.locator("#toast-stack .toast-item").first.bounding_box()
    checkout = page.locator("#cart-checkout-btn").bounding_box()
    assert toast and checkout
    assert toast["y"] + toast["height"] <= checkout["y"]
