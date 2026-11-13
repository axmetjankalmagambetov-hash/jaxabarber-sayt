"""Build a master's static website from his data file.

    python build.py jaxabarber          -> dist/jaxabarber/ (index.html = uz, qq/index.html, ru/index.html, static/, kadrlar/)
    python build.py --all               -> every folder in ustalar/ that has a data.json

Input  ustalar/<slug>/data.json   the master's public data (made by the bot: navbat-bot/scripts/export_site_data.py,
                                   or written by hand for a demo with "sample": true)
       ustalar/<slug>/kadrlar/    the hero image sequence {s,m,d}/NNN.{avif,webp} (tools/video_to_frames.py)
       ustalar/<slug>/rasmlar/    optional photos: portrait.jpg, avatar.jpg, works/*.jpg (paths are listed in data.json)
       templates/usta.html, static/, i18n/{uz,ru,qq}.json
Output dist/<slug>/               plain files for any static host (Vercel: `npx vercel deploy --prod --yes` inside it)

The page never talks to a database or a server: booking buttons are Telegram links to the bot.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote_plus

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent
LANGS = (("qq", "Qaraqalpaqsha", "QQ", "kaa", "qq/"), ("uz", "Oʻzbekcha", "UZ", "uz", ""), ("ru", "Русский", "RU", "ru", "ru/"))
NARROW = " "  # narrow no-break space: "60 000" never wraps


def load_texts() -> dict[str, dict]:
    return {code: json.loads((ROOT / "i18n" / f"{code}.json").read_text(encoding="utf-8")) for code, *_ in LANGS}


def translator(texts: dict, lang: str):
    def t(key: str, **kw) -> str:
        text = texts[lang].get(key, texts["uz"].get(key, key))
        return text.format(**kw) if kw else text
    return t


def money(amount: int, t) -> str:
    return f"{amount:,}".replace(",", NARROW) + " " + t("currency")


def bot_link(data: dict, *, service_id: int | None = None) -> str:
    """The bot's own deep link once the master is in the bot (`start` = his start parameter, e.g. "s_jaxa-barber");
    before that, the bot itself."""
    base = f"https://t.me/{data['bot']}"
    start = data.get("start")
    if not start:
        return base
    return f"{base}?start={start}" + (f"_v{int(service_id)}" if service_id else "") + "_w"


def facts(data: dict, t) -> list[dict]:
    """One clean band of big numbers, ONLY from real data. Fewer than two -> no band."""
    out = []
    years = data.get("experience_years") or 0
    if years > 0:
        out.append({"value": str(years), "show": str(years), "suffix": "+", "label": t("web_m_fact_exp")})
    if data.get("rating") is not None and data.get("rating_count"):
        out.append({"value": f"{data['rating']:.1f}", "show": f"{data['rating']:.1f}", "suffix": "★",
                    "label": t("web_m_rating", count=data["rating_count"])})
    visits = data.get("visits") or 0
    if visits >= 10:
        out.append({"value": str(visits), "show": f"{visits:,}".replace(",", NARROW), "suffix": "",
                    "label": t("web_m_fact_visits")})
    return out if len(out) >= 2 else []


def rules(data: dict, t) -> list[tuple[str, str]]:
    r = data.get("rules") or {}
    out = []
    if r.get("cancel_before_hours") is not None:
        out.append((t("web_m_q_cancel"), t("web_m_a_cancel", hours=r["cancel_before_hours"])))
    if (r.get("max_reschedules") or 0) > 0:
        out.append((t("web_m_q_move"), t("web_m_a_move", count=r["max_reschedules"])))
    if r.get("deposit"):
        out.append((t("web_m_q_deposit"), t("web_m_a_deposit")))
    out.append((t("web_m_q_remind"), t("web_m_a_remind")))
    out.append((t("web_m_q_late"), t("web_m_a_late")))
    return out


def json_ld(data: dict, book: str) -> str | None:
    """Search engines only see real data: a sample page has none."""
    if data.get("sample"):
        return None
    ld = {"@context": "https://schema.org", "@type": "HairSalon", "name": data["name"], "url": data.get("url") or book,
          "potentialAction": {"@type": "ReserveAction", "target": book}}
    if data.get("phone"):
        ld["telephone"] = data["phone"]
    if data.get("address"):
        ld["address"] = {"@type": "PostalAddress", "streetAddress": data["address"], "addressCountry": "UZ"}
    if data.get("rating") is not None and data.get("rating_count"):
        ld["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": round(data["rating"], 1),
                                 "reviewCount": data["rating_count"]}
    if data.get("services"):
        ld["makesOffer"] = [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"]},
                             "price": s["price"], "priceCurrency": "UZS"} for s in data["services"]]
    return json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


def photo(path: str | None) -> dict | None:
    return {"small": "/" + path, "large": "/" + path} if path else None


def context(data: dict, texts: dict, lang: str, frames: int, assets: str) -> dict:
    t = translator(texts, lang)
    book = bot_link(data)
    services = [SimpleNamespace(id=s.get("id"), name=s["name"], duration_min=s["minutes"], price=s["price"],
                                description=s.get("description"), category=s.get("category"), varies=s.get("varies", False))
                for s in data.get("services", [])]
    groups: dict = {}
    for s in services:
        groups.setdefault(s.category or None, []).append(s)
    rest = groups.pop(None, None)
    grouped = list(groups.items()) + ([(None, rest)] if rest else [])
    names, hours = texts[lang]["_weekdays"], {h["day"]: h for h in data.get("hours", [])}
    week = []
    if any(h.get("open") for h in hours.values()):
        for day in range(7):
            h = hours.get(day) or {}
            week.append({"day": names[day], "today": False, "off": not h.get("open"),
                         "value": f"{h['open']}–{h['close']}" if h.get("open") else t("day_off")})
    gallery = [{"small": "/" + g, "large": "/" + g} for g in data.get("gallery", [])]
    reviews = [SimpleNamespace(name=r["name"], rating=r["rating"], text=r["text"], reply=r.get("reply"),
                               sample=r.get("sample", data.get("sample", False))) for r in data.get("reviews", [])]
    page = SimpleNamespace(name=data["name"], slug=data["slug"], services=services, reviews=reviews,
                           rating=data.get("rating"), rating_count=data.get("rating_count") or 0,
                           instagram=data.get("instagram"), phone=data.get("phone"), address=data.get("address"),
                           description=data.get("description"))
    lat, lon = data.get("lat"), data.get("lon")
    nav = None
    if lat is not None and lon is not None:
        nav = {"widget": f"https://yandex.uz/map-widget/v1/?ll={lon:.6f},{lat:.6f}&z=16&pt={lon:.6f},{lat:.6f},pm2rdm",
               "yandex": f"https://yandex.uz/maps/?rtext=~{lat:.6f},{lon:.6f}&rtt=auto"}
    about = None
    if data.get("bio") or data.get("photo"):
        about = {"name": data.get("master") or data["name"].split(" ")[0], "title": data.get("title"), "bio": data.get("bio"),
                 "years": data.get("experience_years"), "photo": photo(data.get("photo"))}
    trust = []
    cancel = (data.get("rules") or {}).get("cancel_before_hours")
    if cancel is not None:
        trust.append(t("web_m_trust_cancel", hours=cancel))
    trust.append(t("web_m_trust_remind"))
    cheapest = min((s.price for s in services), default=0)
    url = (data.get("url") or "").rstrip("/")
    return {
        "lang": lang, "t": t, "page": page, "assets": assets, "frames": frames, "frames_base": "/kadrlar",
        "html_lang": next(tag for code, _, _, tag, _ in LANGS if code == lang),
        "langs": [{"code": c, "name": n, "short": s, "tag": tag, "url": "/" + folder, "active": c == lang}
                  for c, n, s, tag, folder in LANGS],
        "canonical": url + "/" + next(folder for c, *_, folder in LANGS if c == lang) if url else None,
        "description": (data.get("description") or t("web_meta_desc", name=data["name"]))[:160],
        "og_image": None, "json_ld": json_ld(data, book), "noindex": bool(data.get("sample")),
        "district": data.get("city"), "kicker": data.get("title") or t("web_kicker"),
        "name_len": max(4, min(18, max((len(w) for w in data["name"].split()), default=4))),
        "book_url": book, "tg": lambda service_id=None: bot_link(data, service_id=service_id),
        "price": lambda amount: money(amount, t), "groups": grouped, "week": week, "gallery": gallery,
        "works": gallery[:4], "facts": facts(data, t), "rules": rules(data, t), "about": about,
        "avatar": photo(data.get("avatar") or data.get("photo")), "initial": (data["name"].strip()[:1] or "•").upper(),
        "from_price": t("web_m_from_price", price=money(cheapest, t)) if cheapest else None,
        "trust": " · ".join(trust), "nav": nav,
        "map_url": f"https://yandex.uz/maps/?text={quote_plus(data['address'])}" if data.get("address") else None,
        "instagram_url": f"https://instagram.com/{data['instagram']}" if data.get("instagram") else None,
    }


def environment() -> Environment:
    return Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))


def build(slug: str, dist: Path | None = None) -> Path:
    src = ROOT / "ustalar" / slug
    data = json.loads((src / "data.json").read_text(encoding="utf-8"))
    out = (dist or ROOT / "dist") / slug
    out.mkdir(parents=True, exist_ok=True)
    for generated in ("index.html", "qq", "ru", "static", "kadrlar", "rasmlar", "vercel.json"):  # keep .vercel/ (the link)
        path = out / generated
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    shutil.copytree(ROOT / "static", out / "static")
    frames = 0
    if (src / "kadrlar").exists():
        shutil.copytree(src / "kadrlar", out / "kadrlar")
        frames = len(list((out / "kadrlar" / "s").glob("*.webp")))
    if (src / "rasmlar").exists():
        shutil.copytree(src / "rasmlar", out / "rasmlar")
    digest = hashlib.sha1()
    for path in sorted((ROOT / "static").glob("*")) + sorted((out / "kadrlar").glob("s/00*.webp")):
        digest.update(path.read_bytes())
    assets = digest.hexdigest()[:10]
    template = environment().get_template("usta.html")
    texts = load_texts()
    for code, *_rest, folder in LANGS:
        target = out / folder / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(template.render(**context(data, texts, code, frames, assets)), encoding="utf-8")
    headers = [{"key": "X-Content-Type-Options", "value": "nosniff"}]
    if data.get("sample"):
        headers.append({"key": "X-Robots-Tag", "value": "noindex, nofollow"})
    (out / "vercel.json").write_text(json.dumps({
        "cleanUrls": True,
        "headers": [{"source": "/(.*)", "headers": headers},
                    {"source": "/(static|kadrlar)/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=86400"}]}],
    }, indent=2), encoding="utf-8")
    return out


def main() -> None:
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    slugs = sorted(p.name for p in (ROOT / "ustalar").iterdir() if (p / "data.json").exists()) if args == ["--all"] else args
    for slug in slugs:
        out = build(slug)
        size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file() and ".vercel" not in p.parts)
        print(f"{slug}: {out} ({size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
