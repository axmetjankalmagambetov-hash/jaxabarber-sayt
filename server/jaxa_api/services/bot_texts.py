"""Sales-bot texts and keyboards (pure functions, no database). Owner's picks 2026-12-15: staff order message 1A
(icons, sections), course lead in the same style, customer status 3A (warm, explains the next step; delivery has its
own words), greeting 4A with icons. Uzbek is written in the 2026 alphabet like the site. Karakalpak is not reviewed by
a native speaker yet. Plain text only: Telegram shows names and comments exactly as typed."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from ..i18n_text import pick

TASHKENT = timezone(timedelta(hours=5))
MAX_LEN = 4096
LANGS = ("qq", "uz", "ru", "en")
STAFF_LANGS = ("uz", "qq")
Keyboard = list[list[dict[str, str]]]

ORDER_ACTIONS = ("open", "preparing", "ready", "delivered", "cancel", "cancelled", "back", "paid", "nopay", "nopayok")
LEAD_ACTIONS = ("open", "contacted", "enrolled", "rejected")
STAFF_ACTIONS = ("del", "delok", "back")
_CALLBACK = re.compile(r"^([ocs]):([1-9]\d{0,11}):([a-z]{3,9})$")
_ALLOWED = {"o": ORDER_ACTIONS, "c": LEAD_ACTIONS, "s": STAFF_ACTIONS}


@dataclass
class OrderCard:
    order_id: int
    number: str
    created_at: datetime
    items: list[tuple[dict[str, Any], int, int]]  # (title jsonb, qty, line total)
    delivery_fee: int
    total: int
    delivery_method: str  # pickup | delivery
    address: Optional[str]
    comment: Optional[str]
    name: str
    phone: str
    status: str
    lang: Optional[str]
    payment_method: str = "cash"  # cash | card_transfer (stage 5b)
    payment_status: str = "unpaid"  # unpaid | checking | paid | cancelled


@dataclass
class LeadCard:
    app_id: int
    course_title: dict[str, Any]
    name: str
    phone: str
    comment: Optional[str]
    lang: Optional[str]
    status: str
    created_at: datetime


# --------------------------------------------------------------------------- staff texts (uz, qq)

STAFF: dict[str, dict[str, str]] = {
    "uz": {
        "order_new": "🛒 Yangi buyurtma {number}",
        "total": "💰 Jami: {total} (naqd)",
        "total_card": "💰 Jami: {total} (kartaga)",
        "pay_checking": "💳 Kartaga ötkazma — çek tekşirilmoqda",
        "pay_paid": "💳 Kartaga ötkazma — ✅ pul keldi",
        "pay_cancelled": "💳 Kartaga ötkazma — ❌ pul kelmadi",
        "paid": "✅ Pul keldi",
        "nopay": "❌ Pul kelmadi",
        "confirm_nopay": "Pul kelmadimi? Buyurtma bekor böladi, tovar omborga qaytadi.",
        "yes_nopay": "Ha, pul kelmadi",
        "fee": "🚚 Yetkazib beriş narxi: {fee}",
        "pickup": "🏪 Olib ketiş (salondan)",
        "delivery": "🚚 Yetkazib beriş: {address}",
        "comment": "💬 Izoh: {comment}",
        "status": "Holat: {label}",
        "lead_new": "🎓 Yangi kurs arizasi",
        "course": "Kurs: {course}",
        "lead_lang": "🌐 Til: {lang}",
        "confirm_cancel": "Bekor qilasizmi? Tovar omborga qaytadi.",
        "yes_cancel": "Ha, bekor qiliş",
        "back": "↩️ Orqaga",
        "cancel": "❌ Bekor qiliş",
        "open_orders": "📋 Oçiq buyurtmalar: {count}",
        "no_open_orders": "✅ Oçiq buyurtma yöq.",
        "new_leads": "🎓 Yangi arizalar: {count}",
        "no_new_leads": "✅ Yangi ariza yöq.",
        "changed": "✅ Holat özgardi",
        "stale": "⚠️ Bu allaqaçon özgargan",
        "denied": "⛔ Ruxsat yöq",
        "invite": "🔗 Menejer uçun havola (24 soat, bir marta işlaydi):\n{link}\n\nUni menejerga yuboring.",
        "invite_ok": "✅ Siz Jaxa Barber sotuv botiga menejer bölib qöşildingiz.\n"
                     "🔔 Yangi buyurtmalar va arizalar şu yerga keladi.\n📋 /buyurtmalar  🎓 /arizalar",
        "invite_bad": "⚠️ Havola eskirgan yoki işlatilgan. Egadan yangisini sörang.",
        "staff_list": "👥 Xodimlar:",
        "owner": "ega",
        "manager": "menejer",
        "remove": "🗑 Öçiriş: {name}",
        "confirm_remove": "{name} — öçirasizmi?",
        "yes_remove": "Ha, öçiriş",
        "removed": "✅ Öçirildi",
        "staff_help": "📋 /buyurtmalar — oçiq buyurtmalar\n🎓 /arizalar — yangi arizalar\n"
                      "➕ /xodim — menejer qöşiş\n👥 /xodimlar — xodimlar",
    },
    "qq": {
        "order_new": "🛒 Jańa buyırtpa {number}",
        "total": "💰 Jámi: {total} (naq)",
        "total_card": "💰 Jámi: {total} (kartaǵa)",
        "pay_checking": "💳 Kartaǵa awdarma — chek tekserilmekte",
        "pay_paid": "💳 Kartaǵa awdarma — ✅ pul keldi",
        "pay_cancelled": "💳 Kartaǵa awdarma — ❌ pul kelmedi",
        "paid": "✅ Pul keldi",
        "nopay": "❌ Pul kelmedi",
        "confirm_nopay": "Pul kelmedi me? Buyırtpa biykar boladı, tovar skladqa qaytadı.",
        "yes_nopay": "Awa, pul kelmedi",
        "fee": "🚚 Jetkerip beriw bahası: {fee}",
        "pickup": "🏪 Alıp ketiw (salonnan)",
        "delivery": "🚚 Jetkerip beriw: {address}",
        "comment": "💬 Túsindirme: {comment}",
        "status": "Halatı: {label}",
        "lead_new": "🎓 Jańa kurs arzası",
        "course": "Kurs: {course}",
        "lead_lang": "🌐 Til: {lang}",
        "confirm_cancel": "Biykar etesiz be? Tovar skladqa qaytadı.",
        "yes_cancel": "Awa, biykar etiw",
        "back": "↩️ Artqa",
        "cancel": "❌ Biykar etiw",
        "open_orders": "📋 Ashıq buyırtpalar: {count}",
        "no_open_orders": "✅ Ashıq buyırtpa joq.",
        "new_leads": "🎓 Jańa arzalar: {count}",
        "no_new_leads": "✅ Jańa arza joq.",
        "changed": "✅ Halatı ózgerdi",
        "stale": "⚠️ Bul áldeqashan ózgergen",
        "denied": "⛔ Ruqsat joq",
        "invite": "🔗 Menedjer ushın siltew (24 saat, bir ret isleydi):\n{link}\n\nOnı menedjerge jiberiń.",
        "invite_ok": "✅ Siz Jaxa Barber satıw botına menedjer bolıp qosıldıńız.\n"
                     "🔔 Jańa buyırtpalar hám arzalar usı jerge keledi.\n📋 /buyurtmalar  🎓 /arizalar",
        "invite_bad": "⚠️ Siltewdiń múddeti ótken yamasa paydalanılǵan. Iyesinen jańasın sorań.",
        "staff_list": "👥 Xızmetkerler:",
        "owner": "iyesi",
        "manager": "menedjer",
        "remove": "🗑 Óshiriw: {name}",
        "confirm_remove": "{name} — óshiresiz be?",
        "yes_remove": "Awa, óshiriw",
        "removed": "✅ Óshirildi",
        "staff_help": "📋 /buyurtmalar — ashıq buyırtpalar\n🎓 /arizalar — jańa arzalar\n"
                      "➕ /xodim — menedjer qosıw\n👥 /xodimlar — xızmetkerler",
    },
}

# order status labels for staff; delivery orders say "on the way" / "delivered" instead of "ready" / "handed over"
STAFF_STATUS: dict[str, dict[str, str]] = {
    "uz": {"new": "🆕 Yangi", "preparing": "👨‍🔧 Qabul qilindi", "ready": "📦 Tayyor", "ready_d": "🚚 Yölda",
           "delivered": "🤝 Topşirildi", "delivered_d": "✅ Yetkazildi", "cancelled": "❌ Bekor qilindi"},
    "qq": {"new": "🆕 Jańa", "preparing": "👨‍🔧 Qabıl etildi", "ready": "📦 Tayın", "ready_d": "🚚 Jolda",
           "delivered": "🤝 Tapsırıldı", "delivered_d": "✅ Jetkerildi", "cancelled": "❌ Biykar etildi"},
}
STAFF_BUTTON: dict[str, dict[str, str]] = {
    "uz": {"preparing": "✅ Qabul qilindi", "ready": "📦 Tayyor", "ready_d": "🚚 Yölga çiqdi",
           "delivered": "🤝 Topşirildi", "delivered_d": "✅ Yetkazildi"},
    "qq": {"preparing": "✅ Qabıl etildi", "ready": "📦 Tayın", "ready_d": "🚚 Jolǵa shıqtı",
           "delivered": "🤝 Tapsırıldı", "delivered_d": "✅ Jetkerildi"},
}
LEAD_STATUS: dict[str, dict[str, str]] = {
    "uz": {"new": "🆕 Yangi", "contacted": "📞 Boğlanildi", "enrolled": "🎓 Yozildi", "rejected": "✖️ Rad etildi"},
    "qq": {"new": "🆕 Jańa", "contacted": "📞 Baylanısıldı", "enrolled": "🎓 Jazıldı", "rejected": "✖️ Biykarlandı"},
}
LANG_NAMES: dict[str, dict[str, str]] = {
    "uz": {"qq": "qoraqalpoqça", "uz": "özbekça", "ru": "rusça", "en": "inglizça"},
    "qq": {"qq": "qaraqalpaqsha", "uz": "ózbekshe", "ru": "orıssha", "en": "inglisshe"},
}

# --------------------------------------------------------------------------- customer texts (qq, uz, ru, en)

CUSTOMER: dict[str, dict[str, str]] = {
    "qq": {
        "payment_ok": "💳 {n} buyırtpańız ushın tólem tastıyıqlandı. Raxmet!",
        "payment_rejected": "❌ {n} buyırtpańız ushın tólem tabılmadı, buyırtpa biykar etildi. Sorawıńız bolsa, salonǵa qońıraw etiń.",
        "preparing": "✅ {n} buyırtpańız qabıl etildi. Tayın bolǵanda xabar beremiz.",
        "preparing_d": "✅ {n} buyırtpańız qabıl etildi. Jolǵa shıqqanda xabar beremiz.",
        "ready": "📦 {n} tayın! Salonǵa kelip alıp ketiwińiz múmkin.",
        "ready_d": "🚚 {n} jolda! Kurer tez arada jetkerip beredi.",
        "delivered": "🤝 {n} tapsırıldı. Satıp alǵanıńız ushın raxmet!",
        "delivered_d": "✅ {n} jetkerildi. Satıp alǵanıńız ushın raxmet!",
        "cancelled": "❌ {n} buyırtpańız biykar etildi. Sorawıńız bolsa, salonǵa qońıraw etiń.",
        "new": "🆕 {n} buyırtpańız alındı. Tez arada kórip shıǵamız.",
        "linked": "🔔 Endi {n} buyırtpańızdıń halatı usı jerge keledi.",
        "bad_link": "⚠️ Siltew qáte yamasa múddeti ótken.",
        "greeting": "👋 Assalawma áleykum!\n💈 Bul Jaxa Barber dúkanınıń botı.\n"
                    "🔔 Buyırtpa berseńiz, onıń halatı usı jerge keledi.",
        "shop": "🛍 Dúkandı ashıw",
        "ask_phone": "📱 Saytqa kiriw ushın telefon nomerińizdi jiberiń: tómendegi túymeni basıń.",
        "phone_button": "📱 Nomerdi jiberiw",
        "login_ok": "✅ Saytqa kirdińiz! Endi saytqa qaytıń.",
        "login_bad": "⚠️ Kiriw siltewi qáte yamasa múddeti ótken. Saytta «Telegram arqalı kiriw» túymesin qaytadan basıń.",
        "code": "🔑 Saytqa kiriw kodı: {code}\nKod 5 minut isleydi. Onı hesh kimge aytpań.",
        "foreign_contact": "⚠️ Tek óz nomerińizdi jiberiń: tómendegi túymeni basıń.",
    },
    "uz": {
        "payment_ok": "💳 {n} buyurtmangiz uçun tölov tasdiqlandi. Rahmat!",
        "payment_rejected": "❌ {n} buyurtmangiz uçun tölov topilmadi, buyurtma bekor qilindi. Savol bölsa, salonga qönğiroq qiling.",
        "preparing": "✅ {n} buyurtmangiz qabul qilindi. Tayyor bölganda xabar beramiz.",
        "preparing_d": "✅ {n} buyurtmangiz qabul qilindi. Yölga çiqqanda xabar beramiz.",
        "ready": "📦 {n} tayyor! Salonga kelib olib ketişingiz mumkin.",
        "ready_d": "🚚 {n} yölda! Kuryer tez orada yetkazib beradi.",
        "delivered": "🤝 {n} topşirildi. Xaridingiz uçun rahmat!",
        "delivered_d": "✅ {n} yetkazildi. Xaridingiz uçun rahmat!",
        "cancelled": "❌ {n} buyurtmangiz bekor qilindi. Savol bölsa, salonga qönğiroq qiling.",
        "new": "🆕 {n} buyurtmangiz olindi. Tez orada körib çiqamiz.",
        "linked": "🔔 Endi {n} buyurtmangiz holati şu yerga keladi.",
        "bad_link": "⚠️ Havola notöğri yoki eskirgan.",
        "greeting": "👋 Assalomu alaykum!\n💈 Bu Jaxa Barber dökonining boti.\n"
                    "🔔 Buyurtma bersangiz, uning holati şu yerga keladi.",
        "shop": "🛍 Dökonni oçiş",
        "ask_phone": "📱 Saytga kiriş uçun telefon raqamingizni yuboring: pastdagi tugmani bosing.",
        "phone_button": "📱 Raqamni yuboriş",
        "login_ok": "✅ Saytga kirdingiz! Endi saytga qayting.",
        "login_bad": "⚠️ Kiriş havolasi notöğri yoki eskirgan. Saytda «Telegram orqali kiriş» tugmasini qayta bosing.",
        "code": "🔑 Saytga kiriş kodi: {code}\nKod 5 daqiqa işlaydi. Uni heç kimga aytmang.",
        "foreign_contact": "⚠️ Faqat öz raqamingizni yuboring: pastdagi tugmani bosing.",
    },
    "ru": {
        "payment_ok": "💳 Оплата заказа {n} подтверждена. Спасибо!",
        "payment_rejected": "❌ Оплата заказа {n} не найдена, заказ отменён. Если есть вопросы, позвоните в салон.",
        "preparing": "✅ Заказ {n} принят. Сообщим, когда будет готов.",
        "preparing_d": "✅ Заказ {n} принят. Сообщим, когда отправим.",
        "ready": "📦 Заказ {n} готов! Можно забрать в салоне.",
        "ready_d": "🚚 Заказ {n} в пути! Курьер скоро привезёт.",
        "delivered": "🤝 Заказ {n} выдан. Спасибо за покупку!",
        "delivered_d": "✅ Заказ {n} доставлен. Спасибо за покупку!",
        "cancelled": "❌ Заказ {n} отменён. Если есть вопросы, позвоните в салон.",
        "new": "🆕 Заказ {n} получен. Скоро посмотрим.",
        "linked": "🔔 Теперь статус заказа {n} будет приходить сюда.",
        "bad_link": "⚠️ Ссылка неверная или устарела.",
        "greeting": "👋 Здравствуйте!\n💈 Это бот магазина Jaxa Barber.\n"
                    "🔔 Оформите заказ — его статус будет приходить сюда.",
        "shop": "🛍 Открыть магазин",
        "ask_phone": "📱 Чтобы войти на сайт, отправьте свой номер телефона: нажмите кнопку ниже.",
        "phone_button": "📱 Отправить номер",
        "login_ok": "✅ Вы вошли на сайт! Вернитесь на сайт.",
        "login_bad": "⚠️ Ссылка для входа неверная или устарела. Нажмите «Войти через Telegram» на сайте ещё раз.",
        "code": "🔑 Код для входа на сайт: {code}\nКод действует 5 минут. Никому его не сообщайте.",
        "foreign_contact": "⚠️ Отправьте только свой номер: нажмите кнопку ниже.",
    },
    "en": {
        "payment_ok": "💳 Payment for order {n} is confirmed. Thank you!",
        "payment_rejected": "❌ We could not find the payment for order {n}, so it was cancelled. Questions? Call the salon.",
        "preparing": "✅ Order {n} is confirmed. We'll let you know when it's ready.",
        "preparing_d": "✅ Order {n} is confirmed. We'll let you know when it's on the way.",
        "ready": "📦 Order {n} is ready! You can pick it up at the salon.",
        "ready_d": "🚚 Order {n} is on the way! The courier will bring it soon.",
        "delivered": "🤝 Order {n} handed over. Thank you for your purchase!",
        "delivered_d": "✅ Order {n} delivered. Thank you for your purchase!",
        "cancelled": "❌ Order {n} was cancelled. Questions? Call the salon.",
        "new": "🆕 Order {n} received. We'll look at it soon.",
        "linked": "🔔 Order {n} status updates will arrive here.",
        "bad_link": "⚠️ The link is wrong or expired.",
        "greeting": "👋 Hello!\n💈 This is the Jaxa Barber shop bot.\n"
                    "🔔 Place an order and its status will arrive here.",
        "shop": "🛍 Open the shop",
        "ask_phone": "📱 To log in to the site, send your phone number: tap the button below.",
        "phone_button": "📱 Send my number",
        "login_ok": "✅ You are logged in! Go back to the site.",
        "login_bad": "⚠️ The login link is wrong or expired. Tap «Log in with Telegram» on the site again.",
        "code": "🔑 Your site login code: {code}\nIt works for 5 minutes. Do not share it with anyone.",
        "foreign_contact": "⚠️ Please send your own number: tap the button below.",
    },
}


# --------------------------------------------------------------------------- helpers

def money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " so'm"


def local_time(at: datetime, with_date: bool = True) -> str:
    local = at.astimezone(TASHKENT)
    return local.strftime("%d.%m.%Y, %H:%M") if with_date else local.strftime("%H:%M")


def staff_lang(lang: Optional[str]) -> str:
    return lang if lang in STAFF_LANGS else "uz"


def customer_lang(lang: Optional[str]) -> str:
    return lang if lang in LANGS else "qq"


def lang_from_telegram(code: Optional[str]) -> str:
    base = (code or "").split("-")[0].lower()
    return base if base in ("ru", "en", "uz") else "qq"


def _d(key: str, method: str) -> str:
    return key + "_d" if method == "delivery" and key in ("ready", "delivered", "preparing") else key


def order_status_label(status: str, method: str, lang: str) -> str:
    labels = STAFF_STATUS[staff_lang(lang)]
    return labels.get(_d(status, method) if status != "preparing" else status, labels.get(status, status))


def _fit(head: list[str], comment_line: Optional[str], tail: list[str]) -> str:
    """Joins the parts; when too long for Telegram, the comment is cut first, then the item lines."""
    def join(c: Optional[str], h: list[str]) -> str:
        return "\n".join([*h, *([c] if c else []), *tail])

    text = join(comment_line, head)
    if len(text) <= MAX_LEN:
        return text
    if comment_line:
        room = MAX_LEN - len(join("", head)) - 2
        comment_line = comment_line[:max(room, 0)].rstrip() + "…" if room > 20 else None
        text = join(comment_line, head)
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN - len("\n".join(tail)) - 2] + "…\n" + "\n".join(tail)
    return text


# --------------------------------------------------------------------------- staff messages

def render_order(order: OrderCard, lang: str, actor: Optional[str] = None, at: Optional[datetime] = None,
                 confirm_cancel: bool = False, confirm_nopay: bool = False) -> str:
    s = STAFF[staff_lang(lang)]
    head = [s["order_new"].format(number=order.number), "🕒 " + local_time(order.created_at), ""]
    head += [f"• {pick(title, lang)} × {qty} — {money(total)}" for title, qty, total in order.items]
    if order.delivery_fee:
        head.append(s["fee"].format(fee=money(order.delivery_fee)))
    card = order.payment_method == "card_transfer"
    head.append(s["total_card" if card else "total"].format(total=money(order.total)))
    if card:
        head.append(s.get("pay_" + order.payment_status, s["pay_checking"]))
    head.append("")
    head.append(s["delivery"].format(address=order.address or "—") if order.delivery_method == "delivery"
                else s["pickup"])
    comment = s["comment"].format(comment=order.comment) if order.comment else None
    label = order_status_label(order.status, order.delivery_method, lang)
    if actor and at:
        label += f" — {actor}, {local_time(at, with_date=False)}"
    tail = ["", "👤 " + order.name, "📞 " + order.phone, "", s["status"].format(label=label)]
    if confirm_cancel:
        tail.append(s["confirm_cancel"])
    if confirm_nopay:
        tail.append(s["confirm_nopay"])
    return _fit(head, comment, tail)


def order_keyboard(order_id: int, status: str, method: str, lang: str, confirm_cancel: bool = False,
                   payment_status: str = "unpaid", confirm_nopay: bool = False) -> Keyboard:
    s, b = STAFF[staff_lang(lang)], STAFF_BUTTON[staff_lang(lang)]
    if status in ("delivered", "cancelled"):
        return []
    if payment_status == "checking":  # card transfer: the money first, then the usual steps
        if confirm_nopay:
            return [[{"text": s["yes_nopay"], "callback_data": f"o:{order_id}:nopayok"},
                     {"text": s["back"], "callback_data": f"o:{order_id}:back"}]]
        return [[{"text": s["paid"], "callback_data": f"o:{order_id}:paid"},
                 {"text": s["nopay"], "callback_data": f"o:{order_id}:nopay"}]]
    if confirm_cancel:
        return [[{"text": s["yes_cancel"], "callback_data": f"o:{order_id}:cancelled"},
                 {"text": s["back"], "callback_data": f"o:{order_id}:back"}]]
    nxt = {"new": "preparing", "preparing": "ready", "ready": "delivered"}[status]
    label = b[_d(nxt, method) if nxt != "preparing" else nxt]
    return [[{"text": label, "callback_data": f"o:{order_id}:{nxt}"},
             {"text": s["cancel"], "callback_data": f"o:{order_id}:cancel"}]]


def render_lead(lead: LeadCard, lang: str, actor: Optional[str] = None, at: Optional[datetime] = None) -> str:
    sl = staff_lang(lang)
    s = STAFF[sl]
    head = [s["lead_new"], "🕒 " + local_time(lead.created_at), s["course"].format(course=pick(lead.course_title, sl)),
            "👤 " + lead.name, "📞 " + lead.phone, s["lead_lang"].format(lang=LANG_NAMES[sl].get(lead.lang or "", "—"))]
    comment = "💬 " + lead.comment if lead.comment else None
    label = LEAD_STATUS[sl].get(lead.status, lead.status)
    if actor and at:
        label += f" — {actor}, {local_time(at, with_date=False)}"
    return _fit(head, comment, ["", s["status"].format(label=label)])


def lead_keyboard(app_id: int, status: str, lang: str) -> Keyboard:
    labels = LEAD_STATUS[staff_lang(lang)]
    nxt = {"new": ["contacted", "enrolled", "rejected"], "contacted": ["enrolled", "rejected"]}.get(status, [])
    if not nxt:
        return []
    buttons = [{"text": labels[n], "callback_data": f"c:{app_id}:{n}"} for n in nxt]
    return [buttons[:1], buttons[1:]] if len(buttons) == 3 else [buttons]


def parse_callback(data: str) -> Optional[tuple[str, int, str]]:
    """'o:<id>:<action>' / 'c:…' / 's:…' -> (kind, id, action); anything else -> None."""
    match = _CALLBACK.match(data or "")
    if not match or match.group(3) not in _ALLOWED[match.group(1)]:
        return None
    return match.group(1), int(match.group(2)), match.group(3)


# --------------------------------------------------------------------------- customer messages

def customer_text(key: str, lang: Optional[str], **kw: str) -> str:
    return CUSTOMER[customer_lang(lang)][key].format(**kw)


def customer_status_text(status: str, number: str, method: str, lang: Optional[str]) -> str:
    return customer_text(_d(status, method), lang, n=number)


REMOVE_KEYBOARD: dict = {"remove_keyboard": True}


def contact_keyboard(lang: Optional[str]) -> dict:
    """A one-tap "send my number" reply keyboard (Telegram sends the user's own contact)."""
    return {"keyboard": [[{"text": customer_text("phone_button", lang), "request_contact": True}]],
            "one_time_keyboard": True, "resize_keyboard": True}


def greeting(lang: str, site_url: str) -> tuple[str, Optional[Keyboard]]:
    texts = CUSTOMER[customer_lang(lang)]
    url = site_url.strip()
    keyboard = [[{"text": texts["shop"], "url": url}]] if url.startswith("https://") else None
    return texts["greeting"], keyboard
