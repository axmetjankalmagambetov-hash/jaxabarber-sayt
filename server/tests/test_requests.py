"""Validation and normalisation of order / course-application bodies (no database)."""
import copy

import pytest

from jaxa_api.services.pricing import CartItem
from jaxa_api.services.requests import (
    FieldErrors, normalize_phone, parse_course_application, parse_order, request_hash,
)

KEY = "3f1c2a4e-8b7d-4c3a-9e2f-1a2b3c4d5e6f"
GOOD = {
    "items": [{"kind": "product", "id": "carbon-shampoo", "qty": 2}, {"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}],
    "customer": {"name": "Ali", "phone": "+998 90 123 45 67"},
    "delivery": {"method": "pickup"},
    "comment": "", "lang": "qq", "consent": True, "idempotencyKey": KEY,
}


def body(**changes):
    b = copy.deepcopy(GOOD)
    for path, value in changes.items():
        target = b
        *parents, last = path.split("__")
        for p in parents:
            target = target[p]
        target[last] = value
    return b


def errors(b, parser=parse_order) -> dict:
    with pytest.raises(FieldErrors) as err:
        parser(b)
    return err.value.fields


@pytest.mark.parametrize("raw, expected", [
    ("+998 90 123 45 67", "+998901234567"),
    ("+998 (90) 123-45-67", "+998901234567"),
    ("998901234567", "+998901234567"),
    ("90 123 45 67", "+998901234567"),
    ("901234567", "+998901234567"),
    (" 33-111-22-33 ", "+998331112233"),
    ("8 90 123 45 67", None),
    ("+7 901 234 56 78", None),
    ("+901234567", None),
    ("90 123 45 6", None),
    ("90 123 45 67 8", None),
    ("90a1234567", None),
    ("", None),
])
def test_phone_normalisation(raw, expected):
    assert normalize_phone(raw) == expected


def test_good_order_parses():
    req = parse_order(GOOD)
    assert req.items == [CartItem("product", "carbon-shampoo", 2), CartItem("bundle", "bundle-fade-styling", 1)]
    assert (req.name, req.phone, req.method, req.address, req.comment, req.lang) == \
        ("Ali", "+998901234567", "pickup", None, None, "qq")
    assert req.idempotency_key == KEY


@pytest.mark.parametrize("name", ["Áyimxan", "Ǵayrat Ńurlan", "Oʻtkir", "O'tkir", "Иван-Ли", "Íbıray"])
def test_names_in_any_alphabet(name):
    assert parse_order(body(customer__name=name)).name == name


@pytest.mark.parametrize("name, code", [("A", "length"), ("x" * 61, "length"), ("Ali7", "format"),
                                        ("Ali 😀", "format"), ("--", "format"), ("", "required")])
def test_bad_names(name, code):
    assert errors(body(customer__name=name)) == {"name": code}


def test_bad_phone_is_format():
    assert errors(body(customer__phone="12345")) == {"phone": "format"}


def test_client_prices_are_dropped():
    b = body()
    b["items"][0]["price"] = 1
    b["total"] = 1
    req = parse_order(b)
    assert not hasattr(req, "total") and req.items[0] == CartItem("product", "carbon-shampoo", 2)


def test_item_count_and_qty_limits():
    assert errors(body(items=[])) == {"items": "length"}
    assert errors(body(items=[{"kind": "product", "id": f"p{i}", "qty": 1} for i in range(31)])) == {"items": "length"}
    assert errors(body(items=[{"kind": "product", "id": "a", "qty": 0}])) == {"items": "range"}
    assert errors(body(items=[{"kind": "product", "id": "a", "qty": 21}])) == {"items": "range"}
    assert errors(body(items=[{"kind": "product", "id": "a", "qty": True}])) == {"items": "format"}
    assert errors(body(items=[{"kind": "service", "id": "a", "qty": 1}])) == {"items": "format"}
    assert errors(body(items=[{"kind": "product", "id": "A B", "qty": 1}])) == {"items": "format"}


def test_duplicate_lines_are_merged():
    req = parse_order(body(items=[{"kind": "product", "id": "a", "qty": 2}, {"kind": "product", "id": "a", "qty": 3}]))
    assert req.items == [CartItem("product", "a", 5)]
    assert errors(body(items=[{"kind": "product", "id": "a", "qty": 15}, {"kind": "product", "id": "a", "qty": 6}])) \
        == {"items": "range"}


def test_address_only_for_delivery():
    assert errors(body(delivery={"method": "delivery"})) == {"address": "required"}
    assert errors(body(delivery={"method": "delivery", "address": "abc"})) == {"address": "length"}
    assert errors(body(delivery={"method": "delivery", "address": "x" * 201})) == {"address": "length"}
    req = parse_order(body(delivery={"method": "delivery", "address": "  Nukus, Dosnazarov 12  "}))
    assert (req.method, req.address) == ("delivery", "Nukus, Dosnazarov 12")
    assert parse_order(body(delivery={"method": "pickup", "address": "ignored here"})).address is None
    assert errors(body(delivery={"method": "drone"})) == {"delivery": "format"}


def test_comment_lang_consent_key():
    assert errors(body(comment="x" * 501)) == {"comment": "length"}
    assert parse_order(body(comment="  eshik oldida  ")).comment == "eshik oldida"
    assert errors(body(lang="de")) == {"lang": "format"}
    assert errors(body(consent=False)) == {"consent": "consent"}
    assert errors(body(consent="true")) == {"consent": "consent"}
    assert errors(body(idempotencyKey="123")) == {"idempotencyKey": "format"}


def test_many_errors_at_once():
    assert set(errors(body(customer={"name": "", "phone": ""}, consent=False))) == {"name", "phone", "consent"}


def test_not_an_object():
    assert errors([1, 2]) == {"body": "format"}


def test_request_hash():
    assert request_hash(parse_order(GOOD)) == request_hash(parse_order(body(customer__phone="90 123 45 67")))
    assert request_hash(parse_order(GOOD)) != request_hash(parse_order(body(comment="boshqa")))


def test_course_application():
    req = parse_course_application({"courseId": "fade-course", "name": "Ali", "phone": "901234567", "lang": "uz",
                                    "consent": True, "idempotencyKey": KEY})
    assert (req.course_slug, req.name, req.phone, req.comment, req.lang) == \
        ("fade-course", "Ali", "+998901234567", None, "uz")
    assert set(errors({"courseId": "", "name": "A", "phone": "1", "lang": "uz", "consent": True,
                       "idempotencyKey": KEY}, parse_course_application)) == {"courseId", "name", "phone"}


# --------------------------------------------------------------------------- stage 5b: payment and receipt

def _receipt(color="white") -> dict:
    import base64
    import io

    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (120, 80), color).save(buf, "PNG")
    return {"type": "image/png", "data": base64.b64encode(buf.getvalue()).decode()}


def test_payment_defaults_to_cash():
    req = parse_order(GOOD)
    assert req.payment == "cash" and req.receipt is None


def test_unknown_payment_is_format():
    assert errors(body(payment="bitcoin"))["payment"] == "format"


def test_card_requires_receipt():
    assert errors(body(payment="card_transfer"))["receipt"] == "required"


def test_card_with_receipt_parses():
    b = body(payment="card_transfer")
    b["receipt"] = _receipt()
    req = parse_order(b)
    import base64
    assert req.payment == "card_transfer" and req.receipt == base64.b64decode(b["receipt"]["data"])  # raw until cleaned


def test_receipt_ignored_for_cash():
    b = body()
    b["receipt"] = _receipt()
    assert parse_order(b).receipt is None


def test_bad_receipt_maps_to_field():
    b = body(payment="card_transfer")
    b["receipt"] = {"type": "image/png", "data": "%%%"}
    assert errors(b)["receipt"] == "format"
    b["receipt"] = "not an object"
    assert errors(b)["receipt"] == "format"


def test_hash_changes_with_receipt():
    one, two = body(payment="card_transfer"), body(payment="card_transfer")
    one["receipt"], two["receipt"] = _receipt("white"), _receipt("black")
    assert request_hash(parse_order(one)) == request_hash(parse_order(one))
    assert request_hash(parse_order(one)) != request_hash(parse_order(two))


def test_cash_hash_unchanged_by_stage_5b():
    import hashlib
    import json
    req = parse_order(GOOD)
    old = {"items": [vars(i) if hasattr(i, "__dict__") else i for i in req.items]}
    from dataclasses import asdict
    data = asdict(req)
    for k in ("idempotency_key", "payment", "receipt"):
        data.pop(k)
    expected = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    assert request_hash(req) == expected and old


def test_parse_does_not_decode_the_picture(monkeypatch):
    """The heavy picture work runs later, after the rate limit, in a worker thread (security review 5b)."""
    from jaxa_api.services import receipts
    monkeypatch.setattr(receipts, "clean_receipt", lambda raw: (_ for _ in ()).throw(AssertionError("decoded")))
    b = body(payment="card_transfer")
    b["receipt"] = _receipt()
    req = parse_order(b)
    import base64
    assert req.receipt == base64.b64decode(b["receipt"]["data"])
