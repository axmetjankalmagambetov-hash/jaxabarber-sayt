"""Cart persistence, the checkout sheet (owner's variant B) and the course sign-up form. The API is stubbed in the
browser (no database here); the real endpoints are covered by server/tests/test_orders.py on CI."""
import json

import pytest

pytestmark = pytest.mark.site

CART = [{"kind": "product", "id": "carbon-shampoo", "qty": 2}, {"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}]
SEED_CART = f"localStorage.setItem('jb_cart_v1', {json.dumps(json.dumps(CART))});"
ORDER = {
    "number": "JB-00042", "status": "new", "deliveryMethod": "pickup", "subtotal": 343000, "discountTotal": 27000,
    "deliveryFee": 0, "total": 343000, "paymentMethod": "cash", "paymentStatus": "unpaid",
    "createdAt": "2026-12-15T10:00:00Z", "viewToken": "tok_" + "a" * 39,
    "items": [
        {"kind": "product", "id": "carbon-shampoo", "title": {"qq": "Carbon Shampoo", "uz": "Carbon Shampoo"},
         "unitPrice": 95000, "qty": 2, "lineTotal": 190000},
        {"kind": "bundle", "id": "bundle-fade-styling", "title": {"qq": "Fade to'plam", "uz": "Fade töplam"},
         "unitPrice": 153000, "qty": 1, "lineTotal": 153000},
    ],
}
CONFIG = {"testMode": True, "deliveryFee": None, "freeDeliveryThreshold": 200000, "deliveryEnabled": True,
          "legal": {"businessName": None, "ownerForm": None, "address": None, "taxId": None, "phone": None}}


class Api:
    """Answers /api/orders, /api/course-applications and /api/site-config in the browser and records the calls."""

    def __init__(self, ctx, responses=None, lead=None, config=None):
        self.calls = []
        self.responses = list(responses or [(201, ORDER)])
        self.lead = lead or (201, {"ok": True})
        conf = config or CONFIG
        ctx.route("**/api/site-config", lambda r: r.fulfill(status=200, json=conf))
        ctx.route("**/api/orders", self._order)
        ctx.route("**/api/course-applications", self._lead)

    def _order(self, route):
        self.calls.append(json.loads(route.request.post_data))
        status, body = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if status == "abort":
            route.abort()
        else:
            route.fulfill(status=status, json=body)

    def _lead(self, route):
        self.calls.append(json.loads(route.request.post_data))
        route.fulfill(status=self.lead[0], json=self.lead[1])


def open_checkout(page):
    page.click("#cart-btn")
    page.click("#cart-checkout-btn")
    page.wait_for_selector("#checkout-sheet:not([hidden])")


def fill(page, name="Ali Valiyev", phone="90 123 45 67", consent=True):
    page.fill("#co-name", name)
    page.fill("#co-phone", phone)
    if consent:
        page.check("#co-consent")


def test_cart_survives_reload(page_at):
    p = page_at(390)
    page = p.page
    page.locator('[data-open-product="carbon-shampoo"]').first.click()
    page.click("#modal-add-cart-btn")
    page.reload(wait_until="load")
    page.wait_for_function("document.documentElement.dataset.catalogSource !== undefined")
    assert page.locator("[data-cart-count]").first.inner_text() == "1"
    saved = json.loads(page.evaluate("localStorage.getItem('jb_cart_v1')"))
    assert saved == [{"kind": "product", "id": "carbon-shampoo", "qty": 1}]  # no prices, no names
    assert p.errors == []


def test_unknown_saved_item_is_dropped(page_at):
    seed = "localStorage.setItem('jb_cart_v1', JSON.stringify([{kind:'product',id:'gone-item',qty:1}," \
           "{kind:'product',id:'carbon-shampoo',qty:1}]));"
    p = page_at(390, path="?lang=uz", init_script=seed)
    page = p.page
    page.wait_for_selector("#toast-stack .toast-item")
    assert "katalogda yöq" in page.locator("#toast-stack").inner_text()
    assert page.locator("[data-cart-count]").first.inner_text() == "1"


def test_order_happy_path_shows_number(page_at):
    p = page_at(390, init_script=SEED_CART)
    api = Api(p.page.context)
    page = p.page
    open_checkout(page)
    assert "bahası" not in page.locator("#co-summary").inner_text()  # pickup: no fee text
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert page.locator("#thanks-number").inner_text() == "JB-00042"
    assert "343\u202f000" in page.locator("#thanks-summary").inner_text()
    body = api.calls[0]
    assert body["items"] == CART and body["delivery"] == {"method": "pickup"}
    assert body["customer"] == {"name": "Ali Valiyev", "phone": "90 123 45 67"} and body["consent"] is True
    assert "price" not in json.dumps(body) and "total" not in body
    assert page.evaluate("localStorage.getItem('jb_cart_v1')") == "[]"
    href = page.get_attribute("#thanks-view", "href")
    assert href.startswith("./?order=JB-00042&t=")
    assert "JB-00042" in page.evaluate("sessionStorage.getItem('jb_order_tokens')")
    assert p.errors == []


def test_fee_to_be_agreed_below_threshold(page_at):
    small = "localStorage.setItem('jb_cart_v1', JSON.stringify([{kind:'product',id:'carbon-shampoo',qty:1}]));"
    p = page_at(390, path="?lang=uz", init_script=small)
    Api(p.page.context)
    page = p.page
    open_checkout(page)
    page.locator('#co-method-group [data-delivery-method="delivery"]').click()
    page.wait_for_function("document.getElementById('co-fee-value').textContent === 'narxi kelişiladi'")


def test_delivery_needs_address_and_free_above_threshold(page_at):
    p = page_at(390, path="?lang=uz", init_script=SEED_CART)
    Api(p.page.context)
    page = p.page
    open_checkout(page)
    page.locator('#co-method-group [data-delivery-method="delivery"]').click()
    assert page.locator('#co-method-group [data-delivery-method="delivery"]').inner_text() == "Yetkazib beriş"
    # 343 000 >= the 200 000 threshold: free on the first order only (the server checks the phone)
    page.wait_for_function("document.getElementById('co-fee-value').textContent === 'birinçi buyurtmaga bepul'")
    fill(page)
    page.click("#checkout-submit")
    assert page.locator("#co-address-err").inner_text() == "Bu maydonni töldiring"


@pytest.mark.parametrize("lang, name_msg, phone_msg, consent_msg", [
    ("uz", "Bu maydonni töldiring", "Raqamni 90 123 45 67 körinişida yozing", "Rozilik belgisini qöying"),
    ("ru", "Заполните это поле", "Введите номер как 90 123 45 67", "Поставьте отметку согласия"),
])
def test_validation_messages_in_uz_and_ru(page_at, lang, name_msg, phone_msg, consent_msg):
    p = page_at(390, path=f"?lang={lang}", init_script=SEED_CART)
    api = Api(p.page.context)
    page = p.page
    open_checkout(page)
    page.fill("#co-phone", "12345")
    page.click("#checkout-submit")
    assert page.locator("#co-name-err").inner_text() == name_msg
    assert page.locator("#co-phone-err").inner_text() == phone_msg
    assert page.locator("#co-consent-err").inner_text() == consent_msg
    assert page.get_attribute("#co-phone", "aria-invalid") == "true"
    assert api.calls == []


@pytest.mark.parametrize("free, fee, text", [(True, 0, "biypul"), (False, 0, "bahası kelisiledi"),
                                             (False, 15000, "15\u202f000")])
def test_thanks_shows_the_servers_delivery_fee(page_at, free, fee, text):
    p = page_at(390, init_script=SEED_CART)
    order = {**ORDER, "deliveryMethod": "delivery", "deliveryFee": fee, "freeDelivery": free}
    Api(p.page.context, responses=[(201, order)])
    page = p.page
    open_checkout(page)
    page.locator('#co-method-group [data-delivery-method="delivery"]').click()
    fill(page)
    page.fill("#co-address", "Dosnazarov 12")
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert text in page.locator("#thanks-summary").inner_text()


def test_double_click_creates_one_order(page_at):
    p = page_at(390, init_script=SEED_CART)
    calls = []

    def slow(route):
        calls.append(route.request.post_data)
        import time
        time.sleep(0.6)
        route.fulfill(status=201, json=ORDER)

    p.page.context.route("**/api/orders", slow)
    page = p.page
    open_checkout(page)
    fill(page)
    page.evaluate("() => { const b = document.getElementById('checkout-submit'); b.click(); b.click(); b.click(); }")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert len(calls) == 1


def test_network_retry_keeps_the_same_key(page_at):
    p = page_at(390, init_script=SEED_CART)
    api = Api(p.page.context, responses=[("abort", None), (201, ORDER)])
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#co-form-error:not([hidden])")
    assert "Baylanıs joq" in page.locator("#co-form-error").inner_text()
    assert page.locator("#co-error-cart").is_hidden()  # only stock problems send the customer to the cart
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert len(api.calls) == 2 and api.calls[0]["idempotencyKey"] == api.calls[1]["idempotencyKey"]


def test_out_of_stock_message(page_at):
    p = page_at(390, init_script=SEED_CART)
    Api(p.page.context, responses=[(409, {"error": "out_of_stock", "items": ["carbon-shampoo"]})])
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#co-form-error:not([hidden])")
    assert "jeterli emes" in page.locator("#co-form-error").inner_text()
    assert page.locator("#checkout-thanks").is_hidden()
    # owner's variant 5A: a "back to cart" button inside the error
    btn = page.locator("#co-error-cart")
    assert btn.inner_text() == "Sebetke qaytıw" and btn.bounding_box()["height"] >= 44
    btn.click()
    assert page.locator("#checkout-sheet").is_hidden() and page.locator("#cart-checkout-btn").is_visible()


def test_unavailable_item_is_dropped(page_at):
    p = page_at(390, init_script=SEED_CART)
    Api(p.page.context, responses=[(422, {"error": "item_unavailable", "items": ["bundle-fade-styling"]})])
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#co-form-error:not([hidden])")
    saved = json.loads(page.evaluate("localStorage.getItem('jb_cart_v1')"))
    assert saved == [{"kind": "product", "id": "carbon-shampoo", "qty": 2}]


def test_course_lead_form(page_at):
    p = page_at(390, path="?lang=uz")
    api = Api(p.page.context)
    page = p.page
    page.locator("[data-open-course]").first.click()
    assert page.locator("#course-modal-add-btn").inner_text() == "Yoziliş"
    page.click("#course-modal-add-btn")
    page.wait_for_selector("#checkout-sheet:not([hidden])")
    assert page.locator("#co-method-group").is_hidden() and page.locator("#co-summary").is_hidden()
    fill(page, name="Ǵayrat")
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert page.locator("#thanks-title").inner_text() == "Rahmat! Arizangiz qabul qilindi"
    body = api.calls[0]
    assert body["courseId"] and body["name"] == "Ǵayrat" and body["lang"] == "uz" and body["consent"] is True
    assert page.locator("[data-cart-count]").first.inner_text() == "0"  # a course never enters the cart


@pytest.mark.parametrize("width", [360, 390, 412])
def test_sheet_fits_phones(page_at, width):
    p = page_at(width, init_script=SEED_CART)
    Api(p.page.context)
    page = p.page
    page.set_viewport_size({"width": width, "height": 500})  # roughly what is left with the keyboard open
    open_checkout(page)
    sizes = page.evaluate("""() => [...document.querySelectorAll('#checkout-form input[type=text], #checkout-form input[type=tel], #checkout-form textarea')]
        .map((el) => parseFloat(getComputedStyle(el).fontSize))""")
    assert sizes and min(sizes) >= 16
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    box = page.locator("#checkout-submit").bounding_box()
    assert box["y"] + box["height"] <= 500 and box["height"] >= 44
    assert page.get_attribute("#co-phone", "inputmode") == "tel"
    assert page.get_attribute("#co-phone", "autocomplete") == "tel"
    assert p.errors == []


def test_order_link_opens_view_and_hides_token(page_at):
    p = page_at(390)
    seen = []

    def view(route):
        seen.append(route.request.url)
        route.fulfill(status=200, json={k: v for k, v in ORDER.items() if k != "viewToken"})

    p.page.context.route("**/api/orders/JB-00042*", view)
    page = p.page
    page.goto(page.url + "?order=JB-00042&t=tok123", wait_until="load")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert page.locator("#thanks-number").inner_text() == "JB-00042"
    assert "tok123" not in page.url
    assert seen and seen[0].endswith("/api/orders/JB-00042?t=tok123")


def test_thanks_view_survives_stray_tap_and_escape(page_at):
    p = page_at(390, path="?lang=uz", init_script=SEED_CART)
    Api(p.page.context)
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    # pickup: the next step names the manager and the salon hours, not "the barber"
    contact = page.locator("#thanks-contact").inner_text()
    assert "Menejer" in contact and "09:00–21:00" in contact
    page.mouse.click(195, 10)  # the dimmed backdrop above the sheet
    page.keyboard.press("Escape")
    assert page.locator("#checkout-sheet").is_visible()
    assert page.locator("#thanks-number").inner_text() == "JB-00042"
    page.click("#checkout-close")
    assert page.locator("#checkout-sheet").is_hidden()
    assert p.errors == []


def test_summary_note_has_no_jargon(page_at):
    p = page_at(390, path="?lang=uz", init_script=SEED_CART)
    Api(p.page.context)
    open_checkout(p.page)
    assert "server" not in p.page.locator("#co-summary").inner_text().lower()


def test_lead_back_button_returns_to_the_course(page_at):
    p = page_at(390, path="?lang=uz")
    Api(p.page.context)
    page = p.page
    page.locator("[data-open-course]").first.click()
    page.click("#course-modal-add-btn")
    page.wait_for_selector("#checkout-sheet:not([hidden])")
    assert page.get_attribute("#checkout-back", "aria-label") == "Kursga qaytiş"
    page.click("#checkout-back")
    assert page.locator("#course-modal-add-btn").is_visible()


CSP_SPY = """
window.__csp = [];
document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(e.violatedDirective));
"""


@pytest.mark.parametrize("lang,label", [("qq", "Telegramda baqlap barıw"), ("uz", "Telegram'da kuzatiş")])
def test_thanks_shows_follow_button_with_bot_link(page_at, lang, label):
    """Owner's variant C: with the sales bot on, 'follow in Telegram' is the main button, 'view order' goes ghost."""
    follow = "https://t.me/jaxa_test_bot?start=o_" + "b" * 32
    p = page_at(390, path=f"?lang={lang}", init_script=SEED_CART + CSP_SPY)
    Api(p.page.context, responses=[(201, {**ORDER, "followUrl": follow})])
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#thanks-follow:not([hidden])")
    assert page.get_attribute("#thanks-follow", "href") == follow
    assert page.get_attribute("#thanks-follow", "rel") == "noopener noreferrer"
    assert page.locator("#thanks-follow").inner_text().strip() == label
    assert "pill-cta-primary" in page.get_attribute("#thanks-follow", "class")
    view_class = page.get_attribute("#thanks-view", "class")
    assert "pill-cta-ghost" in view_class and "pill-cta-primary" not in view_class
    box = page.locator("#thanks-follow").bounding_box()
    assert box["height"] >= 44 and box["width"] <= 390
    assert page.evaluate("window.__csp") == [] and p.errors == []


def test_no_follow_button_without_bot(page_at):
    p = page_at(390, init_script=SEED_CART)
    Api(p.page.context)
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert page.locator("#thanks-follow").is_hidden()
    assert "pill-cta-primary" in page.get_attribute("#thanks-view", "class")


def test_follow_link_from_wrong_host_is_dropped(page_at):
    p = page_at(390, init_script=SEED_CART)
    Api(p.page.context, responses=[(201, {**ORDER, "followUrl": "https://evil.example/start"})])
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert page.locator("#thanks-follow").is_hidden()


# --------------------------------------------------------------------------- stage 5b: card transfer (owner's variant C)

CARD_CONFIG = {**CONFIG, "card": {"number": "8600 0000 0000 0000", "holder": "NAMUNA EGASI"}}
CARD_ORDER = {**ORDER, "paymentMethod": "card_transfer", "paymentStatus": "checking"}
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


def to_pay_step(page):
    open_checkout(page)
    page.wait_for_function("document.getElementById('checkout-submit').textContent.includes('Tólewge')")
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-pay:not([hidden])")


def test_card_step_needs_receipt_then_sends_it(page_at):
    p = page_at(390, init_script=SEED_CART)
    api = Api(p.page.context, responses=[(201, CARD_ORDER)], config=CARD_CONFIG)
    page = p.page
    to_pay_step(page)
    assert page.locator("#checkout-form").is_hidden() and api.calls == []
    assert page.locator("#pay-card-number").inner_text() == "8600 0000 0000 0000"
    assert "NAMUNA EGASI" in page.locator("#pay-holder").inner_text()
    page.click("#checkout-submit")
    assert page.locator("#pay-receipt-err").is_visible() and api.calls == []
    page.set_input_files("#pay-file", files=[{"name": "chek.png", "mimeType": "image/png", "buffer": PNG}])
    page.wait_for_selector("#pay-preview:not([hidden])")
    assert "chek.png" in page.locator("#pay-file-name").inner_text()
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    body = api.calls[0]
    assert body["payment"] == "card_transfer" and body["receipt"]["type"] == "image/png"
    import base64
    assert base64.b64decode(body["receipt"]["data"]) == PNG
    assert "kartaǵa" in page.locator("#thanks-summary").inner_text()
    assert p.errors == []


def test_card_step_wrong_file_type_refused(page_at):
    p = page_at(390, path="?lang=uz", init_script=SEED_CART)
    Api(p.page.context, config=CARD_CONFIG)
    page = p.page
    open_checkout(page)
    page.wait_for_function("document.getElementById('checkout-submit').textContent.includes('Tölovga')")
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-pay:not([hidden])")
    page.set_input_files("#pay-file", files=[{"name": "a.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1"}])
    assert "JPG, PNG yoki WEBP" in page.locator("#pay-receipt-err").inner_text()
    assert page.locator("#pay-preview").is_hidden()


def test_card_step_cash_switch_sends_cash(page_at):
    p = page_at(390, init_script=SEED_CART)
    api = Api(p.page.context, config=CARD_CONFIG)
    page = p.page
    to_pay_step(page)
    page.click("#pay-switch")
    assert page.locator("#pay-card-block").is_hidden() and page.locator("#pay-cash-text").is_visible()
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert "payment" not in api.calls[0] and "receipt" not in api.calls[0]


def test_card_step_back_returns_to_form(page_at):
    p = page_at(390, init_script=SEED_CART)
    Api(p.page.context, config=CARD_CONFIG)
    page = p.page
    to_pay_step(page)
    page.click("#checkout-back")
    assert page.locator("#checkout-form").is_visible() and page.locator("#checkout-pay").is_hidden()
    assert page.locator("#co-name").input_value() == "Ali Valiyev"


def test_card_turned_off_meanwhile_falls_back_to_cash(page_at):
    p = page_at(390, init_script=SEED_CART)
    off = (422, {"error": "validation", "fields": {"payment": "unavailable"}})
    api = Api(p.page.context, responses=[off, (201, ORDER)], config=CARD_CONFIG)
    page = p.page
    to_pay_step(page)
    page.set_input_files("#pay-file", files=[{"name": "chek.png", "mimeType": "image/png", "buffer": PNG}])
    page.click("#checkout-submit")
    page.wait_for_selector("#pay-form-error:not([hidden])")
    assert page.locator("#pay-card-block").is_hidden() and page.locator("#pay-cash-text").is_visible()
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert "payment" not in api.calls[1]


@pytest.mark.parametrize("width", [360, 390])
def test_card_step_fits_phones(page_at, width):
    p = page_at(width, init_script=SEED_CART)
    Api(p.page.context, config=CARD_CONFIG)
    page = p.page
    to_pay_step(page)
    overflow = page.evaluate("""() => [...document.querySelectorAll('#checkout-pay *')]
        .filter(el => el.getBoundingClientRect().right > document.documentElement.clientWidth + 0.5).length""")
    assert overflow == 0
    small = page.evaluate("""() => [...document.querySelectorAll('#checkout-pay button')]
        .filter(b => b.offsetParent && b.getBoundingClientRect().height < 44).map(b => b.id)""")
    assert small == []


def test_no_card_config_keeps_one_step(page_at):
    p = page_at(390, init_script=SEED_CART)
    api = Api(p.page.context)
    page = p.page
    open_checkout(page)
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert "payment" not in api.calls[0]


def test_delivery_off_greys_the_button_with_a_note(page_at):
    """Owner's variant 4B: delivery turned off in the admin = greyed button + note, pickup only, no free-ship bar."""
    p = page_at(390, path="?lang=uz", init_script=SEED_CART)
    api = Api(p.page.context, config={**CONFIG, "deliveryEnabled": False})
    page = p.page
    page.click("#cart-btn")
    page.wait_for_selector("#dmethod-off-note:not([hidden])")
    assert page.locator("#dmethod-off-note").inner_text() == "Yetkaziş vaqtinça işlamayapti: salondan olib keting"
    assert page.locator("#dmethod-delivery").is_disabled() and page.locator("#free-ship-box").is_hidden()
    page.click("#cart-checkout-btn")
    page.wait_for_selector("#checkout-sheet:not([hidden])")
    assert page.locator('#co-method-group [data-delivery-method="delivery"]').is_disabled()
    assert page.locator("#co-method-off-note").is_visible() and page.locator("#co-address-field").is_hidden()
    fill(page)
    page.click("#checkout-submit")
    page.wait_for_selector("#checkout-thanks:not([hidden])")
    assert api.calls[0]["delivery"] == {"method": "pickup"}


def test_delivery_turned_off_meanwhile_switches_to_pickup(page_at):
    p = page_at(390, path="?lang=uz", init_script=SEED_CART)
    off = (422, {"error": "validation", "fields": {"delivery": "unavailable"}})
    Api(p.page.context, responses=[off, (201, ORDER)])
    page = p.page
    open_checkout(page)
    page.locator('#co-method-group [data-delivery-method="delivery"]').click()
    fill(page)
    page.fill("#co-address", "Nukus, NAMUNA kocha 1")
    page.click("#checkout-submit")
    page.wait_for_selector("#co-method-off-note:not([hidden])")
    assert page.locator('#co-method-group [data-delivery-method="delivery"]').is_disabled()
