"""Sales-bot texts (owner's picks 2026-12-15: staff 1A, lead in the same style, customer 3A, greeting 4A with icons)."""
from datetime import datetime, timezone

import pytest

from jaxa_api.services import bot_texts as bt

T = {"qq": "Carbon Cedar Shampun", "uz": "Carbon Cedar Şampun", "ru": "Шампунь", "en": "Shampoo"}


def card(**kw) -> bt.OrderCard:
    base = dict(order_id=12, number="JB-00012", created_at=datetime(2026, 12, 15, 9, 32, tzinfo=timezone.utc),
                items=[(T, 1, 95000), ({"uz": "Matte Clay Pomada"}, 2, 170000)], delivery_fee=0, total=265000,
                delivery_method="pickup", address=None, comment="Kechqurun", name="Aziz", phone="+998900000000",
                status="new", lang="qq")
    base.update(kw)
    return bt.OrderCard(**base)


def test_render_order_has_number_items_total_contact():
    text = bt.render_order(card(), "uz")
    for part in ("JB-00012", "Carbon Cedar Şampun × 1", "95 000 so'm", "Matte Clay Pomada × 2", "265 000 so'm",
                 "Aziz", "+998900000000", "Kechqurun", "15.12.2026, 14:32", "🆕"):
        assert part in text


def test_render_delivery_shows_address_and_fee():
    text = bt.render_order(card(delivery_method="delivery", address="Nukus, 1-uy", delivery_fee=15000), "uz")
    assert "Nukus, 1-uy" in text and "15 000 so'm" in text and "🚚" in text


def test_render_qq_staff():
    text = bt.render_order(card(), "qq")
    assert "JB-00012" in text and "Carbon Cedar Shampun" in text


def test_render_long_comment_is_cut():
    text = bt.render_order(card(comment="x" * 5000), "uz")
    assert len(text) <= 4096 and "JB-00012" in text and "+998900000000" in text and "Holat" in text


def test_html_kept_as_text():
    text = bt.render_order(card(name="<b>Ali</b>", comment="<script>"), "uz")
    assert "<b>Ali</b>" in text and "<script>" in text  # plain text, Telegram shows it as typed


def test_actor_in_status_line():
    text = bt.render_order(card(status="preparing"), "uz", actor="Jasur", at=datetime(2026, 12, 15, 9, 35,
                                                                                       tzinfo=timezone.utc))
    assert "Qabul qilindi — Jasur, 14:35" in text


@pytest.mark.parametrize("status,method,datas", [
    ("new", "pickup", ["o:12:preparing", "o:12:cancel"]),
    ("preparing", "pickup", ["o:12:ready", "o:12:cancel"]),
    ("ready", "delivery", ["o:12:delivered", "o:12:cancel"]),
    ("delivered", "pickup", []),
    ("cancelled", "pickup", []),
])
def test_keyboard_by_status(status, method, datas):
    kb = bt.order_keyboard(12, status, method, "uz")
    assert [b["callback_data"] for row in kb for b in row] == datas


def test_delivery_buttons_say_on_the_way():
    labels = [b["text"] for row in bt.order_keyboard(12, "preparing", "delivery", "uz") for b in row]
    assert any("Yölga çiqdi" in label for label in labels)


def test_confirm_cancel_keyboard():
    kb = bt.order_keyboard(12, "ready", "pickup", "uz", confirm_cancel=True)
    assert [b["callback_data"] for row in kb for b in row] == ["o:12:cancelled", "o:12:back"]


def test_callback_data_under_64_bytes():
    big = 10**12 - 1
    for kb in (bt.order_keyboard(big, "new", "pickup", "uz", confirm_cancel=True),
               bt.order_keyboard(big, "preparing", "delivery", "uz"), bt.lead_keyboard(big, "new", "uz")):
        for row in kb:
            for button in row:
                assert len(button["callback_data"].encode()) <= 64


@pytest.mark.parametrize("data", ["", "o:1", "o:x:ready", "o:1:drop table", "z:1:ready", "o:1234567890123:ready",
                                  "o:1:ready:extra", "o:-1:ready", "c:1:preparing", "o:1:enrolled"])
def test_parse_callback_rejects_junk(data):
    assert bt.parse_callback(data) is None


def test_parse_callback_ok():
    assert bt.parse_callback("o:12:ready") == ("o", 12, "ready")
    assert bt.parse_callback("c:3:enrolled") == ("c", 3, "enrolled")
    assert bt.parse_callback("s:4:delok") == ("s", 4, "delok")


def test_render_lead():
    lead = bt.LeadCard(app_id=3, course_title={"uz": "Soç oliş asoslari"}, name="Aziz", phone="+998900000000",
                       comment="Kechki guruh?", lang="qq", status="new",
                       created_at=datetime(2026, 12, 15, 10, 10, tzinfo=timezone.utc))
    text = bt.render_lead(lead, "uz")
    for part in ("🎓", "Soç oliş asoslari", "Aziz", "+998900000000", "Kechki guruh?", "🆕"):
        assert part in text
    assert [b["callback_data"] for row in bt.lead_keyboard(3, "new", "uz") for b in row] == \
        ["c:3:contacted", "c:3:enrolled", "c:3:rejected"]
    assert bt.lead_keyboard(3, "enrolled", "uz") == []


@pytest.mark.parametrize("lang", ["qq", "uz", "ru", "en"])
@pytest.mark.parametrize("method", ["pickup", "delivery"])
@pytest.mark.parametrize("status", ["preparing", "ready", "delivered", "cancelled"])
def test_customer_status_texts_in_four_languages(lang, method, status):
    text = bt.customer_status_text(status, "JB-00012", method, lang)
    assert "JB-00012" in text and len(text) < 200


def test_customer_text_has_no_contact_data():
    text = bt.customer_status_text("ready", "JB-00012", "delivery", "uz")
    assert "🚚" in text and "+998" not in text


def test_customer_unknown_lang_falls_back_to_qq():
    assert bt.customer_status_text("ready", "JB-1", "pickup", "de") == bt.customer_status_text("ready", "JB-1",
                                                                                               "pickup", "qq")


@pytest.mark.parametrize("code,lang", [("ru", "ru"), ("ru-RU", "ru"), ("en", "en"), ("uz", "uz"), ("kaa", "qq"),
                                       (None, "qq"), ("de", "qq")])
def test_lang_from_telegram(code, lang):
    assert bt.lang_from_telegram(code) == lang


def test_greeting_has_shop_button():
    text, kb = bt.greeting("uz", "https://jaxabarber.vercel.app")
    assert "👋" in text and kb == [[{"text": "🛍 Dökonni oçiş", "url": "https://jaxabarber.vercel.app"}]]
    _, kb_none = bt.greeting("uz", "")
    assert kb_none is None


def test_money():
    assert bt.money(265000) == "265 000 so'm" and bt.money(0) == "0 so'm"


# --------------------------------------------------------------------------- stage 5b: card transfer

def test_render_order_card_line():
    checking = bt.render_order(card(payment_method="card_transfer", payment_status="checking"), "uz")
    assert "💳" in checking and "kartaga" in checking and "(naqd)" not in checking
    assert "💳" not in bt.render_order(card(), "uz")
    assert "💳" in bt.render_order(card(payment_method="card_transfer", payment_status="checking"), "qq")


def test_checking_shows_payment_buttons():
    kb = bt.order_keyboard(12, "new", "pickup", "uz", payment_status="checking")
    assert [(b["text"], b["callback_data"]) for row in kb for b in row] == [
        ("✅ Pul keldi", "o:12:paid"), ("❌ Pul kelmadi", "o:12:nopay")]


def test_nopay_asks_confirm():
    kb = bt.order_keyboard(12, "new", "pickup", "uz", payment_status="checking", confirm_nopay=True)
    assert [b["callback_data"] for row in kb for b in row] == ["o:12:nopayok", "o:12:back"]
    text = bt.render_order(card(payment_method="card_transfer", payment_status="checking"), "uz", confirm_nopay=True)
    assert "omborga qaytadi" in text


def test_paid_shows_normal_buttons():
    kb = bt.order_keyboard(12, "new", "pickup", "uz", payment_status="paid")
    assert [b["callback_data"] for row in kb for b in row] == ["o:12:preparing", "o:12:cancel"]


def test_payment_actions_parse():
    for action in ("paid", "nopay", "nopayok"):
        assert bt.parse_callback(f"o:5:{action}") == ("o", 5, action)


@pytest.mark.parametrize("lang", ["qq", "uz", "ru", "en"])
@pytest.mark.parametrize("status", ["payment_ok", "payment_rejected"])
def test_customer_payment_messages(lang, status):
    for method in ("pickup", "delivery"):
        text = bt.customer_status_text(status, "JB-00012", method, lang)
        assert "JB-00012" in text and len(text) < 200


def test_customer_texts_same_keys_in_every_language():
    keys = set(bt.CUSTOMER["qq"])
    for lang in bt.LANGS:
        assert set(bt.CUSTOMER[lang]) == keys, lang


def test_login_texts_exist():
    for lang in bt.LANGS:
        for key in ("ask_phone", "phone_button", "login_ok", "login_bad", "code", "foreign_contact"):
            assert bt.CUSTOMER[lang][key].strip()
        assert "{code}" in bt.CUSTOMER[lang]["code"]


def test_contact_keyboard_shape():
    kb = bt.contact_keyboard("qq")
    assert kb["keyboard"][0][0]["request_contact"] is True and kb["one_time_keyboard"] and kb["resize_keyboard"]
