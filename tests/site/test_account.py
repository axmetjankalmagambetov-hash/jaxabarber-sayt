"""Stage 6A on the site: login through the sales bot (his variant A), the cabinet (his variant C), favourites sync,
checkout prefill, product reviews (his variant C). The API is answered in the browser (no database here)."""
import json
import re

import pytest
from playwright.sync_api import expect

from .conftest import PHONES

pytestmark = pytest.mark.site

PROFILE = {"loggedIn": True, "name": "Aziz Valiyev", "phone": "+998901112233", "phoneMasked": "+998 ** *** 22 33",
           "lang": "qq", "role": "customer"}
ORDERS = {"orders": [{"number": "JB-00006", "status": "delivered", "deliveryMethod": "pickup", "total": 343000,
                      "createdAt": "2026-12-16T10:00:00Z", "items": [{"id": "carbon-shampoo", "qty": 2}]}]}


class Auth:
    """Answers the login and cabinet routes; .logged_in flips what /api/me says."""

    def __init__(self, page, logged_in=False, status="pending", code=(200, {"ok": True}), reviews=None):
        self.page, self.logged_in, self.state, self.code = page, logged_in, status, code
        self.calls = []
        self.favs = ["carbon-shampoo"]
        self.addresses = [{"id": 1, "label": "Úy", "text": "Nókis, ÚLGI kóshesi, 1"}]
        self.reviews = reviews
        ctx = page.context
        ctx.route("**/api/me", self._me)
        ctx.route("**/api/auth/**", self._auth)
        ctx.route("**/api/me/**", self._mine)
        if reviews is not None:
            ctx.route("**/api/reviews**", self._reviews)
        page.reload(wait_until="load")
        page.wait_for_function("document.documentElement.dataset.catalogSource !== undefined", timeout=15000)

    def _log(self, route):
        req = route.request
        body = req.post_data
        self.calls.append((req.method, req.url.split("/api/")[1], json.loads(body) if body else None))

    def _me(self, route):
        self._log(route)
        if route.request.method == "PATCH":
            return route.fulfill(status=200, json={**PROFILE, **json.loads(route.request.post_data)})
        route.fulfill(status=200, json=PROFILE if self.logged_in else {"loggedIn": False})

    def _auth(self, route):
        self._log(route)
        path = route.request.url.split("/api/auth/")[1]
        if path.startswith("login/start"):
            return route.fulfill(status=200, json={"deepLink": "https://t.me/jaxa_test_bot?start=login_" + "a" * 32,
                                                   "expiresIn": 600})
        if path.startswith("login/status"):
            if self.state == "confirmed":
                self.logged_in = True
            return route.fulfill(status=200, json={"state": self.state})
        if path.startswith("code"):
            status, body = self.code
            if status == 200:
                self.logged_in = True
            return route.fulfill(status=status, json=body)
        if path.startswith("logout"):
            self.logged_in = False
            return route.fulfill(status=200, json={"ok": True})
        route.fulfill(status=404, json={})

    def _mine(self, route):
        self._log(route)
        path, method = route.request.url.split("/api/me/")[1], route.request.method
        if path == "orders":
            return route.fulfill(status=200, json=ORDERS)
        if path == "favorites/merge":
            slugs = sorted(set(self.favs) | set(json.loads(route.request.post_data)["slugs"]))
            self.favs = slugs
            return route.fulfill(status=200, json={"slugs": slugs})
        if path == "favorites":
            return route.fulfill(status=200, json={"slugs": self.favs})
        if path.startswith("favorites/"):
            return route.fulfill(status=200, json={"ok": True})
        if path == "addresses" and method == "GET":
            return route.fulfill(status=200, json={"addresses": self.addresses})
        if path == "addresses":
            body = json.loads(route.request.post_data)
            row = {"id": 2, "label": body.get("label"), "text": body["text"]}
            self.addresses.append(row)
            return route.fulfill(status=201, json=row)
        route.fulfill(status=200, json={"ok": True})

    def _reviews(self, route):
        self._log(route)
        if route.request.method == "POST":
            return route.fulfill(status=201, json={"id": 1})
        route.fulfill(status=200, json=self.reviews)

    def paths(self, method=None):
        return [c[1] for c in self.calls if method is None or c[0] == method]


def open_cabinet(page):
    page.click("#header-account-btn")
    page.wait_for_selector("#account-modal:not([hidden])")


def test_login_by_link(page_at):
    p = page_at(390)
    page = p.page
    auth = Auth(page)
    open_cabinet(page)
    assert "null" not in page.text_content("#account-body")
    btn = page.locator("#account-foot a")
    expect(btn).to_have_attribute("href", re.compile(r"^https://t\.me/"))
    assert btn.get_attribute("target") == "_blank"
    page.context.route("https://t.me/**", lambda r: r.fulfill(status=200, body="bot"))
    with page.context.expect_page() as tg:
        btn.click()
    tg.value.close()
    page.wait_for_selector(".acc-wait")
    auth.state = "confirmed"
    page.wait_for_selector("#acc-row-orders", timeout=6000)
    assert "Aziz Valiyev" in page.text_content("#account-body")
    assert "+998 ** *** 22 33" in page.text_content("#account-body")
    page.locator("#acc-row-orders em").wait_for()
    assert page.text_content("#acc-row-orders em") == "1"
    assert "me/favorites/merge" in auth.paths("POST")
    assert p.errors == []


def test_login_by_code_and_errors(page_at):
    p = page_at(390)
    page = p.page
    auth = Auth(page, code=(400, {"error": "bad", "triesLeft": 3}))
    open_cabinet(page)
    page.click("#acc-code-link")
    page.fill("#acc-code", "12a")
    assert page.input_value("#acc-code") == "12"
    page.click("#account-foot button")
    assert "6" in page.text_content("#acc-code-msg")
    page.fill("#acc-code", "123456")
    page.click("#account-foot button")
    expect(page.locator("#acc-code-msg")).to_contain_text("3")
    auth.code = (423, {"error": "locked"})
    page.click("#account-foot button")
    expect(page.locator("#acc-code-msg")).to_contain_text("15")
    auth.code = (200, {"ok": True})
    page.click("#account-foot button")
    page.wait_for_selector("#acc-row-orders")
    assert ("POST", "auth/code", {"code": "123456"}) in auth.calls
    assert page.locator("#acc-code").count() == 0  # the code form is gone
    # the browser itself logs the expected 400 / 423 answers; nothing else may fail
    assert [e for e in p.errors if "status of 400" not in e and "status of 423" not in e] == []


def test_cabinet_rows_subviews_and_logout(page_at):
    p = page_at(390)
    page = p.page
    auth = Auth(page, logged_in=True)
    open_cabinet(page)
    page.click("#acc-row-orders")
    page.wait_for_selector(".acc-ord")
    assert "JB-00006" in page.text_content("#account-body") and "Tapsırıldı" in page.text_content("#account-body")
    page.click("#account-back")
    page.click("#acc-row-addresses")
    page.wait_for_selector(".acc-addr")
    page.fill("#acc-addr-text", "Nókis, Jańa kóshe, 7")
    page.click("#acc-addr-form button[type=submit]")
    page.locator(".acc-addr").nth(1).wait_for()
    page.click("#account-back")
    page.click("#acc-row-lang")
    page.click("[data-acc-lang=ru]")
    page.wait_for_selector("#acc-row-orders")
    assert page.evaluate("document.documentElement.lang") == "ru"
    assert ("PATCH", "me", {"lang": "ru"}) in auth.calls
    page.click("#acc-logout")
    page.wait_for_selector("#acc-code-link")
    assert "auth/logout" in auth.paths("POST")
    assert p.errors == []


def test_logged_in_favourite_saved_on_server(page_at):
    p = page_at(390)
    page = p.page
    auth = Auth(page, logged_in=True)
    page.locator('[data-toggle-fav="carbon-shampoo"].is-fav').first.wait_for()
    page.locator("[data-toggle-fav]:not(.is-fav)").first.click()
    expect(page.locator("[data-toggle-fav].is-fav")).to_have_count(2)
    assert [c for c in auth.paths("PUT") if c.startswith("me/favorites/")]
    assert p.errors == []


def test_checkout_prefilled_when_logged_in(page_at):
    p = page_at(390)
    page = p.page
    Auth(page, logged_in=True)
    page.locator('[data-open-product="carbon-shampoo"]').first.click()
    page.click("#modal-add-cart-btn")
    page.click("#product-modal-close")
    page.click("#cart-btn")
    page.click("#cart-checkout-btn")
    page.wait_for_selector("#checkout-sheet:not([hidden])")
    expect(page.locator("#co-name")).to_have_value("Aziz Valiyev")
    assert page.input_value("#co-phone") == "+998901112233"
    assert p.errors == []


REVIEWS = {"reviews": [{"id": 1, "name": "Aziz V.", "rating": 5, "text": "<b>Jaqsı</b>", "reply": None,
                        "date": "2026-12-14"}], "count": 1, "average": 5.0}


def open_product(page):
    page.locator("[data-open-product]").first.click()
    page.wait_for_selector("#product-modal:not([hidden])")


def test_reviews_tab_shows_list_as_text(page_at):
    p = page_at(390)
    page = p.page
    Auth(page, reviews=REVIEWS)
    open_product(page)
    expect(page.locator("#rv-tab-reviews")).to_contain_text("(1)")
    page.click("#rv-tab-reviews")
    assert page.locator("#modal-info-pane").is_hidden()
    assert page.locator(".rv-text").text_content() == "<b>Jaqsı</b>"  # shown as text, never as HTML
    assert page.locator("#rv-login").is_visible() and page.locator("#rv-form").count() == 0
    assert p.errors == []


def test_review_form_only_when_allowed(page_at):
    p = page_at(390)
    page = p.page
    auth = Auth(page, logged_in=True, reviews={"reviews": [], "count": 0, "average": None,
                                               "mine": {"canReview": True, "reviewed": False}})
    open_product(page)
    page.click("#rv-tab-reviews")
    page.wait_for_selector("#rv-form")
    page.click("#rv-form button[type=submit]")
    assert page.locator("#rv-form .acc-msg").is_visible()
    page.click("[data-rv-star='4']")
    page.fill("#rv-text", "Jaqsı")
    auth.reviews = {"reviews": [], "count": 0, "average": None, "mine": {"canReview": False, "reviewed": True}}
    page.click("#rv-form button[type=submit]")
    page.wait_for_selector("#rv-form", state="detached")
    posted = [c for c in auth.calls if c[0] == "POST" and c[1] == "reviews"]
    assert posted and posted[0][2] == {"target": "product", "slug": posted[0][2]["slug"], "rating": 4, "text": "Jaqsı"}
    assert p.errors == []


@pytest.mark.parametrize("width", PHONES)
def test_cabinet_fits_phone(page_at, width):
    p = page_at(width)
    page = p.page
    Auth(page, logged_in=True)
    open_cabinet(page)
    page.wait_for_selector("#acc-row-orders")
    bad = page.evaluate("""() => {
      const out = [];
      const card = document.querySelector('#account-modal .modal-card').getBoundingClientRect();
      for (const el of document.querySelectorAll('#account-modal button, #account-modal a')) {
        const r = el.getBoundingClientRect();
        if (!r.width) continue;
        if (el.classList.contains('icon-circle-btn')) continue; // 44 px tap zone through ::after (0.2.1)
        if (r.right > card.right + 1 || r.left < card.left - 1) out.push('overflow ' + el.id);
        if (r.height < 44) out.push('small ' + (el.id || el.className));
      }
      return out;
    }""")
    assert bad == []
