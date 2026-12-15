"""Server-side pricing (pure core, no database)."""
import pytest

from jaxa_api.services.pricing import (
    BundleRow, CartItem, DeliveryDisabled, ItemUnavailable, ProductRow, price_items,
)

T = {"qq": "x", "uz": "x", "ru": "x", "en": "x"}
PRODUCTS = {
    "shampoo": ProductRow(id=1, slug="shampoo", price=60_000, title=T),
    "wax": ProductRow(id=2, slug="wax", price=120_000, title=T),
    "comb": ProductRow(id=3, slug="comb", price=200_000, title=T),
}
BUNDLES = {
    # 60 000 + 120 000 = 180 000, -15% = 153 000
    "kit": BundleRow(id=10, slug="kit", title=T, discount_pct=15, items=[("shampoo", 1), ("wax", 1)]),
    "broken": BundleRow(id=11, slug="broken", title=T, discount_pct=10, items=[("shampoo", 1), ("gone", 1)]),
}
DELIVERY = {"fee": 15_000, "free_threshold": 200_000, "enabled": True}


def price(items, method="pickup", delivery=DELIVERY):
    return price_items(items, PRODUCTS, BUNDLES, delivery, method)


def test_product_line():
    cart = price([CartItem("product", "shampoo", 2)])
    (line,) = cart.lines
    assert (line.kind, line.ref_id, line.slug, line.unit_price, line.qty, line.line_total) == \
        ("product", 1, "shampoo", 60_000, 2, 120_000)
    assert line.products == [(1, 1)]
    assert (cart.subtotal, cart.discount_total, cart.delivery_fee, cart.total) == (120_000, 0, 0, 120_000)


def test_bundle_price_and_discount_total():
    cart = price([CartItem("bundle", "kit", 2)])
    (line,) = cart.lines
    assert (line.unit_price, line.line_total) == (153_000, 306_000)
    assert sorted(line.products) == [(1, 1), (2, 1)]
    assert cart.discount_total == 2 * (180_000 - 153_000)
    assert cart.subtotal == 306_000 and cart.total == 306_000


def test_delivery_fee_below_threshold():
    cart = price([CartItem("product", "wax", 1)], "delivery")
    assert (cart.subtotal, cart.delivery_fee, cart.total) == (120_000, 15_000, 135_000)


def test_free_delivery_at_threshold():
    cart = price([CartItem("product", "comb", 1)], "delivery")
    assert cart.subtotal == 200_000 and cart.delivery_fee == 0 and cart.total == 200_000
    assert cart.free_delivery is True


def test_free_delivery_only_once_per_customer():
    cart = price_items([CartItem("product", "comb", 1)], PRODUCTS, BUNDLES, DELIVERY, "delivery", free_used=True)
    assert cart.free_delivery is False and cart.delivery_fee == 15_000 and cart.total == 215_000


def test_free_delivery_used_and_null_fee_is_zero_not_free():
    delivery = {"fee": None, "free_threshold": 200_000, "enabled": True}
    cart = price_items([CartItem("product", "comb", 1)], PRODUCTS, BUNDLES, delivery, "delivery", free_used=True)
    assert cart.free_delivery is False and cart.delivery_fee == 0


def test_pickup_is_never_marked_free_delivery():
    assert price([CartItem("product", "comb", 1)], "pickup").free_delivery is False


def test_null_fee_means_zero():
    cart = price([CartItem("product", "wax", 1)], "delivery", {"fee": None, "free_threshold": 200_000, "enabled": True})
    assert cart.delivery_fee == 0 and cart.total == 120_000


def test_pickup_never_charges():
    cart = price([CartItem("product", "shampoo", 1)], "pickup")
    assert cart.delivery_fee == 0


def test_no_threshold_always_charges():
    cart = price([CartItem("product", "comb", 3)], "delivery", {"fee": 10_000, "free_threshold": None, "enabled": True})
    assert cart.delivery_fee == 10_000


def test_unknown_or_inactive_slug_raises():
    with pytest.raises(ItemUnavailable) as err:
        price([CartItem("product", "shampoo", 1), CartItem("product", "x", 1), CartItem("bundle", "nope", 1)])
    assert err.value.slugs == ["x", "nope"]


def test_bundle_with_inactive_product_unavailable():
    with pytest.raises(ItemUnavailable) as err:
        price([CartItem("bundle", "broken", 1)])
    assert err.value.slugs == ["broken"]


def test_delivery_disabled():
    with pytest.raises(DeliveryDisabled):
        price([CartItem("product", "wax", 1)], "delivery", {"fee": None, "free_threshold": None, "enabled": False})
