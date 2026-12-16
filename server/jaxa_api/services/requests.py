"""Validation of POST /api/orders and /api/course-applications bodies.

Error codes per field (the site shows its own message for each, in 4 languages): required, format, length, range,
consent. Unknown fields (prices, totals) are ignored: money is computed only by pricing.price_items.
The same rules live in web/obsidian-ice-design/js/checkout.js (validateOrderForm).
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass
from typing import Any, Optional

from .pricing import CartItem
from .receipts import ReceiptError, unpack_receipt

LANGS = ("qq", "uz", "ru", "en")
MAX_ITEMS = 30
MAX_QTY = 20
NAME_MIN, NAME_MAX = 2, 60
ADDRESS_MIN, ADDRESS_MAX = 5, 200
COMMENT_MAX = 500
NAME_MARKS = " 'ʻʼ’‘-"
PAYMENTS = ("cash", "card_transfer")

_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
_UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
_PHONE_CHARS = re.compile(r"^\+?[\d\s()\-]+$")


class FieldErrors(Exception):
    def __init__(self, fields: dict[str, str]):
        super().__init__("validation")
        self.fields = fields


@dataclass(frozen=True)
class OrderRequest:
    items: list[CartItem]
    name: str
    phone: str
    method: str
    address: Optional[str]
    comment: Optional[str]
    lang: str
    idempotency_key: str
    payment: str = "cash"  # 'cash' | 'card_transfer' (stage 5b)
    receipt: Optional[bytes] = None  # card_transfer: raw picture after parsing, clean JPEG once the route has cleaned it


@dataclass(frozen=True)
class CourseApplicationRequest:
    course_slug: str
    name: str
    phone: str
    comment: Optional[str]
    lang: str
    idempotency_key: str


def normalize_phone(raw: Any) -> Optional[str]:
    """+998XXXXXXXXX from '90 123 45 67', '+998 (90) 123-45-67', '998901234567'; anything else -> None."""
    if not isinstance(raw, str) or not _PHONE_CHARS.match(raw.strip()):
        return None
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 9 and not raw.strip().startswith("+"):
        return "+998" + digits
    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    return None


def _text(value: Any) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError
    value = " ".join(unicodedata.normalize("NFC", value).split())
    return value or None


def _name(value: Any, errs: dict[str, str]) -> str:
    try:
        name = _text(value)
    except TypeError:
        errs["name"] = "format"
        return ""
    if name is None:
        errs["name"] = "required"
    elif not NAME_MIN <= len(name) <= NAME_MAX:
        errs["name"] = "length"
    elif not all(ch.isalpha() or ch in NAME_MARKS for ch in name) or sum(ch.isalpha() for ch in name) < 2:
        errs["name"] = "format"
    return name or ""


def _phone(value: Any, errs: dict[str, str]) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        errs["phone"] = "required"
        return ""
    phone = normalize_phone(value)
    if phone is None:
        errs["phone"] = "format"
    return phone or ""


def _optional_text(value: Any, field: str, limit: int, errs: dict[str, str]) -> Optional[str]:
    try:
        out = _text(value)
    except TypeError:
        errs[field] = "format"
        return None
    if out is not None and len(out) > limit:
        errs[field] = "length"
    return out


def _common(body: dict[str, Any], errs: dict[str, str]) -> tuple[str, str]:
    lang = body.get("lang")
    if lang not in LANGS:
        errs["lang"] = "format"
    if body.get("consent") is not True:
        errs["consent"] = "consent"
    key = body.get("idempotencyKey")
    if not isinstance(key, str) or not _UUID4.match(key.lower()):
        errs["idempotencyKey"] = "format"
    return (lang if isinstance(lang, str) else ""), (key.lower() if isinstance(key, str) else "")


def _items(raw: Any, errs: dict[str, str]) -> list[CartItem]:
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_ITEMS:
        errs["items"] = "length"
        return []
    merged: dict[tuple[str, str], int] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            errs["items"] = "format"
            return []
        kind, slug, qty = entry.get("kind"), entry.get("id"), entry.get("qty")
        if kind not in ("product", "bundle") or not isinstance(slug, str) or not _SLUG.match(slug) \
                or not isinstance(qty, int) or isinstance(qty, bool):
            errs["items"] = "format"
            return []
        merged[(kind, slug)] = merged.get((kind, slug), 0) + qty
    if any(not 1 <= qty <= MAX_QTY for qty in merged.values()) or len(merged) > MAX_ITEMS:
        errs["items"] = "range"
        return []
    return [CartItem(kind, slug, qty) for (kind, slug), qty in merged.items()]  # type: ignore[arg-type]


def parse_order(body: Any) -> OrderRequest:
    if not isinstance(body, dict):
        raise FieldErrors({"body": "format"})
    errs: dict[str, str] = {}
    items = _items(body.get("items"), errs)
    customer = body.get("customer") if isinstance(body.get("customer"), dict) else {}
    name = _name(customer.get("name"), errs)
    phone = _phone(customer.get("phone"), errs)
    delivery = body.get("delivery") if isinstance(body.get("delivery"), dict) else {}
    method = delivery.get("method")
    address: Optional[str] = None
    if method not in ("pickup", "delivery"):
        errs["delivery"] = "format"
    elif method == "delivery":
        address = _optional_text(delivery.get("address"), "address", ADDRESS_MAX, errs)
        if "address" not in errs:
            if address is None:
                errs["address"] = "required"
            elif len(address) < ADDRESS_MIN:
                errs["address"] = "length"
    comment = _optional_text(body.get("comment"), "comment", COMMENT_MAX, errs)
    payment, receipt = _payment(body, errs)
    lang, key = _common(body, errs)
    if errs:
        raise FieldErrors(errs)
    return OrderRequest(items, name, phone, str(method), address, comment, lang, key, payment, receipt)


def _payment(body: dict, errs: dict[str, str]) -> tuple[str, Optional[bytes]]:
    payment = body.get("payment", "cash")
    if payment not in PAYMENTS:
        errs["payment"] = "format"
        return "cash", None
    if payment != "card_transfer":
        return str(payment), None
    receipt = body.get("receipt")
    if receipt is None:
        errs["receipt"] = "required"
        return str(payment), None
    if not isinstance(receipt, dict) or not isinstance(receipt.get("data"), str):
        errs["receipt"] = "format"
        return str(payment), None
    try:
        return str(payment), unpack_receipt(receipt["data"])  # the picture itself is checked later (clean_receipt)
    except ReceiptError as err:
        errs["receipt"] = err.code
        return str(payment), None


def parse_course_application(body: Any) -> CourseApplicationRequest:
    if not isinstance(body, dict):
        raise FieldErrors({"body": "format"})
    errs: dict[str, str] = {}
    course = body.get("courseId")
    if not isinstance(course, str) or not _SLUG.match(course):
        errs["courseId"] = "format"
    name = _name(body.get("name"), errs)
    phone = _phone(body.get("phone"), errs)
    comment = _optional_text(body.get("comment"), "comment", COMMENT_MAX, errs)
    lang, key = _common(body, errs)
    if errs:
        raise FieldErrors(errs)
    return CourseApplicationRequest(str(course), name, phone, comment, lang, key)


def request_hash(req: OrderRequest | CourseApplicationRequest) -> str:
    """sha256 of the validated request without its idempotency key: same key + other hash = a conflict."""
    data = asdict(req)
    data.pop("idempotency_key")
    if data.get("payment") == "cash":  # cash orders hash exactly as before stage 5b (replays across the deploy)
        data.pop("payment")
        data.pop("receipt")
    elif data.get("receipt") is not None:
        data["receipt"] = hashlib.sha256(data["receipt"]).hexdigest()
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
