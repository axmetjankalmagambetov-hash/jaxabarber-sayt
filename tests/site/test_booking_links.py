"""Stage 6B booking buttons (owner, 2026-12-16): a master connected in the Navbat bot opens his own business; one not
connected yet shows "Jaqında" and goes nowhere; general booking = the salon bot; shop / course = the sales bot.
The personal account t.me/jaxa_barber is never on the site."""
import pytest

pytestmark = pytest.mark.site

SALON_BOT = "https://t.me/salon_nawbet_bot"
SHOP_BOT = "https://t.me/jaxabarbersatiw_bot"
AZAMAT = "https://t.me/salon_nawbet_bot?start=s_master-azamat_w"


def test_master_buttons(page_at):
    p = page_at(390)
    page = p.page
    card = page.locator("#masters [data-open-master='azamat']")
    assert card.locator("a.master-book-btn").get_attribute("href") == AZAMAT
    soon = page.locator("#masters [data-open-master='jaxa'] .master-book-btn")
    assert soon.get_attribute("aria-disabled") == "true"
    assert soon.get_attribute("href") is None
    assert soon.text_content().strip() == "Jaqında"
    soon.click(force=True)  # does nothing: the master sheet stays closed
    assert not page.locator("#master-modal").is_visible()
    assert p.errors == []


def test_master_modal_button(page_at):
    p = page_at(390)
    page = p.page
    page.locator("#masters [data-open-master-btn='dawlet']").click()
    btn = page.locator("#master-modal-book-btn")
    assert btn.get_attribute("href") is None and btn.get_attribute("aria-disabled") == "true"
    page.keyboard.press("Escape")
    page.locator("#masters [data-open-master-btn='azamat']").click()
    assert btn.get_attribute("href") == AZAMAT and btn.get_attribute("aria-disabled") is None
    assert p.errors == []


def test_general_links_and_no_personal_account(page_at):
    p = page_at(390)
    page = p.page
    assert page.get_attribute("#hero-book-cta", "href") == SALON_BOT
    assert page.get_attribute("[data-bottom-tab='book']", "href") == SALON_BOT
    assert page.get_attribute("#footer-cta-btn", "href") == SHOP_BOT
    page.locator("#shop [data-open-product]").first.click()
    assert page.get_attribute("#modal-order-link", "href") == SHOP_BOT
    hrefs = page.evaluate("[...document.querySelectorAll('[href]')].map((a) => a.getAttribute('href'))")
    assert not [h for h in hrefs if "jaxa_barber" in h]
    assert p.errors == []


def test_master_reviews_tab(page_at):
    p = page_at(390)
    page = p.page
    page.locator("#masters [data-open-master-btn='azamat']").click()
    assert page.locator("#master-info-pane").is_visible()
    page.click("#mrv-tab-reviews")
    assert page.locator("#master-reviews-pane").is_visible() and not page.locator("#master-info-pane").is_visible()
    page.wait_for_selector("#mrv-login")  # logged out: a login button, no form
    assert page.locator("#mrv-form").count() == 0
    page.click("#mrv-tab-info")
    assert page.locator("#master-info-pane").is_visible()
    assert p.errors == []
