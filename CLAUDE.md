# CLAUDE.md — Navbat sayt (masters' personal websites)

Static showcase sites for Navbat masters (barbers etc.). Separated from the bot on 2026-11-13 at the owner's request
("make the bot and the site separate"). The bot lives in `../salon_ochret-bot/navbat-bot` (own git); this project shares
NO code with it. The only bridge is a master's `ustalar/<slug>/data.json`, which the bot can export
(`navbat-bot/scripts/export_site_data.py <slug>`). Owner-facing docs are Uzbek (README.md); talk to the owner in short,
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
- Owner-facing log (Uzbek): `HISOBOT.md` - append a section after every site change. Its first sections were moved here
  from the bot's report on 2026-11-13 (the bot's own log is `../salon_ochret-bot/navbat-bot/HISOBOT.md`).

## Live
- JaxaBarber demo: https://jaxabarber.vercel.app = `dist/jaxabarber` (Vercel CLI logged in to the owner's account,
  project "jaxabarber"). **Deploy only after the owner's explicit OK**: `cd dist/jaxabarber && npx vercel deploy --prod --yes`.
- After the separation the build was diffed against the live pages: identical except the intended static changes.

## Owner rules (keep them)
- Show 2-3 variants before any visual change; never remove content he has seen without asking (sample data stays, tagged).
- Palette A: black #0a0a0b, red #e5243b / #ff5a6a, white. NO brass / brown / beige, no hazy or dimmed background,
  no national ornaments. (The review "sample" tag still uses the old brass #c8a26a - change only with his OK.)
- No logo work (made separately). No Higgsfield spending (no subscription); no purchases or trials without his yes.
- No invented phone numbers. Specs: `promptlar/JAXABARBER-FINAL-PROMPT.md` (latest), `-SAYT-PROMPT.md`, `-V3.md`.

## Tests
`.venv/Scripts/python -m pytest -q` (tests/test_build.py: languages, sample marking, booking links, escaping, empty
profile, facts/rules from data, prices per language, text coverage, frame budgets, no hidden content without JS, contrast).

## History (copied from the bot repo's CLAUDE.md at the separation; file paths there are the OLD bot paths)
Old -> new: `web/templates/salon_motion.html` -> `templates/usta.html`, `web/static/motion.*|pointer.js` -> `static/`,
`web/static/motion/clipper` -> `ustalar/jaxabarber/kadrlar`, `web/i18n_qq.py` + `app/i18n.py` web_m_* -> `i18n/*.json`,
`scripts/video_to_frames.py|render_clipper_frames.py` -> `tools/`, `scripts/export_demo_site.py` -> `build.py`,
`D:/Proyektler/Salon_ochret/higgsfield/` -> `ustalar/jaxabarber/video/`, `JAXABARBER-*.md` -> `promptlar/`,
`jaxabarber-sayt/` -> `dist/jaxabarber/`, the website sections of `Salon_ochret/NAVBAT-V2-HISOBOT.md` -> `HISOBOT.md`
(the rest of that report -> the bot's `HISOBOT.md`, `NAVBAT-V2-REJA.md` -> the bot's `docs/V2-REJA.md`).

- Site, "motion" page (owner, 2026-11-12; he started the site work himself, before V2-12): `SITE_TEMPLATE=motion`
  (`WebSettings.site_template`, default "poster" so the old tests stay as they are; docker-compose sets motion) renders
  `web/templates/salon_motion.html` + `web/static/motion.css|js` for pro salons. Graphite #1d1e21 + cream #f3efe6 + ONE brass
  accent #c8a26a (his pick "A"); no national details. The hero is an image sequence scrubbed by scroll on a fixed canvas that
  stays behind the WHOLE page (his request): 0..1 over the 440vh hero with 4 text beats, then the frames run back and forth
  under cream content cards. Frames: `web/static/motion/clipper/{d,m}/000..119.webp`, a DRAFT drawn by
  `scripts/render_clipper_frames.py` (Pillow only: boxes, painter's algorithm) - replace the files with frames of a real video
  and nothing else changes. No JS / reduced motion / save-data = a normal static page (a test checks hiding rules live only
  under `.js`). `load_salon_page` now also loads the latest 6 reviews with a text (7 queries; first name only on the page).
  Preview without a DB: `python scripts/preview_site.py` -> http://localhost:8010/jaxabarber (demo data) and /bosh (empty).
  Higgsfield: the account is on the free plan (10 credits, image models need Basic, a 5 s video costs 35), the 3-day trial
  was NOT started (Ultra, then ~983 000 UZS/month); one free "Genjutsu Lite" generation exists (swaps an object in a source
  video). MotionSites free plan: 2 of 3 prompt opens left (opened: freight-scroll-hero; "obsidian" is premium, locked).
  Owner's fixes the same day: content cards are colourless glass, centred; behind the content the clipper moves to the
  middle and plays a separate seamless LOOP sequence (`db|mb/000..179.webp`, tumbles on three axes, opens two different
  ways; `data-loop`), not the hero frames again. The brass ring is drawn by motion.js, not baked into frames.
  2026-11-13: the frames are now cut from a REAL video (`scripts/video_to_frames.py`, needs dev-only `imageio-ffmpeg`): the
  owner ran his one free Higgsfield "Genjutsu Lite" generation with our drawn draft as the source video
  (`D:/Proyektler/Salon_ochret/higgsfield/mashinka-manba.mp4`) and photos of the barber's red-and-gold clipper; result
  `higgsfield/mashinka-higgsfield.mp4` (940x940, 5 s). No `db|mb` loop then (`data-loop="0"`): behind the content motion.js
  runs the hero frames back and forth and slowly turns / scales the picture (`drift`). The drawn draft now also follows that
  clipper (round red body, gold blade, lever, cap) and comes back with `render_clipper_frames.py`.
  2026-11-13, full structure (owner: "the site is not only a hero"): the motion page has 12 parts - top bar with anchors
  and a QQ/UZ/RU switcher, hero, facts (mirrored around the clipper on desktop; only real data, >= 2 or hidden), about the
  master, services, "how booking works", works + lightbox, reviews, rules (FAQ from cancel_before_hours / max_reschedules /
  deposit_mode), hours + Yandex map, final call, footer links. THREE site languages: `?lang=qq|uz|ru`; Karakalpak lives ONLY
  in `web/i18n_qq.py` (the bot stays uz + ru; `tr()` in web/main.py falls back to Uzbek; html lang "kaa"); the wording is
  not reviewed by a native speaker - the owner checks it. `load_salon_page` also returns visits / cancel_before_hours /
  max_reschedules / deposit (still 7 queries). The spec is `D:/Proyektler/Salon_ochret/JAXABARBER-SAYT-PROMPT.md`.
  NO logo work: the owner rejected my three drafts and will have the logo made separately.
  MotionSites: all 3 free prompt opens are used (freight-scroll-hero, cordex, digital-experiences). Taken from the last two:
  the floating glass pill for the desktop nav, the masked-gradient "liquid glass" card edge, blur-in headings, the accent
  tick beside fact labels, a loading percent label. NOT taken: the serif-italic heading font (a visual change the owner
  has not seen variants of) and Cordex's wheel-step product switcher.
- 2026-11-13: a static DEMO of the motion page is LIVE at https://jaxabarber.vercel.app (owner: "first I have to show Jaxa").
  Built by `scripts/export_demo_site.py OUT` (renders the real app without a DB for uz / qq / ru, rewrites language links to
  folders, booking links to the plain bot, removes JSON-LD and the click beacon, adds noindex + a "sample page" note) into
  `D:/Proyektler/Salon_ochret/jaxabarber-sayt` (outside the repo; linked to the Vercel project "jaxabarber" in the owner's
  personal account through the logged-in Vercel CLI). Deploy: `npx vercel deploy --prod --yes` in that folder. Only what Jaxa
  published himself is on it; NO invented reviews / rating / phone / address / hours. Jaxa is NOT registered in the bot yet
  (the DB has only Test Salon and Qayrat Barber), so booking buttons open the bot without a start parameter.
- 2026-11-14 (owner: "quality is low, mostly the clipper"; no Higgsfield subscription, so no new video): frames rebuilt
  from the same 940 px video by `scripts/video_to_frames.py` (ffmpeg nlmeans denoise -> Lanczos to 1440 -> CAS sharpen) into
  `clipper/{s,m,d}/NNN.{avif,webp}` (480 / 1080 / 1440 px). motion.js: AVIF probe, s for all frames first, then m or d by the
  DRAWN device size near the current frame, neighbour-frame blending, imageSmoothingQuality high, an under-damped spring,
  idle rocking, pointer lean; no loop sets any more (frames run back and forth). New `web/static/pointer.js` (fine pointers
  only, adds `.pointer`): [data-magnet], [data-tilt] + spotlight, nav pill, custom cursor. Template: header avatar + name,
  hero CTA + trust line, facts band (exp / rating / visits; price moved to the Services heading), About bento, numbered
  kickers, review avatars, outline wordmark. Demo export: no bottom bar; review sample tags kept.
  Spec: `D:/Proyektler/Salon_ochret/JAXABARBER-FINAL-PROMPT.md`.
