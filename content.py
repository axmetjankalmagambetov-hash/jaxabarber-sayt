"""What a master may change on his own site, how it is checked and where it is kept (the hidden editor, P7).

The site's content = the master's data.json (sample, or the bot's export) + an OVERRIDES document written by the
editor. Only the fields of FIELDS can be overridden; everything else (rating, visits, review texts, booking links,
slug) is never editable by the master. Once the master is linked to the bot (`start` is set), services, prices, hours
and rules belong to the bot and the editor shows them read-only, so the site and the bot never disagree on a price.

Storage: a small key-value store behind one interface - FileStore (local preview, tests) or UpstashStore (Redis over
REST, on Vercel). Keys per site: <slug>:published, <slug>:draft, <slug>:versions, <slug>:auth, <slug>:fail:<who>.
"""
import copy
import json
import os
import re
import threading
import time
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path

LANGS = ("uz", "qq", "ru")
MAX_VERSIONS = 20


@dataclass(frozen=True)
class Field:
    key: str
    kind: str            # text, multiline, int, phone, instagram, coords, services, hours, rules, reviews
    label: str           # shown in the editor (Uzbek)
    section: str         # hero, about, services, reviews, rules, place, final, seo
    max: int = 0         # characters for texts
    lo: int = 0          # range for numbers
    hi: int = 0
    per_lang: bool = False
    bot: bool = False    # owned by the bot once the master is linked to it
    hint: str = ""


SECTIONS = {"hero": "Bosh qism", "about": "Usta haqida", "services": "Xizmatlar", "reviews": "Fikrlar",
            "rules": "Qoidalar", "place": "Ish vaqti va manzil", "final": "Oxirgi boʻlim", "seo": "Google uchun"}

FIELDS = {f.key: f for f in (
    Field("name", "text", "Salon yoki usta nomi", "hero", max=40, hint="Saytning katta sarlavhasi"),
    Field("title", "text", "Kasbi", "hero", max=30, per_lang=True, hint="Masalan: Barber"),
    Field("city", "text", "Shahar yoki tuman", "hero", max=40, per_lang=True),
    Field("text.web_m_beat1", "text", "Bosh qism: 1-sarlavha", "hero", max=60, per_lang=True),
    Field("text.web_m_beat2", "text", "Bosh qism: 2-sarlavha", "hero", max=60, per_lang=True),
    Field("text.web_m_beat3", "text", "Bosh qism: 3-sarlavha", "hero", max=60, per_lang=True),
    Field("master", "text", "Ismi", "about", max=24, hint="«Usta haqida» boʻlimidagi katta ism"),
    Field("experience_years", "int", "Tajriba (yil)", "about", lo=0, hi=70),
    Field("bio", "multiline", "Oʻzi haqida", "about", max=400, per_lang=True),
    Field("photo", "photo", "Ustaning rasmi (dumaloq)", "about", hint="Telefondan rasm tanlang: oʻrtasi dumaloq qilib kesiladi"),
    Field("instagram", "instagram", "Instagram", "about", hint="Faqat nom: jaxa_barber"),
    Field("services", "services", "Xizmatlar va narxlar", "services", bot=True),
    Field("hidden_reviews", "reviews", "Namuna sharhlarni yashirish", "reviews"),
    Field("rules", "rules", "Qoidalar", "rules", bot=True),
    Field("hours", "hours", "Ish vaqti", "place", bot=True),
    Field("address", "text", "Manzil", "place", max=120, per_lang=True),
    Field("coords", "coords", "Xaritadagi joy", "place", hint="«Mening joylashuvim» yoki Yandex xarita havolasi"),
    Field("phone", "phone", "Telefon", "place", hint="+998 90 123 45 67"),
    Field("text.web_final_title", "text", "Oxirgi boʻlim: sarlavha", "final", max=60, per_lang=True),
    Field("text.web_final_sub", "text", "Oxirgi boʻlim: kichik matn", "final", max=90, per_lang=True),
    Field("telegram", "telegram", "Telegram (shaxsiy sahifa)", "final", hint="Masalan: jaxa_barber yoki t.me/jaxa_barber"),
    Field("youtube", "youtube", "YouTube kanali", "final", hint="Masalan: youtube.com/@kanal_nomi"),
    Field("description", "text", "Google qidiruvidagi tavsif", "seo", max=160, per_lang=True),
)}
OWNER_ONLY = ("sample",)   # the platform owner turns a sample page into a real one (noindex, "namuna" tags)


class Invalid(ValueError):
    """A value the editor must refuse; the message is shown to the master (Uzbek)."""


def bot_linked(data: dict) -> bool:
    return bool(data.get("start"))


def schema(data: dict) -> list[dict]:
    """The registry as the editor UI needs it."""
    out = []
    for f in FIELDS.values():
        item = asdict(f)
        item["locked"] = f.bot and bot_linked(data)
        item["section_label"] = SECTIONS[f.section]
        out.append(item)
    return out


# ---------------------------------------------------------------- values as they are now (for the editor)
def current(data: dict, fields: dict) -> dict:
    """Every editable field's value: the override if there is one, else what data.json / the texts give."""
    out = {}
    for key, f in FIELDS.items():
        if key in fields:
            out[key] = fields[key]
        elif key.startswith("text."):
            out[key] = None  # the built-in text; the editor shows it from the page
        elif key == "coords":
            out[key] = {"lat": data.get("lat"), "lon": data.get("lon")} if data.get("lat") is not None else None
        elif key == "hidden_reviews":
            out[key] = []
        else:
            out[key] = copy.deepcopy(data.get(key))
    return out


# ---------------------------------------------------------------- checking what the master typed
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def _text(value, f: Field, multiline: bool) -> str:
    if not isinstance(value, str):
        raise Invalid(f"{f.label}: matn kerak")
    value = value.replace("\r\n", "\n").strip()
    if not multiline:
        value = re.sub(r"\s*\n\s*", " ", value)
    if CONTROL.search(value):
        raise Invalid(f"{f.label}: ruxsat etilmagan belgi bor")
    if f.max and len(value) > f.max:
        raise Invalid(f"{f.label}: {f.max} ta belgidan oshmasin (hozir {len(value)})")
    return value


def _per_lang(value, f: Field, multiline: bool) -> dict:
    if isinstance(value, str):
        value = {"uz": value}
    if not isinstance(value, dict) or set(value) - set(LANGS):
        raise Invalid(f"{f.label}: tillar notoʻgʻri")
    out = {lang: _text(text, f, multiline) for lang, text in value.items() if text is not None}
    out = {lang: text for lang, text in out.items() if text}
    return out


def _int(value, label: str, lo: int, hi: int) -> int:
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise Invalid(f"{label}: {lo} dan {hi} gacha butun son")
    return value


def _time(value, label: str):
    if value in (None, ""):
        return None
    if not isinstance(value, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
        raise Invalid(f"{label}: vaqt SS:DD koʻrinishida (masalan 09:00)")
    return value


def clean(key: str, value, data: dict):
    """The checked value of one field, or Invalid."""
    f = FIELDS.get(key)
    if f is None:
        raise Invalid("Bu joyni oʻzgartirib boʻlmaydi")
    if f.bot and bot_linked(data):
        raise Invalid(f"{f.label}: botda oʻzgartiring")
    if f.kind in ("text", "multiline"):
        multiline = f.kind == "multiline"
        if f.per_lang:
            return _per_lang(value, f, multiline)  # empty = the part is hidden / the built-in text comes back
        out = _text(value, f, multiline)
        if key == "name" and not out:
            raise Invalid("Nomi boʻsh boʻlmasin")
        return out
    if f.kind == "int":
        return _int(value, f.label, f.lo, f.hi)
    if f.kind == "instagram":
        value = (value or "").strip()
        value = re.sub(r"^(https?://)?(www\.)?instagram\.com/", "", value).strip("/@ ")
        if value and not re.fullmatch(r"[A-Za-z0-9._]{1,30}", value):
            raise Invalid("Instagram: faqat lotin harflari, raqam, nuqta va _")
        return value or None
    if f.kind == "photo":  # a picture uploaded through /api/editor/upload: foto/<hash>.webp|jpg, or none
        if value in (None, ""):
            return None
        if not isinstance(value, str) or not re.fullmatch(r"foto/[0-9a-f]{16}\.(webp|jpg)", value):
            raise Invalid("Rasm: avval rasmni yuklang")
        return value
    if f.kind == "telegram":  # the master's own account; the booking bot is linked elsewhere
        value = (value or "").strip()
        value = re.sub(r"^(https?://)?(www\.)?(t\.me|telegram\.me)/", "", value).strip("/@ ")
        if value and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", value):
            raise Invalid("Telegram: foydalanuvchi nomi (5–32 ta lotin harfi, raqam yoki _)")
        return value or None
    if f.kind == "youtube":  # a channel, never a single video; stored as a clean https link without tracking
        value = (value or "").strip()
        if not value:
            return None
        if value.startswith("@"):
            value = "youtube.com/" + value
        m = re.fullmatch(r"(?:https?://)?(?:www\.|m\.)?youtube\.com(/(?:@[\w.-]{3,30}|channel/[\w-]{10,40}|c/[\w.-]{1,100}"
                         r"|user/[\w.-]{1,100}))/?(?:[?#].*)?", value)
        if not m:
            raise Invalid("YouTube: kanal havolasi (masalan youtube.com/@kanal_nomi)")
        return "https://www.youtube.com" + m.group(1)
    if f.kind == "phone":
        digits = re.sub(r"[\s()-]", "", value or "")
        if not digits:
            return None
        if re.fullmatch(r"\d{9}", digits):
            digits = "+998" + digits
        if not re.fullmatch(r"\+998\d{9}", digits):
            raise Invalid("Telefon: +998 va 9 ta raqam")
        return digits
    if f.kind == "coords":
        if value in (None, ""):
            return None
        if isinstance(value, str):  # a pasted Yandex Maps link: ...ll=59.61,42.46... or ...pt=lon,lat
            m = re.search(r"(?:ll|pt|whatshere%5Bpoint%5D)=(-?\d+\.\d+)(?:,|%2C)(-?\d+\.\d+)", value)
            if not m:
                raise Invalid("Xarita havolasidan joyni topib boʻlmadi")
            value = {"lon": float(m.group(1)), "lat": float(m.group(2))}
        try:
            lat, lon = float(value["lat"]), float(value["lon"])
        except (KeyError, TypeError, ValueError):
            raise Invalid("Xaritadagi joy notoʻgʻri") from None
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise Invalid("Xaritadagi joy notoʻgʻri")
        return {"lat": round(lat, 6), "lon": round(lon, 6)}
    if f.kind == "services":
        if not isinstance(value, list) or len(value) > 40:
            raise Invalid("Xizmatlar: roʻyxat (40 tagacha)")
        used = [s.get("id") for s in value if isinstance(s, dict) and isinstance(s.get("id"), int)]
        next_id = max(used + [s.get("id", 0) for s in data.get("services", []) if isinstance(s.get("id"), int)] + [0]) + 1
        out = []
        for s in value:
            if not isinstance(s, dict):
                raise Invalid("Xizmatlar: notoʻgʻri yozuv")
            name = _per_lang(s.get("name"), Field("name", "text", "Xizmat nomi", "services", max=50), False)
            if not name.get("uz"):
                raise Invalid("Xizmat nomi (oʻzbekcha) boʻsh boʻlmasin")
            item = {"id": s["id"] if isinstance(s.get("id"), int) else next_id,
                    "name": name,
                    "minutes": _int(s.get("minutes"), f"{name['uz']}: vaqti (daqiqa)", 5, 600),
                    "price": _int(s.get("price"), f"{name['uz']}: narxi", 0, 100_000_000)}
            if item["id"] == next_id:
                next_id += 1
            for extra, size in (("description", 120), ("category", 30)):
                text = _per_lang(s.get(extra) or {}, Field(extra, "text", f"{name['uz']}: {extra}", "services", max=size), False)
                if text:
                    item[extra] = text
            if s.get("varies"):
                item["varies"] = True
            out.append(item)
        return out
    if f.kind == "hours":
        if not isinstance(value, list) or len(value) != 7:
            raise Invalid("Ish vaqti: 7 kun")
        out = []
        for day, h in enumerate(value):
            h = h if isinstance(h, dict) else {}
            opens, closes = _time(h.get("open"), "Ochilish"), _time(h.get("close"), "Yopilish")
            if bool(opens) != bool(closes) or (opens and opens >= closes):
                raise Invalid("Ish vaqti: ochilish yopilishdan oldin boʻlsin")
            out.append({"day": day, "open": opens, "close": closes})
        return out
    if f.kind == "rules":
        value = value if isinstance(value, dict) else {}
        return {"cancel_before_hours": _int(value.get("cancel_before_hours", 0), "Bekor qilish (soat)", 0, 72),
                "max_reschedules": _int(value.get("max_reschedules", 0), "Koʻchirish soni", 0, 10),
                "deposit": bool(value.get("deposit"))}
    if f.kind == "reviews":  # only SAMPLE reviews may be hidden; a real customer's words stay
        reviews = data.get("reviews") or []
        if not isinstance(value, list):
            raise Invalid("Sharhlar: roʻyxat")
        out = sorted({int(i) for i in value if isinstance(i, int) and 0 <= i < len(reviews)})
        for i in out:
            if not reviews[i].get("sample", data.get("sample", False)):
                raise Invalid("Mijozning haqiqiy sharhini yashirib boʻlmaydi")
        return out
    raise Invalid("Nomaʼlum maydon")


# ---------------------------------------------------------------- data.json + overrides -> what the page shows
def apply(data: dict, fields: dict) -> tuple[dict, dict]:
    """(data with the overrides in, {i18n key: {lang: text}} overrides of built-in texts)."""
    data = copy.deepcopy(data)
    texts: dict = {}
    linked = bot_linked(data)
    for key, value in (fields or {}).items():
        f = FIELDS.get(key)
        if key in OWNER_ONLY:
            if key == "sample":
                data["sample"] = bool(value)
            continue
        if f is None or (f.bot and linked):
            continue
        if key.startswith("text."):
            if value:
                texts[key[5:]] = value
        elif key == "coords":
            data["lat"], data["lon"] = (value["lat"], value["lon"]) if value else (None, None)
        elif key == "hidden_reviews":
            hidden = set(value or [])
            data["reviews"] = [r for i, r in enumerate(data.get("reviews") or []) if i not in hidden]
        elif value in (None, "", {}, []) and key not in ("services",):
            data.pop(key, None)
        else:
            data[key] = value
    return data, texts


# ---------------------------------------------------------------- stores
class FileStore:
    """A JSON file (local preview and tests). Same interface as UpstashStore."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.Lock()

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return {}

    def _save(self, items: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def get(self, key: str):
        with self.lock:
            item = self._load().get(key)
        if item is None or (item.get("exp") and item["exp"] < time.time()):
            return None
        return item["v"]

    def set(self, key: str, value, ttl: int | None = None) -> None:
        with self.lock:
            items = self._load()
            items[key] = {"v": value, "exp": time.time() + ttl if ttl else None}
            self._save(items)

    def delete(self, key: str) -> None:
        with self.lock:
            items = self._load()
            items.pop(key, None)
            self._save(items)

    def incr(self, key: str, ttl: int) -> int:
        with self.lock:
            items = self._load()
            item = items.get(key)
            if item is None or (item.get("exp") and item["exp"] < time.time()):
                item = {"v": 0, "exp": time.time() + ttl}
            item["v"] += 1
            items[key] = item
            self._save(items)
            return item["v"]


class UpstashStore:
    """Upstash Redis over its REST API (Vercel Marketplace, free tier). Values are JSON strings."""

    def __init__(self, url: str, token: str, timeout: float = 4.0):
        self.url, self.token, self.timeout = url.rstrip("/"), token, timeout

    def _call(self, *command):
        body = json.dumps([str(c) for c in command]).encode()
        request = urllib.request.Request(self.url, data=body, method="POST",
                                         headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            answer = json.loads(response.read())
        if "error" in answer:
            raise RuntimeError(answer["error"])
        return answer.get("result")

    def get(self, key: str):
        raw = self._call("GET", key)
        return json.loads(raw) if raw is not None else None

    def set(self, key: str, value, ttl: int | None = None) -> None:
        raw = json.dumps(value, ensure_ascii=False)
        self._call("SET", key, raw, "EX", ttl) if ttl else self._call("SET", key, raw)

    def delete(self, key: str) -> None:
        self._call("DEL", key)

    def incr(self, key: str, ttl: int) -> int:
        value = int(self._call("INCR", key))
        if value == 1:
            self._call("EXPIRE", key, ttl)
        return value


def store_from_env(env=os.environ, local: Path | None = None):
    """Upstash on Vercel (either env-var naming of the integration), the local JSON file otherwise, None if neither."""
    url = env.get("UPSTASH_REDIS_REST_URL") or env.get("KV_REST_API_URL")
    token = env.get("UPSTASH_REDIS_REST_TOKEN") or env.get("KV_REST_API_TOKEN")
    if url and token:
        return UpstashStore(url, token)
    return FileStore(local) if local else None


# ---------------------------------------------------------------- drafts, publishing, versions
class Conflict(Exception):
    """Somebody saved in between: reload and try again."""


class Content:
    def __init__(self, store, slug: str):
        self.store, self.slug = store, slug

    def _key(self, name: str) -> str:
        return f"{self.slug}:{name}"

    def published(self) -> dict:
        return self.store.get(self._key("published")) or {"rev": 0, "fields": {}}

    def draft(self) -> dict | None:
        return self.store.get(self._key("draft"))

    def working(self) -> dict:
        """The draft if there is one, else a copy of what is published."""
        draft = self.draft()
        return draft if draft is not None else dict(self.published(), base=self.published()["rev"])

    def changed(self) -> list[str]:
        draft, pub = self.draft(), self.published()["fields"]
        if draft is None:
            return []
        keys = set(draft["fields"]) | set(pub)
        return sorted(k for k in keys if draft["fields"].get(k) != pub.get(k))

    def save_draft(self, rev: int, changes: dict, data: dict, by: str, owner: bool = False) -> dict:
        work = self.working()
        if rev != work["rev"]:
            raise Conflict()
        fields = dict(work["fields"])
        for key, value in changes.items():
            if key in OWNER_ONLY:
                if not owner:
                    raise Invalid("Bu faqat sayt egasi uchun")
                fields[key] = bool(value)
                continue
            fields[key] = clean(key, value, data)
        draft = {"rev": work["rev"] + 1, "base": work.get("base", self.published()["rev"]), "fields": fields,
                 "at": int(time.time()), "by": by}
        self.store.set(self._key("draft"), draft)
        return draft

    def publish(self, rev: int, by: str) -> dict:
        draft = self.draft()
        if draft is None:
            raise Invalid("Chiqarish uchun oʻzgarish yoʻq")
        if rev != draft["rev"]:
            raise Conflict()
        old = self.published()
        versions = self.store.get(self._key("versions")) or []
        if old.get("fields") or old.get("rev"):
            versions = ([old] + versions)[:MAX_VERSIONS]
        new = {"rev": draft["rev"] + 1, "fields": draft["fields"], "at": int(time.time()), "by": by}
        self.store.set(self._key("versions"), versions)
        self.store.set(self._key("published"), new)
        self.store.delete(self._key("draft"))
        return new

    def discard(self) -> None:
        self.store.delete(self._key("draft"))

    def versions(self) -> list[dict]:
        return [{"rev": v["rev"], "at": v.get("at"), "by": v.get("by"), "keys": sorted(v["fields"])}
                for v in self.store.get(self._key("versions")) or []]

    def restore(self, rev: int, by: str) -> dict:
        """An older version becomes the draft (publish it to show it)."""
        for v in self.store.get(self._key("versions")) or []:
            if v["rev"] == rev:
                work = self.working()
                draft = {"rev": work["rev"] + 1, "base": self.published()["rev"], "fields": v["fields"],
                         "at": int(time.time()), "by": by}
                self.store.set(self._key("draft"), draft)
                return draft
        raise Invalid("Bunday versiya yoʻq")


# ---------------------------------------------------------------- pictures (owner, 2026-11-14: "Jaxa puts his own photo")
# Shrunk in the browser (800 px, WebP or JPEG, no EXIF / GPS: a canvas re-encode drops them), kept in the same store
# as base64 under <slug>:img:<hash>, served by the app at /foto/<hash>.<ext> with a one-year immutable cache.
MAX_IMAGE = 600 * 1024
IMAGE_TYPES = {"image/webp": "webp", "image/jpeg": "jpg"}


def image_kind(raw: bytes) -> str | None:
    """The real type by the first bytes (never trust the header alone)."""
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    if raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    return None


def save_image(store, slug: str, raw: bytes) -> str:
    import base64
    import hashlib
    if not raw or len(raw) > MAX_IMAGE:
        raise Invalid("Rasm juda katta (600 KB gacha)")
    kind = image_kind(raw)
    if kind not in IMAGE_TYPES:
        raise Invalid("Faqat rasm (WebP yoki JPEG)")
    digest = hashlib.sha1(raw).hexdigest()[:16]
    store.set(f"{slug}:img:{digest}", {"type": kind, "data": base64.b64encode(raw).decode()})
    return f"foto/{digest}.{IMAGE_TYPES[kind]}"


def load_image(store, slug: str, name: str) -> tuple[str, bytes] | None:
    import base64
    import re as _re
    m = _re.fullmatch(r"([0-9a-f]{16})\.(webp|jpg)", name or "")
    if not m or store is None:
        return None
    item = store.get(f"{slug}:img:{m.group(1)}")
    if not item:
        return None
    return item["type"], base64.b64decode(item["data"])

