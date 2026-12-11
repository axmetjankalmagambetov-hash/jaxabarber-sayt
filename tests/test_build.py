"""The site builder: every master's page is plain files built from his data.json (no database, no server)."""
import copy
import json
import re
from pathlib import Path

import pytest

import build

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
JAXA = json.loads((ROOT / "ustalar" / "jaxabarber" / "data.json").read_text(encoding="utf-8"))
TEXTS = build.load_texts()


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Build jaxabarber into a temporary folder (the real dist/ with its .vercel link stays untouched)."""
    out = build.build("jaxabarber", dist=tmp_path_factory.mktemp("dist"))
    return {code: (out / folder / "index.html").read_text(encoding="utf-8") for code, *_r, folder in build.LANGS} | {"out": out}


def render(data: dict, lang: str = "uz") -> str:
    env = build.environment()
    return env.get_template("usta.html").render(**build.context(data, TEXTS, lang, frames=120, assets="test"))


def test_three_languages_are_three_folders(site):
    out = site["out"]
    assert (out / "index.html").exists() and (out / "qq" / "index.html").exists() and (out / "ru" / "index.html").exists()
    assert '<html lang="uz"' in site["uz"] and '<html lang="kaa"' in site["qq"] and '<html lang="ru"' in site["ru"]
    assert "Xizmatlar va narxlar" in site["uz"] and "Xızmetler hám bahalar" in site["qq"] and "Услуги и цены" in site["ru"]
    for html in (site["uz"], site["qq"], site["ru"]):  # every page links to all three
        assert 'href="/qq/"' in html and 'href="/ru/"' in html and 'href="/"' in html and 'hreflang="kaa"' in html
        assert html.count('class="langs__item') == 3


def test_static_files_and_frames_are_copied(site):
    out = site["out"]
    for name in ("motion.css", "motion.js", "clipper.js", "pointer.js", "touch.js", "site.js", "editor.js", "editor.css"):
        assert (out / "static" / name).exists(), name
    assert (out / "kadrlar" / "s" / "000.webp").exists() and (out / "kadrlar" / "d" / "119.avif").exists()
    assert 'data-frames="120"' in site["uz"] and 'data-base="/kadrlar"' in site["uz"]
    vercel = json.loads((out / "vercel.json").read_text(encoding="utf-8"))
    assert vercel["cleanUrls"] is True


def test_a_sample_page_is_marked_and_hidden_from_search(site):
    uz = site["uz"]
    assert '<meta name="robots" content="noindex, nofollow">' in uz
    assert "application/ld+json" not in uz  # no sample prices / rating for search engines
    assert uz.count('<em class="demo-tag">NAMUNA</em>') == 3 and site["qq"].count(">ÚLGI</em>") == 3
    vercel = json.loads((site["out"] / "vercel.json").read_text(encoding="utf-8"))
    assert {"key": "X-Robots-Tag", "value": "noindex, nofollow"} in vercel["headers"][0]["headers"]


def test_a_real_page_has_search_data_and_no_sample_marks():
    data = copy.deepcopy(JAXA) | {"sample": False, "start": "s_jaxabarber"}
    for review in data["reviews"]:
        review.pop("sample")
    html = render(data)
    assert "noindex" not in html and "demo-tag" not in html
    assert "application/ld+json" in html and "aggregateRating" in html and "HairSalon" in html


def test_booking_links_open_the_bot():
    html = render(JAXA)  # not in the bot yet: the plain bot link everywhere
    assert "https://t.me/salon_jaziliw_bot" in html and "?start=" not in html
    html = render(copy.deepcopy(JAXA) | {"start": "s_jaxabarber"})  # in the bot: his own deep links
    assert 'href="https://t.me/salon_jaziliw_bot?start=s_jaxabarber_w"' in html
    assert "start=s_jaxabarber_v1_w" in html  # every service has its own booking link


def test_the_page_never_counts_clicks_or_shows_a_frozen_today():
    """A static file has no server for the click beacon and cannot know which day it is."""
    html = render(JAXA)
    assert "data-slug" not in html and "/e/" not in html and "sendBeacon" not in (STATIC / "motion.js").read_text(encoding="utf-8")
    assert "is-today" not in html and 'data-today="BUGUN"' in html
    assert 'class="status' not in html


def test_text_is_escaped():
    data = copy.deepcopy(JAXA) | {"name": "Bek <Barber>"}
    data["reviews"][0]["text"] = "Zo'r <b>usta</b>"
    html = render(data)
    assert '<span class="name__solid"><span class="name__in">Bek &lt;Barber&gt;</span>' in html and "<Barber>" not in html
    assert "Zör &lt;b&gt;usta&lt;/b&gt;" in html


def test_empty_profile_is_still_a_complete_page():
    empty = {"slug": "bosh", "name": "Qayrat", "bot": "navbat_bot"}
    html = render(empty)
    assert "Qayrat" in html and 'id="how"' in html and 'id="rules"' in html
    for missing in ('id="facts"', 'id="about"', 'id="services"', 'id="works"', 'id="reviews"', 'id="place"', 'id="lb"',
                    "★", "<iframe", "noindex"):
        assert missing not in html, missing
    assert "Keyingi obrazingiz" in html and "Telegram orqali yoziliş" in html


def test_facts_and_rules_come_only_from_real_data():
    html = render(JAXA)
    assert 'data-count="10"' in html and 'data-count="1240"' in html and 'data-count="4.9"' in html
    assert "2 soat oldingaça" in html and "2 martagaça" in html and "Oldindan tölov" in html
    assert "<iframe" in html and "yandex" in html
    poor = {"slug": "x", "name": "X", "bot": "b", "visits": 3, "rules": {"max_reschedules": 0}}
    html = render(poor)
    assert 'id="facts"' not in html and "martagaça" not in html and "Oldindan tö" not in html and "Eslatma keladimi" in html


def test_prices_in_each_language():
    """Thousands with a narrow no-break space, the currency glued with a no-break space: a price never wraps."""
    n = build.NARROW
    assert f"60{n}000{build.NBSP}söm" in render(JAXA, "uz")
    assert f"60{n}000{build.NBSP}swm" in render(JAXA, "qq")
    assert f"60{n}000{build.NBSP}сум" in render(JAXA, "ru")


def test_every_language_has_every_text_with_the_same_placeholders():
    template = (ROOT / "templates" / "usta.html").read_text(encoding="utf-8")
    used = set(re.findall(r"""t\(["']([a-z0-9_]+)["']""", template)) | {"currency",
                                                                          "web_m_from_price", "day_off"}
    for code in ("uz", "qq", "ru"):
        missing = used - set(TEXTS[code])
        assert not missing, (code, missing)
        assert len(TEXTS[code]["_weekdays"]) == 7
        for key, text in TEXTS[code].items():
            if isinstance(text, str):
                assert set(re.findall(r"{(\w+)}", text)) == set(re.findall(r"{(\w+)}", TEXTS["uz"][key])), (code, key)


def test_frames_exist_in_three_sizes_and_two_formats_and_stay_light():
    """s (preview) loads for every visitor; m (phones) or d (large screens) follows. AVIF + WebP fallback."""
    budgets = {"s": 900_000, "m": 3_000_000, "d": 4_500_000, "p": 2_000_000}  # bytes per format per set
    counts = set()
    for name, limit in budgets.items():
        for fmt in ("avif", "webp"):
            files = sorted((ROOT / "ustalar" / "jaxabarber" / "kadrlar" / name).glob(f"*.{fmt}"))
            assert files and [f.name for f in files] == [f"{i:03d}.{fmt}" for i in range(len(files))], (name, fmt)
            assert sum(f.stat().st_size for f in files) < limit, (name, fmt)
            counts.add(len(files))
    assert len(counts) == 1  # every set has every frame


def test_content_is_never_hidden_without_javascript():
    """Hiding rules may only live under `.js` (added by motion.js): no JS / reduced motion = a normal page."""
    css = (STATIC / "motion.css").read_text(encoding="utf-8")
    for rule in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        selector, body = rule[0].strip(), rule[1]
        if selector in ("to", "from") or selector.endswith("%"):  # keyframe steps (an effect ends faded, content does not)
            continue
        if re.search(r"opacity\s*:\s*(0|var\(--o)", body) or "display: none" in body:
            hidden_by_default = (".js " not in selector and ".pointer " not in selector
                                 and selector.split()[-1] not in (
                                     ".scene__canvas", ".hint", ".fab", ".scene__pct",  # only for the scripted page
                                     ".lb[hidden]",                            # a closed dialog
                                     ".mtop__nav", ".mtop__name",              # responsive top bar
                                     "summary::-webkit-details-marker",
                                     ".bento::before",                         # decoration only: no edge stroke
                                     ".tile--photo::after",                    # no spotlight on the round photo
                                     ".mtop__nav::-webkit-scrollbar",          # the chip strip scrolls without a bar
                                     "a::after",                               # .mtop__nav a::after: no underline on a phone chip
                                     ".name__blade",                           # the red blade line: decoration, aria-hidden
                                     ".fab::before"))                          # the booking bar's breathing ring
            assert not hidden_by_default, selector
    js = (STATIC / "motion.js").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in js and "saveData" in js


def test_text_stays_readable_over_the_brightest_frame():
    """Every text colour on every surface keeps its contrast even with the clipper's brightest highlight right behind:
    the frames really contain pure white. Small text 4.5:1 on --glass; on --glass-lite (facts band, Instagram tile)
    small text is cream or muted (4.5:1) and the accent only appears large (3:1)."""
    css = (STATIC / "motion.css").read_text(encoding="utf-8")

    def rgb(name):
        value = re.search(rf"--{name}: (#[0-9a-f]{{6}}|rgba\(\d+, \d+, \d+, [.\d]+\))", css).group(1)
        if value.startswith("#"):
            return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)), 1.0
        *channels, alpha = re.findall(r"[.\d]+", value)
        return tuple(int(c) for c in channels), float(alpha)

    def luminance(color):
        channels = [v / 255 for v in color]
        linear = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    from PIL import Image  # the brightest pixel actually in the frames
    frames = (ROOT / "ustalar" / "jaxabarber" / "kadrlar" / "s").glob("*.webp")
    brightest = max(Image.open(f).convert("L").getextrema()[1] for f in frames)
    behind = (max(brightest, 250),) * 3
    texts = {"cream": rgb("cream")[0], "muted": rgb("muted")[0], "accent": (255, 90, 106)}
    for surface, needs in (("glass", {"cream": 4.5, "muted": 4.5, "accent": 4.5}),
                           ("glass-lite", {"cream": 4.5, "muted": 4.5, "accent": 3.0})):
        tint, alpha = rgb(surface)
        background = [(1 - alpha) * behind[i] + alpha * tint[i] for i in range(3)]
        for name, need in needs.items():
            ratio = (luminance(texts[name]) + 0.05) / (luminance(background) + 0.05)
            assert ratio >= need, (surface, name, round(ratio, 2))


def test_letters_and_languages_on_the_pages(site):
    """Karakalpak capitals by the 2016 alphabet; Uzbek in the 2026 letters; the master's data in each language."""
    qq, uz, ru = site["qq"], site["uz"], site["ru"]
    assert "HAQQÍNDA" in qq and "HAQQINDA" not in qq
    assert "Çorşanba" in uz and "Soç oliş" in uz and "ʻ" not in uz
    assert "Shash alıw" in qq and "jıldan artıq tájiriybe" in qq and "Стрижка" in ru and "Более 10 лет" in ru
    css = (STATIC / "motion.css").read_text(encoding="utf-8")
    assert "uppercase" not in css  # capitals are written in the markup (Karakalpak ı -> Í)


def test_a_plain_string_from_the_bot_still_works_in_every_language():
    data = copy.deepcopy(JAXA)
    data["bio"] = "Har bir mijozga alohida yondashuv."
    data["services"][0]["name"] = "Soch olish"
    for lang in ("uz", "qq", "ru"):
        html = render(data, lang)
        assert "Soç oliş" in html and "alohida yondaşuv" in html, lang


def test_owner_removed_the_cursor_the_trust_line_and_the_scroll_hint(site):
    js, css = (STATIC / "pointer.js").read_text(encoding="utf-8"), (STATIC / "motion.css").read_text(encoding="utf-8")
    assert "cur--ring" not in js and "cursor: none" not in css and ".cur" not in css
    for html in (site["uz"], site["qq"], site["ru"]):
        assert "data-book-word" not in html and 'class="trust' not in html and 'class="hint' not in html
    assert "Biypul biykar" not in site["qq"] and "tómenge" not in site["qq"]


def test_nothing_blurs_while_the_page_scrolls():
    """Filters on text and backdrop blurs over the live canvas froze the clipper (owner, 2026-11-13)."""
    css = (STATIC / "motion.css").read_text(encoding="utf-8")
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        assert "backdrop-filter" not in body, selector.strip()
        assert not re.search(r"(^|[;\s])filter\s*:", body), selector.strip()


def test_the_final_section_has_the_masters_profiles_and_no_footer_line():
    """Round icons that open his own profiles (owner, 2026-11-14); the "… · Navbat orqali" line is gone."""
    html = render(JAXA)
    assert 'href="https://instagram.com/jaxa_barber"' in html
    assert 'href="https://www.youtube.com/@jaxangirabdimuratov"' in html and 'aria-label="YouTube"' in html
    assert 'aria-label="Telegram"' not in html  # no own Telegram account in the data: no icon (the bot is elsewhere)
    assert "final__foot" not in html and "Navbat orqali" not in html and "Navbat arqalı" not in render(JAXA, "qq")
    html = render(copy.deepcopy(JAXA) | {"telegram": "jaxa_barber", "phone": "+998901234567"})
    assert 'href="https://t.me/jaxa_barber"' in html and 'href="tel:+998901234567"' in html
    assert 'class="social"' not in render({"slug": "bosh", "name": "Qayrat", "bot": "navbat_bot"})


def test_audit_fixes_2026_11_14():
    """The design audit: red pills readable, 44 px targets, last beat leaves before the clipper slides under it."""
    css = (STATIC / "motion.css").read_text(encoding="utf-8")
    note = re.search(r"\.h2__note \{[^}]*background: (#[0-9a-f]{6})", css)
    assert note, "the price / rating pill needs an opaque background"
    bg = tuple(int(note.group(1)[i:i + 2], 16) for i in (1, 3, 5))

    def luminance(color):
        linear = [v / 255 / 12.92 if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in color]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    assert (luminance((255, 90, 106)) + 0.05) / (luminance(bg) + 0.05) >= 4.5
    assert ".mtop__me {" in css and "min-height: 44px" in css.split(".mtop__me {")[1].split("}")[0]
    assert ".status" not in css
    assert 'data-to="1.05"' in (ROOT / "templates" / "usta.html").read_text(encoding="utf-8")


def test_about_keeps_a_photo_target_for_the_editor_without_a_photo():
    data = copy.deepcopy(JAXA)
    data.pop("photo", None)
    data["bio"] = data.get("bio") or "Soch olaman."
    html = render(data)
    assert 'about__photo--none' in html and 'data-edit="photo"' in html
    data["photo"] = "rasmlar/portrait.jpg"
    html = render(data)
    assert 'about__photo--none' not in html and html.count('data-edit="photo"') == 1
