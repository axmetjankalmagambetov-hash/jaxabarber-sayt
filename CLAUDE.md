# CLAUDE.md — Navbat sayt (masters' personal websites)

Static showcase sites for Navbat masters (barbers etc.). Separated from the bot on 2026-11-13 at the owner's request
("make the bot and the site separate"). The bot lives in `../barbershop_nawbet_bot/nawbet_bot` (own git); this project shares
NO code with it. The only bridge is a master's `ustalar/<slug>/data.json`, which the bot can export
(`nawbet_bot/scripts/export_site_data.py <slug>`). Owner-facing docs are Uzbek (README.md); talk to the owner in short,
plain Uzbek (Latin).

## Build
- `build.py <slug>|--all` renders `templates/usta.html` with Jinja2 for qq / uz / ru into `dist/<slug>/` (`index.html` = uz,
  `qq/`, `ru/`), copies `static/` and `ustalar/<slug>/kadrlar` (+ `rasmlar/`), writes `vercel.json`. It keeps
  `dist/<slug>/.vercel/` (the Vercel project link). `preview.py [slug] [port]` builds and serves on :8010
  (`.claude/launch.json` "sayt" in the parent folder).
- `data.json` fields: slug, name, master (first name for "About"), sample, bot (bot username), start (the master's start
  parameter in the bot, e.g. `s_jaxa-barber`; null = plain bot link), url, title, city, experience_years, bio, photo,
  avatar (paths under the master folder, served from `/rasmlar/...`), instagram, phone, address, lat, lon, rating,
  rating_count, visits, rules {cancel_before_hours, max_reschedules, deposit}, services [{id, name, minutes, price,
  description?, category?, varies?}], hours [{day 0=Mon, open "HH:MM"|null, close}], reviews [{name, rating, text,
  reply, sample?}], gallery [paths].
- `"sample": true` -> `<meta robots noindex>`, X-Robots-Tag header, no JSON-LD, a "namuna / úlgi / пример" tag on every
  review. Facts band and rules come only from data (fewer than two facts -> no band).
- Static constraints: no click beacon, no "open now" status; `static/site.js` marks today's row in Tashkent time.
- Texts: `i18n/{uz,qq,ru}.json` (missing key -> Uzbek). Karakalpak is NOT reviewed by a native speaker.
  Master texts in data.json may be a string (Uzbek, as the bot exports) or `{"uz","qq","ru"}`.
- Letters (`alifbo.py`): Karakalpak 2016 Latin, capitals in markup via `caps()` (ı -> Í; no CSS uppercase); Uzbek
  texts kept in the current orthography with ʻ U+02BB / ʼ U+02BC and converted at build time to the 2026 alphabet
  (Ş Ç Ö Ğ; law in force 2027-04-22). `UZ_ALIFBO=1995` switches back. Onest lacks Ǵǵ: qq pages load them from Golos Text.
- Clipper: `static/clipper.js` draws in a Worker (OffscreenCanvas) from decoded ImageBitmaps; `motion.js` only posts
  scroll progress (no layout reads per frame, no filters / backdrop-filter while scrolling: they froze it). Frames are
  baked on the page black with feathered edges (`tools/video_to_frames.py`, parallel, ~1 min).
  Phones: a critically damped follow with a speed cap (no spring), no lean while scrolling, the 560 px `p` set decoded
  whole (`--sets p` remakes only it). `?fps=1` = numbers overlay; `?harakat=eski` = the old motion, until the owner picks.
- Phones: `static/touch.js` (ripple, vibration on booking, tilt only at rest). He picked the chip strip + big round
  avatar; the other variants are gone. Motion mode and frame set follow `pointer: coarse` (a phone held sideways is
  still a phone); layout follows the width.

## Hidden editor (P7 of `promptlar/JAXABARBER-TUZATISH-PROMPT.md`)
- 3 taps on the header logo (or `#tahrir`) -> login -> `?tahrir=1` draft page with `static/editor.js|css`.
- `content.py` = what may change (FIELDS registry; rating, visits, review texts never; bot fields locked when `start`
  is set), validation, merge into data.json, stores (FileStore / UpstashStore), drafts, publish, 20 versions.
  `auth.py` = scrypt hashes, signed HttpOnly session, 5 fails -> 15 min lock. `sayt_app.py` = one WSGI app for pages +
  `/api/editor/*`, used by `preview.py` (local store `ustalar/<slug>/overrides.local.json`, accounts in `.env.local`,
  both git-ignored) and by Vercel through `build.py <slug> --editor` (`api/sayt.py` + `api/_sayt/`, rewrites).
- Vercel env vars (names only): EDITOR_LOGIN, EDITOR_PASSWORD_HASH, SESSION_SECRET, OWNER_LOGIN, OWNER_PASSWORD_HASH,
  UPSTASH_REDIS_REST_URL/_TOKEN (or KV_REST_API_URL/_TOKEN). `tools/parol.py` makes hashes; the owner types passwords.
- LIVE since 2026-11-14: Upstash "jaxabarber-tahrir" (fra1, free, autoUpgrade off) connected to the project (KV_REST_*
  env vars); the owner set EDITOR_LOGIN / hash / SESSION_SECRET himself. Without --editor the build stays fully static.
- Owner-facing log (Uzbek): `HISOBOT.md` - append a section after every site change. Its first sections were moved here
  from the bot's report on 2026-11-13 (the bot's own log is `../barbershop_nawbet_bot/nawbet_bot/HISOBOT.md`).

## Live
- JaxaBarber demo: https://jaxabarber.vercel.app = `dist/jaxabarber` (Vercel CLI logged in to the owner's account,
  project "jaxabarber"). **Deploy only after the owner's explicit OK**: `python build.py jaxabarber --editor`, then
  `cd dist/jaxabarber && npx vercel deploy --prod --yes` (a build WITHOUT --editor would drop the editor from the live site).
- After the separation the build was diffed against the live pages: identical except the intended static changes.

## Owner rules (keep them)
- Show 2-3 variants before any visual change; never remove content he has seen without asking (sample data stays, tagged).
- Palette (owner-approved Obsidian Ice, 2026-12-13; source of truth: `web/obsidian-ice-design/DESIGN_HANDOFF.md`):
  night graphite #090C12 / #080B10, glass cards #121824 / #101621, ice blue #67C6F8, muted champagne #DEC08F; small
  accents only (badges, discounts, status): emerald #2DD47E, barber red #E84855, amber #F5A642. No hazy or dimmed
  background, no national ornaments. The old Fade "Palette A" (black + red, no brass/beige) is history, see below.
- No logo work (made separately). No Higgsfield spending (no subscription); no purchases or trials without his yes.
- No invented phone numbers. Last spec: `promptlar/JAXABARBER-FINAL-PROMPT.md` (implemented; its file paths are the OLD
  bot paths, see History). The two earlier specs are in git history.

## Tests
`.venv/Scripts/python -m pytest -q` (tests/test_build.py: languages, sample marking, booking links, escaping, empty
profile, facts/rules from data, prices per language, text coverage, frame budgets, no hidden content without JS, contrast).

## History (short; full notes are in git history)
- Folders renamed by the owner on 2026-11-13: `D:/Proyektler/Salon_ochret` -> `D:/Proyektler/Barbershop`, `navbat-sayt` ->
  `JaxaBarber_sayt` (this project, still for ALL masters), `salon_ochret-bot` -> `barbershop_nawbet_bot`.
- Old -> new paths (the site lived in the bot repo until 2026-11-13): `web/templates/salon_motion.html` ->
  `templates/usta.html`, `web/static/motion.*|pointer.js` -> `static/`, `web/static/motion/clipper` ->
  `ustalar/jaxabarber/kadrlar`, `web/i18n_qq.py` + the bot's web_m_* texts -> `i18n/*.json`,
  `scripts/video_to_frames.py|render_clipper_frames.py` -> `tools/`, `scripts/export_demo_site.py` -> `build.py`,
  `Salon_ochret/higgsfield/` -> `ustalar/jaxabarber/video/`, `Salon_ochret/JAXABARBER-*.md` -> `promptlar/`,
  `Salon_ochret/jaxabarber-sayt/` -> `dist/jaxabarber/`, site sections of `Salon_ochret/NAVBAT-V2-HISOBOT.md` -> `HISOBOT.md`.
- 2026-11-12..14, the "motion" page: a fixed canvas behind the whole page scrubs clipper frames by scroll (hero 0..1 with
  text beats), then runs them back and forth behind the content (drift, spring, idle rocking, pointer lean). 12 parts: nav
  + QQ/UZ/RU switch, hero, facts, about bento, services, how booking works, works + lightbox, reviews, rules, hours + Yandex
  map, final call, footer. The first palette (graphite + cream + brass) was REJECTED -> palette A (black + clipper red).
- Old Fade-site rule (NOT valid for Obsidian Ice since 2026-12-13): "Palette A: black #0a0a0b, red #e5243b / #ff5a6a,
  white. NO brass / brown / beige ... (The review "sample" tag still uses the old brass #c8a26a - change only with his OK.)"
- Frames are cut from a REAL 940 px video (the owner's one free Higgsfield "Genjutsu Lite" generation; source = our drawn
  draft + photos of the barber's red-and-gold clipper) by `tools/video_to_frames.py` (dev-only `imageio-ffmpeg`): nlmeans
  denoise -> Lanczos -> CAS sharpen -> s/m/d = 480/1080/1440 px, AVIF + WebP. `tools/render_clipper_frames.py` is the old
  Pillow draft (history; never write it into `kadrlar`). A new video needs a Higgsfield subscription he does not have.
- Taken from MotionSites designs (all 3 free prompt opens used): glass pill nav, liquid-glass card edge, blur-in headings,
  accent tick beside fact labels, loading percent. NOT taken: the serif-italic heading font, Cordex's wheel switcher.
- Jaxa is NOT registered in the bot yet: `start: null` -> booking buttons open the plain bot.
- **2026-12-13 (Owner-approved Obsidian Ice 2.0 + Option A Fade cleanup):**
  - Deleted old Fade frontend/assets (`DESIGN.md`, `templates/`, `static/`, `dist/jaxabarber/`, `ustalar/jaxabarber/kadrlar/`, old Higgsfield video/drafts, `tools/video_to_frames.py`, `tools/render_clipper_frames.py`, `tests/test_motion.py`). Python backend files (`build.py`, `content.py`, `auth.py`, `sayt_app.py`, `alifbo.py`) and `ustalar/jaxabarber/data.json` remain intact.
  - Active showcase & e-commerce site is `web/obsidian-ice-design/` (**Obsidian Ice** ONLY, no Mint/Warm Sand variants, no synthetic Three.js clipper, zero `backdrop-filter`, zero CSS `text-transform: uppercase`).
  - Background animation: photorealistic **Macro (Vertikal, v12)** (`web/obsidian-ice-design/js/macro-clipper.js` + `assets/macro-clipper/`, saved archive in `ustalar/jaxabarber/macro-vertikal/`). Strictly hidden (`opacity: 0`, 0% draw) on Section 1 (`#hero`) and starts smoothly from Section 2 (`#macro-sections` -> `#why-us` through `#delivery`).
  - Sections & features: Hero (clean for future owner updates), `#why-us` («Nima uchun biz?», 6 concrete advantages, zero reception drinks), `#masters` (clickable master cards -> `#master-modal` with portrait, schedule, specialties, interactive services & clickable work photos), `#works` («Bizning ishlar», 6 Obsidian WebP sample works tagged `ÚLGI`, style/master filters, Shoppable product tag, `#lightbox-modal`), `#shop` (Tier-1 CRO ONLY: Curated Bundles `-15%`, 1-row Hair/Beard Picker, 3-tier filter, inline card stepper, Toast, Cart Free-Delivery Bar `200 000`, Pickup/Delivery toggle, Smart Telegram Checkout), `#delivery`, Footer.
  - NEXT: launch plan (backend, admin, shop, bot login, Livops move, Click/Payme later) in
    `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` (2026-12-14); one stage at a time, each after the owner's yes.
  - Client APPROVED the project (2026-12-14). Stage order + one ready prompt per stage: `promptlar/JAXABARBER-BOSQICHLAR.md`
    and `promptlar/bosqichlar/00..10-*.md` (4-5 run in the bot repo; 9 = Livops; 10 = Click/Payme later). Next: stage 0.
  - Versions (owner's choice, 2026-12-14): `VERSION` file + local annotated tags `vX.Y.Z` (MAJOR.MINOR.PATCH). 0.x = still
    being built: live site = 0.1.0 (tag on `6bc60fd`); each site stage bumps MINOR (0.2.0 .. 0.8.0, table in
    `promptlar/JAXABARBER-BOSQICHLAR.md`), bot stages none, Livops launch for real customers = 1.0.0, Click/Payme = 1.1.0,
    fixes bump PATCH. Version goes into the `HISOBOT.md` heading.
  - Master Prompts saved in `promptlar/OBSIDIAN-ICE-MASTER-PROMPTS.md`. Deploy only after explicit owner OK.
  - LIVE since 2026-12-14: Vercel project Root Directory = `web/obsidian-ice-design`; a push to GitHub branch `v2-dizayn`
    (repo jaxabarber-sayt) deploys and goes live by itself. CLI `vercel deploy` inside that folder now FAILS (root dir
    is resolved twice); push instead. The old Python editor is no longer live.
