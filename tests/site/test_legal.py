"""oferta.html / maxfiylik.html: noindex drafts, facts from /api/site-config, linked from the footer and the form."""
import pytest

pytestmark = pytest.mark.site

LEGAL = {"businessName": "Test Biznes", "ownerForm": None, "address": None, "taxId": None, "phone": None}


@pytest.mark.parametrize("path, title", [("oferta.html?lang=uz", "Ommaviy oferta"),
                                         ("maxfiylik.html?lang=ru", "Политика конфиденциальности")])
def test_page_renders_noindex_with_empty_slots(page_at, path, title):
    p = page_at(390)
    page = p.page
    empty = {key: None for key in LEGAL}  # what /api/site-config answers when nothing is filled (or the DB is down)
    page.context.route("**/api/site-config", lambda r: r.fulfill(status=200, json={"legal": empty}))
    page.goto(page.url.split("?")[0] + path, wait_until="load")
    page.wait_for_selector("#legal-body section")
    assert page.locator("#legal-title").inner_text() == title
    assert page.get_attribute('meta[name="robots"]', "content") == "noindex"
    assert page.locator(".legal-slot").count() >= 2
    assert set(page.locator(".legal-slot").all_inner_texts()) == {"[...]"}
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert p.errors == []


def test_legal_slots_filled_from_site_config(page_at):
    p = page_at(390)
    page = p.page
    page.context.route("**/api/site-config", lambda r: r.fulfill(status=200, json={"legal": LEGAL}))
    page.goto(page.url.split("?")[0] + "oferta.html?lang=qq", wait_until="load")
    page.wait_for_selector(".legal-slot.is-filled")
    assert page.locator('.legal-slot[data-legal="businessName"]').first.inner_text() == "Test Biznes"
    assert page.locator('.legal-slot[data-legal="address"]').first.inner_text() == "[...]"


def test_footer_and_consent_links(page_at):
    p = page_at(390, path="?lang=uz")
    page = p.page
    assert page.get_attribute("#footer-offer", "href") == "./oferta.html?lang=uz"
    assert page.get_attribute("#footer-privacy", "href") == "./maxfiylik.html?lang=uz"
    assert page.locator("#footer-privacy").inner_text() == "Maxfiylik siyosati"


def test_not_in_sitemap():
    from pathlib import Path
    sitemap = (Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design" / "sitemap.xml").read_text()
    assert "oferta" not in sitemap and "maxfiylik" not in sitemap
