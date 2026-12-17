"""Stage 7: the admin may write one language only; the site fills the empty ones and shows admin category names."""
import pytest

import copy

from .conftest import snapshot_catalog

pytestmark = pytest.mark.site


def test_empty_language_falls_back_to_the_filled_one(page_at):
    cat = copy.deepcopy(snapshot_catalog())
    p = next(x for x in cat["products"] if x["id"] == "carbon-shampoo")
    p["name"] = {"qq": "Tek qaraqalpaqsha at", "uz": "", "ru": "", "en": ""}
    cat["categoryNames"] = {"product": {"shampun": {"qq": "", "uz": "Şampunlar", "ru": "", "en": ""}}, "work": {}}
    page = page_at(390, path="?lang=ru", api=cat).page
    card = page.locator('[data-open-product="carbon-shampoo"]').first
    assert "Tek qaraqalpaqsha at" in card.inner_text()
    assert "Şampunlar" in page.locator('[data-category="shampun"]').inner_text()
