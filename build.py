"""Build a master's static website from his data file.

    python build.py jaxabarber          -> dist/jaxabarber/ (index.html = uz, qq/index.html, ru/index.html, static/, kadrlar/)
    python build.py jaxabarber --editor -> the same with the hidden editor: pages are rendered by a Vercel Python
                                           function (api/sayt.py + api/_sayt/) from data.json + the editor's overrides
    python build.py --all               -> every folder in ustalar/ that has a data.json

Input  ustalar/<slug>/data.json   the master's public data (made by the bot: nawbet_bot/scripts/export_site_data.py,
                                   or written by hand for a demo with "sample": true)
       ustalar/<slug>/kadrlar/    the hero image sequence {s,m,d}/NNN.{avif,webp} (tools/video_to_frames.py)
       ustalar/<slug>/rasmlar/    optional photos: portrait.jpg, avatar.jpg, works/*.jpg (paths are listed in data.json)
       templates/usta.html, static/, i18n/{uz,ru,qq}.json
Output dist/<slug>/               plain files for any static host (Vercel: `npx vercel deploy --prod --yes` inside it)

Without --editor the page never talks to a server: booking buttons are Telegram links to the bot. With --editor the
master can change his own site (sayt_app.py, content.py, auth.py); static/, kadrlar/ and rasmlar/ stay static files.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote_plus

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

import alifbo

ROOT = Path(__file__).resolve().parent
LANGS = (("qq", "Qaraqalpaqsha", "QQ", "kaa", "qq/"), ("uz", "Oʻzbekcha", "UZ", "uz", ""), ("ru", "Русский", "RU", "ru", "ru/"))
NARROW = "\u202f"  # narrow no-break space: "60 000" never wraps
NBSP = "\u00a0"    # no-break space: a price never wraps before its currency


def load_texts() -> dict[str, dict]:
    return {code: json.loads((ROOT / "i18n" / f"{code}.json").read_text(encoding="utf-8")) for code, *_ in LANGS}


def translator(texts: dict, lang: str):
    """UI text in the page language (missing -> Uzbek). Uzbek text gets its letters from alifbo.uz (before the values
    go in, so a master's name is never respelled)."""
    def t(key: str, **kw) -> str:
        own = key in texts[lang]
        text = texts[lang].get(key, texts["uz"].get(key, key))
        if lang == "uz" or not own:
            text = alifbo.uz(text)
        return alifbo.typo(text.format(**kw) if kw else text)
    return t


def localizer(lang: str):
    """A master's own text: a plain string (Uzbek, as the bot exports it) or {"uz": ..., "qq": ..., "ru": ...}.
    The page language wins, then Uzbek; Uzbek text gets the site's Uzbek letters."""
    def loc(value, *, respell: bool = True):
        if isinstance(value, dict):
            text = value.get(lang) or ""
            if text:
                return alifbo.uz(text) if lang == "uz" and respell else text
            value = value.get("uz") or next((v for v in value.values() if v), None)
        if not value:
            return value
        return alifbo.uz(value) if respell else value
    return loc


def money(amount: int, t) -> str:
    return f"{amount:,}".replace(",", NARROW) + NBSP + t("currency")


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


def json_ld(data: dict, book: str, loc) -> str | None:
    """Search engines only see real data: a sample page has none. Texts in the page language."""
    if data.get("sample"):
        return None
    ld = {"@context": "https://schema.org", "@type": "HairSalon", "name": loc(data["name"], respell=False),
          "url": data.get("url") or book,
          "potentialAction": {"@type": "ReserveAction", "target": book}}
    if data.get("phone"):
        ld["telephone"] = data["phone"]
    if data.get("address"):
        ld["address"] = {"@type": "PostalAddress", "streetAddress": loc(data["address"]), "addressCountry": "UZ"}
    if data.get("rating") is not None and data.get("rating_count"):
        ld["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": round(data["rating"], 1),
                                 "reviewCount": data["rating_count"]}
    if data.get("services"):
        ld["makesOffer"] = [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": loc(s["name"])},
                             "price": s["price"], "priceCurrency": "UZS"} for s in data["services"]]
    profiles = [s["url"] for s in socials(data) if s["external"]]
    if profiles:
        ld["sameAs"] = profiles
    return json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


# Round icons of the master's profiles in the final section (owner, 2026-11-14). Fixed markup, never user data.
ICONS = {
    "instagram": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
                 '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/>'
                 '<circle cx="17.4" cy="6.6" r="1.1" fill="currentColor" stroke="none"/></svg>',
    "telegram": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" '
                'aria-hidden="true"><path d="M21.5 3.5 2.5 10.8l6.6 2.3 2.3 7.4 3.6-4.6 4.9 3.6Z"/>'
                '<path d="m9.1 13.1 9-7.6"/></svg>',
    "youtube": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
               '<rect x="2.5" y="5.5" width="19" height="13" rx="4"/>'
               '<path d="m10 9.2 5 2.8-5 2.8Z" fill="currentColor" stroke="none"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><path d="M5 4h3.5l1.7 4.3-2.2 1.4a11 11 0 0 0 6.3 6.3l1.4-2.2 '
             '4.3 1.7V19a1.5 1.5 0 0 1-1.6 1.5A16.5 16.5 0 0 1 3.5 5.6 1.5 1.5 0 0 1 5 4Z"/></svg>',
}


def socials(data: dict, call_label: str = "Telefon") -> list[dict]:
    """Only the profiles the master has: Instagram, Telegram (his own account, not the booking bot), YouTube, phone."""
    out = []
    if data.get("instagram"):
        out.append({"kind": "instagram", "label": "Instagram", "url": f"https://instagram.com/{data['instagram']}", "external": True})
    if data.get("telegram"):
        out.append({"kind": "telegram", "label": "Telegram", "url": f"https://t.me/{data['telegram']}", "external": True})
    if data.get("youtube"):
        out.append({"kind": "youtube", "label": "YouTube", "url": data["youtube"], "external": True})
    if data.get("phone"):
        out.append({"kind": "phone", "label": call_label, "url": f"tel:{data['phone']}", "external": False})
    for item in out:
        item["icon"] = Markup(ICONS[item["kind"]])
    return out


def photo(path: str | None) -> dict | None:
    return {"small": "/" + path, "large": "/" + path} if path else None


def context(data: dict, texts: dict, lang: str, frames: int, assets: str) -> dict:
    t, loc = translator(texts, lang), localizer(lang)
    book = bot_link(data)
    name = loc(data["name"], respell=False)  # a brand / a person's name: never respelled
    services = [SimpleNamespace(id=s.get("id"), name=loc(s["name"]), duration_min=s["minutes"], price=s["price"],
                                description=loc(s.get("description")), category=loc(s.get("category")),
                                varies=s.get("varies", False))
                for s in data.get("services", [])]
    groups: dict = {}
    for s in services:
        groups.setdefault(s.category or None, []).append(s)
    rest = groups.pop(None, None)
    grouped = list(groups.items()) + ([(None, rest)] if rest else [])
    names = [alifbo.uz(d) if lang == "uz" else d for d in texts[lang]["_weekdays"]]
    hours = {h["day"]: h for h in data.get("hours", [])}
    week = []
    if any(h.get("open") for h in hours.values()):
        for day in range(7):
            h = hours.get(day) or {}
            week.append({"day": names[day], "today": False, "off": not h.get("open"),
                         "value": f"{h['open']}–{h['close']}" if h.get("open") else t("day_off")})
    gallery = [{"small": "/" + g, "large": "/" + g} for g in data.get("gallery", [])]
    # a review is the client's own words: never translated. A plain string is Uzbek (as the bot exports it), so on the
    # qq / ru pages it is marked with lang="uz" and a small "in Uzbek" note instead of pretending to be a translation.
    reviews = [SimpleNamespace(name=r["name"], rating=r["rating"], text=loc(r["text"]), reply=loc(r.get("reply")),
                               text_lang="uz" if isinstance(r["text"], str) and lang != "uz" else None,
                               sample=r.get("sample", data.get("sample", False))) for r in data.get("reviews", [])]
    page = SimpleNamespace(name=name, slug=data["slug"], services=services, reviews=reviews,
                           rating=data.get("rating"), rating_count=data.get("rating_count") or 0,
                           instagram=data.get("instagram"), phone=data.get("phone"), address=loc(data.get("address")),
                           description=loc(data.get("description")))
    lat, lon = data.get("lat"), data.get("lon")
    nav = None
    if lat is not None and lon is not None:
        nav = {"widget": f"https://yandex.uz/map-widget/v1/?ll={lon:.6f},{lat:.6f}&z=16&pt={lon:.6f},{lat:.6f},pm2rdm",
               "yandex": f"https://yandex.uz/maps/?rtext=~{lat:.6f},{lon:.6f}&rtt=auto"}
    about = None
    if data.get("bio") or data.get("photo"):
        about = {"name": loc(data.get("master"), respell=False) or name.split(" ")[0], "title": loc(data.get("title")),
                 "bio": loc(data.get("bio")),
                 "years": data.get("experience_years"), "photo": photo(data.get("photo"))}
    cheapest = min((s.price for s in services), default=0)
    url = (data.get("url") or "").rstrip("/")
    place = loc(data.get("city")) or loc(data.get("address"))
    kicker = loc(data.get("title")) or t("web_kicker")
    return {
        "title": f"{name}: {kicker}" + (f", {place}" if place else ""),
        "og_locale": {"uz": "uz_UZ", "qq": "kaa_UZ", "ru": "ru_RU"}[lang],
        "longest": max((s.duration_min for s in services), default=1) or 1,
        "lang": lang, "t": t, "caps": lambda text: alifbo.caps(text, lang), "page": page, "assets": assets, "frames": frames, "frames_base": "/kadrlar",
        "html_lang": next(tag for code, _, _, tag, _ in LANGS if code == lang),
        "langs": [{"code": c, "name": alifbo.uz(n) if c == "uz" else n, "short": s, "tag": tag, "url": "/" + folder,
                   "active": c == lang}
                  for c, n, s, tag, folder in LANGS],
        "canonical": url + "/" + next(folder for c, *_, folder in LANGS if c == lang) if url else None,
        "description": (loc(data.get("description")) or t("web_meta_desc", name=name))[:160],
        "og_image": url + "/og.png" if url and (ROOT / "ustalar" / data["slug"] / "og.png").exists() else None, "json_ld": json_ld(data, book, loc), "noindex": bool(data.get("sample")),
        "district": loc(data.get("city")), "kicker": kicker,
        "name_len": max(4, min(18, max((len(w) for w in name.split()), default=4))),
        "book_url": book, "tg": lambda service_id=None: bot_link(data, service_id=service_id),
        "price": lambda amount: money(amount, t), "groups": grouped, "week": week, "gallery": gallery,
        "works": gallery[:4], "facts": facts(data, t), "rules": rules(data, t), "about": about,
        "avatar": photo(data.get("avatar") or data.get("photo")), "initial": (name.strip()[:1] or "•").upper(),
        "from_price": t("web_m_from_price", price=money(cheapest, t)) if cheapest else None,
        "nav": nav,
        "map_url": f"https://yandex.uz/maps/?text={quote_plus(loc(data['address'], respell=False))}" if data.get("address") else None,
        "instagram_url": f"https://instagram.com/{data['instagram']}" if data.get("instagram") else None,
        "socials": socials(data, t("web_call_short")),
    }


def environment() -> Environment:
    return Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))


EDITOR_FILES = ("build.py", "alifbo.py", "content.py", "auth.py", "sayt_app.py")
VERCEL_ENTRY = '''"""Vercel Python function: the master's pages and the hidden editor (sayt_app.py). Made by build.py --editor."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "_sayt"
sys.path.insert(0, str(HERE))

from sayt_app import make_app  # noqa: E402

app = make_app(HERE / "data.json", json.loads((HERE / "site.json").read_text(encoding="utf-8")))
'''


def bundle(slug: str, out: Path, frames: int, assets: str) -> None:
    """The function and everything it reads, inside api/ (files under _sayt/ are not functions on Vercel)."""
    target = out / "api" / "_sayt"
    target.mkdir(parents=True)
    for name in EDITOR_FILES:
        shutil.copy2(ROOT / name, target / name)
    shutil.copytree(ROOT / "templates", target / "templates")
    shutil.copytree(ROOT / "i18n", target / "i18n")
    shutil.copy2(ROOT / "ustalar" / slug / "data.json", target / "data.json")
    (target / "site.json").write_text(json.dumps({"slug": slug, "frames": frames, "assets": assets}), encoding="utf-8")
    (out / "api" / "sayt.py").write_text(VERCEL_ENTRY, encoding="utf-8")
    (out / "requirements.txt").write_text("Jinja2==3.1.6\n", encoding="utf-8")


FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="30" fill="#e5243b"/>'
           '<text x="32" y="44" text-anchor="middle" font-family="Arial,sans-serif" font-weight="800" font-size="34" '
           'fill="#fff">{initial}</text></svg>')


def site_files(data: dict, out: Path, assets: str) -> None:
    """Files around the pages: a designed 404 (uz, with links to every language), robots.txt, a sitemap with hreflang
    alternates (real pages only: a sample page is noindex), the favicon (the round initial of the top bar) and og.png."""
    texts = load_texts()
    ctx = context(data, texts, "uz", 0, assets)
    page = environment().get_template("404.html").render(**ctx)
    (out / "404.html").write_text(page, encoding="utf-8")
    (out / "favicon.svg").write_text(FAVICON.format(initial=ctx["initial"]), encoding="utf-8")
    url = (data.get("url") or "").rstrip("/")
    robots = "User-agent: *\nAllow: /\n"
    if url and not data.get("sample"):
        robots += f"\nSitemap: {url}/sitemap.xml\n"
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{tag}" href="{url}/{folder}"/>'
                        for _c, _n, _s, tag, folder in LANGS)
        entries = "".join(f"<url><loc>{url}/{folder}</loc>{links}</url>" for *_r, folder in LANGS)
        (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/'
                                         'schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
                                         f"{entries}</urlset>\n", encoding="utf-8")
    (out / "robots.txt").write_text(robots, encoding="utf-8")
    og = ROOT / "ustalar" / data["slug"] / "og.png"
    if og.exists():
        shutil.copy2(og, out / "og.png")


def build(slug: str, dist: Path | None = None, editor: bool = False) -> Path:
    src = ROOT / "ustalar" / slug
    data = json.loads((src / "data.json").read_text(encoding="utf-8"))
    out = (dist or ROOT / "dist") / slug
    out.mkdir(parents=True, exist_ok=True)
    for generated in ("index.html", "qq", "ru", "static", "kadrlar", "rasmlar", "vercel.json", "api",
                      "requirements.txt", "404.html", "robots.txt", "sitemap.xml", "favicon.svg", "og.png"):  # keep .vercel/ (the link)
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
    for path in sorted((ROOT / "static").glob("*")):
        digest.update(path.read_bytes())
    # every frame counts by name and size (reading 14 MB on each build was slow): a remade set gets a new ?v= at once
    for path in sorted((out / "kadrlar").rglob("*.*")):
        digest.update(f"{path.relative_to(out).as_posix()}:{path.stat().st_size};".encode())
    assets = digest.hexdigest()[:10]
    headers = [{"key": "X-Content-Type-Options", "value": "nosniff"}]
    if data.get("sample"):
        headers.append({"key": "X-Robots-Tag", "value": "noindex, nofollow"})
    config = {
        "cleanUrls": True,
        "headers": [{"source": "/(.*)", "headers": headers},
                    {"source": "/(static|kadrlar)/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=86400"}]}],
    }
    if editor:  # pages come from the function (the sample flag and noindex follow the editor's data there)
        bundle(slug, out, frames, assets)
        config["headers"][0]["headers"] = [h for h in headers if h["key"] != "X-Robots-Tag"]
        config["functions"] = {"api/sayt.py": {"includeFiles": "api/_sayt/**", "maxDuration": 10}}
        config["regions"] = ["fra1"]  # Frankfurt: the nearest to Uzbekistan, next to the Upstash store (fra1)
        page = "/api/sayt?lang="
        config["rewrites"] = [{"source": src_path, "destination": page + lang} for src_path, lang in
                              (("/", "uz"), ("/qq", "qq"), ("/qq/", "qq"), ("/ru", "ru"), ("/ru/", "ru"))]
        config["rewrites"].append({"source": "/api/editor/:op", "destination": "/api/sayt?op=:op"})
        config["rewrites"].append({"source": "/foto/:name", "destination": "/api/sayt?foto=:name"})
    else:
        template = environment().get_template("usta.html")
        texts = load_texts()
        for code, *_rest, folder in LANGS:
            target = out / folder / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(template.render(**context(data, texts, code, frames, assets)), encoding="utf-8")
    site_files(data, out, assets)
    (out / "vercel.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    return out


def main() -> None:
    args = sys.argv[1:]
    editor = "--editor" in args
    args = [a for a in args if a != "--editor"]
    if not args:
        raise SystemExit(__doc__)
    slugs = sorted(p.name for p in (ROOT / "ustalar").iterdir() if (p / "data.json").exists()) if args == ["--all"] else args
    for slug in slugs:
        out = build(slug, editor=editor)
        size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file() and ".vercel" not in p.parts)
        print(f"{slug}: {out} ({size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
