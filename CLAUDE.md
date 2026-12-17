# CLAUDE.md — Jaxa Barber site (Obsidian Ice)

Showcase + online shop site of the Jaxa Barber salon (Nukus): masters, works, shop with a Telegram checkout. A static
site in `web/obsidian-ice-design/` (plain HTML + ES modules, no build step). The booking bot is a separate project
(`../barbershop_nawbet_bot/nawbet_bot`, own git); no shared code. The owner is non-technical: talk to him in short,
plain Uzbek (Latin); owner-facing docs (`README.md`, `HISOBOT.md`) are Uzbek.

## Live
- https://jaxabarber.vercel.app. Vercel project "jaxabarber", Root Directory = `web/obsidian-ice-design`.
- **A push to GitHub branch `v2-dizayn` (repo jaxabarber-sayt) deploys by itself.** Push only after the owner's explicit
  "ha". `vercel deploy` from the CLI fails (root dir resolved twice): push instead.
- Git (owner's choice, 2026-12-14): work on `v2-dizayn` (stage branches `bosqich/NN-*` fast-forwarded into it);
  merge into `master` only at the Livops launch (stage 9).

## Owner rules (keep them)
- Show 2-3 variants (390 px screenshots, + 360 px if layout differs) before any visual change; wait for his pick.
- Never remove or rename content he has seen without asking; sample data stays, tagged ÚLGI / NAMUNA.
- No invented phone numbers, addresses, prices, ratings, reviews or company details.
- Needs his explicit "ha" each time: deploy/push, any account/project/database/key, anything that costs money,
  changing Vercel/Supabase/Livops/BotFather settings, deleting data. No logo work. No Higgsfield spending.
- Secrets: names only in chat/docs; he types values into `.env` (git-ignored) / Vercel / Livops himself.
- After every site change: a section in `HISOBOT.md` (`## YYYY-MM-DD — X.Y.Z — ...`), tests green, commit.

## Obsidian Ice rules (source of truth: `web/obsidian-ice-design/DESIGN_HANDOFF.md`)
- Palette: night graphite #090C12 / #080B10, glass cards #121824 / #101621, ice blue #67C6F8, muted champagne
  #DEC08F; small accents only (badges, discounts, status): emerald #2DD47E, barber red #E84855 (white-text badges use
  `--crimson-fill` #C42F3C), amber #F5A642. No hazy or dimmed background, no national ornaments.
- No `backdrop-filter`; no CSS `text-transform: uppercase` (use `CAPS(text, 'qq')`, ı -> Í).
- 4 languages via `data/i18n.js`: qq (default, 2016 Latin), uz (shown in the 2026 alphabet Ş Ç Ö Ğ), ru, en.
  Karakalpak is NOT reviewed by a native speaker. Fonts self-hosted woff2 (`styles/fonts.css`).
- Taps >= 44 px, contrast >= 4.5:1, phones first (360/390/412).
- Background: Macro (Vertikal, v12) `js/macro-clipper.js` + `assets/macro-clipper/` (source archive:
  `ustalar/jaxabarber/macro-vertikal/`); hidden on `#hero`, runs from `#why-us` to `#delivery`. The hero 3D chair
  (`js/chair-3d.js`) and product viewer (`js/product-3d.js`) use three.js and are loaded lazily (dynamic `import()`).
- Security: keep `escapeHtml()`; no new `innerHTML` with data; no third-party scripts.

## Files
- `web/obsidian-ice-design/`: `index.html`, `js/app.js` (all UI), `data/catalog.js` + `data/i18n.js`, `styles/`,
  `assets/`, `vendor/` (three, gsap), `vercel.json`, `404.html`, `robots.txt`, `sitemap.xml`.
- `alifbo.py`: Karakalpak caps + Uzbek 2026-alphabet converter (kept for stage 8).
- `tools/render_*.py`, `extract_vertikal_360_parts.py`, `clipper_layers.py`: macro animation render tools (dev only).
- `promptlar/`: specs; `docs/`: plans and history (`docs/HISTORY-FADE.md` = the old Fade site / editor notes).

## Commands
```powershell
.venv\Scripts\python -m http.server 8020 --directory web/obsidian-ice-design   # local preview (launch.json "obsidian")
.venv\Scripts\python -m pytest -q                                             # all tests (site tests use MS Edge)
.venv\Scripts\python -m pytest -q -m "not site"                               # fast tests only
.venv\Scripts\python tools\measure_first_screen.py                            # phone first-screen numbers
```
Dev setup: `.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt`. Site tests run in the
installed Microsoft Edge (`--browser-channel msedge` in `pytest.ini`): no Chromium download.

## Versions
`VERSION` file + local annotated tags `vX.Y.Z`. 0.x = still being built; each site stage bumps MINOR, fixes bump
PATCH, Livops launch = 1.0.0, Click/Payme = 1.1.0. Tags stay local; push only after the owner's "ha".

## Current state
- Live site: 0.1.1 (`d63e21a`). Stage 0 DONE = 0.2.0 (tag `v0.2.0`). Not pushed yet: push only after his "ha".
- Stage 0: old Python editor deleted, lazy three.js, 18 site tests (MS Edge), cabinet = "coming soon" (his variant B).
- 0.2.1 (tag `v0.2.1`, local): his picks - old price on its own line, toast at the top, invisible 44 px tap zones (::after). 0.2.2: toasts close when the cart opens.
- Live site is 0.2.2 (`c84ebe4`, pushed). Stage 1 DONE = 0.3.0 (tag `v0.3.0`, local; site unchanged, not pushed).
- Stage 1: API in `server/` (FastAPI, `jaxa_api`), 23 tables (Alembic 0001/0002), seed from catalog.js, `/api/health`,
  `/api/catalog`. **Database on Livops** (owner, no Supabase): stack `jaxabarber`, Postgres 16 1 GB, migrated + seeded
  (db id `c10928b5-2dd8-444b-977f-ce696866b0ce`); host user `app` cannot CREATE ROLE, so `jaxa_readonly` is skipped
  there (AI read-only login later via Livops). DB tests: GitHub Actions on `test-*` (push needs his "ha" each time).
  Stage 9 must use a non-superuser owner role. API run: `.venv\Scripts\python -m uvicorn jaxa_api.main:app --app-dir server --port 8040`.
- Stage 2 code DONE locally (branch `bosqich/02-sayt-apiga-ulanadi`, VERSION still 0.3.0, no tag): site reads
  `/api/catalog` -> localStorage copy -> `data/catalog.snapshot.json` (`js/data-source.js`); `safeUrl()`/`safe_url()`;
  CSP + security headers (vercel.json = `server/jaxa_api/security.py`, a test keeps them equal); `SERVE_STATIC=1`;
  rate limiter (migration 0003, not applied on Livops yet). Site tests run against the API app with `/api/catalog`
  stubbed from the snapshot. **Snapshot rule:** after any catalog change run
  `.venv\Scripts\python server\scripts\make_snapshot.py` (`--from-catalog-js` without a DB) until stage 7's admin.
- **LIVE on Livops (2026-12-16, 0.6.0 = stages 2 + 5):** project `jaxabarber` (`bc8806dd-07c1-4ffe-b7a4-831acf97ba4d`,
  stack `jaxabarber`, python preset, ~29 000 so'm/month), https://jaxabarber-v9ec.livops.app serves the WHOLE site
  (`SERVE_STATIC=1`, his variant B) + `/api`. Source branch `test-sotuv-boti` (push = Livops deploy; Vercel ignores
  `test-*`). Install `-r server/requirements.txt`, start uvicorn from `server/`, pre-deploy `alembic upgrade head`
  (DB at 0005), health `/api/health`. Bot secrets are in the environment's shared ("Umumiy") vars; changing those does
  NOT restart the service: restart it. The server sets its own Telegram webhook at startup (`webhook_autoset.py`;
  `set_webhook.py` no longer needed). Sales bot @jaxabarbersatiw_bot: order -> staff msg, buttons, follow link,
  customer status msgs all verified on his phone. Vercel (jaxabarber.vercel.app) = temporary 307 redirect to the Livops site (0.6.1, pushed `v2-dizayn` = `0989de1`).
  Open: `TRUSTED_IP_HEADER` (default x-real-ip) not proven behind the Livops proxy (check rate_limits keys from 2 networks).
- Stage 3 DONE = 0.5.0 (tag `v0.5.0`, local, branch `bosqich/03-dokon-buyurtmalar`; not pushed, site unchanged live).
  Migration 0004 (`notify_outbox`, idempotency), server pricing, POST guard (JSON + Origin = `SITE_URL`),
  `GET /api/site-config`, `POST /api/orders`, `GET /api/orders/{number}?t=` (view token = HMAC(`SESSION_SECRET`,
  idempotency key)), `POST /api/course-applications`; free delivery once per phone; site `js/checkout.js` (his variant
  B, no test notice, course = lead form); `oferta.html` / `maxfiylik.html` (noindex drafts, facts `[...]` until the
  stage 7 admin: `settings.delivery.fee`, `settings.legal`). DB tests green on CI (`test-orders` = `de00d25`).
  Phone check + security review passed (2026-12-15). 0004 not applied on Livops yet (with stage 2's server).
- 0.5.1 (tag `v0.5.1`, local): checkout UX fixes (thanks view not closed by a stray tap, pickup/delivery next step,
  no 'server' jargon, 'back to cart' in stock errors = his 5A, course back label). Delivery-off button: stage 7 (note there).
- Re-planned (owner, 2026-12-15): stage 5 = **sales bot inside the site's API server** (orders/leads to staff, status
  buttons, lists, customer status messages; 0.6.0); stage 6 = login through that bot (0.7.0); bot repo keeps only stage 4
  (booking links) and 6b (signed "visited?" check for master reviews). Admin = 0.8.0, quality = 0.9.0.
- Stage 5 code DONE locally (branch `bosqich/05-sotuv-boti`, plan `docs/superpowers/plans/2026-12-15-bosqich-05.md`,
  VERSION still 0.5.1, no tag): migration 0005, `services/telegram.py`, `bot_texts.py` (his picks 1A / 3A / 4A, uz in the
  2026 alphabet), `notify.py` (sender loop in the lifespan), `order_status.py`, `bot_handlers.py`, `/api/tg/webhook`,
  `followUrl` + "Rahmat" variant C, `server/scripts/set_webhook.py`, owner guide in `HISOBOT.md`. DB tests green on CI
  (`test-sotuv-boti` = `79b94d5`, 2026-12-15). Live since 2026-12-16 (see above); tag `v0.6.0`.
- Salon staff (owner, 2026-12-15): Jaxa + 5 apprentice masters (shogird ustalar). The site shows Jaxa + 2 sample
  masters (Dawlet, Azamat, NAMUNA); replace with the real 5 in stage 4/8 (names, photos, services from Jaxa).
  Owner has created the sales bot in BotFather (2026-12-15); token goes to Livops env with stage 2's server.
- Jaxa and his masters have not connected to `nawbet_bot` yet (2026-12-15); a video guide exists in the bot.
- Owner's admin look reference for stage 7: `promptlar/ilhom/admin-geosales-dashboard.md` (remind him when stage 7 starts).
- Stage 5b (card transfer + receipt) DONE = 0.7.0 (branch `bosqich/05-sotuv-boti`, plan
  `docs/superpowers/plans/2026-12-16-bosqich-05b.md`, no tag yet): migration 0006 (`payment_receipts`, payment_status
  `checking`), receipt cleaned to JPEG in a worker thread after the rate limit, photo to staff (file_id reuse, bytes
  dropped), "Pul keldi / Pul kelmadi" buttons, site pay step = his variant C. Env `PAY_CARD_NUMBER` / `PAY_CARD_HOLDER`
  (empty = cash only). CI green (`test-karta-tolov` = `8a682e3`); LIVE on Livops 2026-12-16 (deploy `ea76b2f9`, DB at
  0006). Card vars set by him; phone check passed (JB-00006, 2026-12-16); tag `v0.7.0` (local). Delivery fee stays null
  ("kelishiladi", his choice) until the stage-7 admin; the card also becomes an admin setting there. Later versions shift: login 0.8.0, admin 0.9.0, quality 0.10.0.
- Stage 6A DONE = 0.8.0 (tag `v0.8.0`, local; plan `docs/superpowers/plans/2026-12-16-bosqich-06a.md`): migration 0007
  (login_requests, login_codes, sessions, one review per target), `services/auth.py`, `routes/auth.py|me.py|reviews.py|
  events.py`, bot `/start login_`, own contact only, `/kod`; site `js/account.js` (login A, cabinet C) + `js/reviews.js`
  (tabs C). `GET /api/me` = 200 `{loggedIn:false}` when logged out. Cookies `__Host-jb_session` / `__Host-jb_login` in
  production. LIVE on Livops 2026-12-16 (deploy `2d32428d`, `4c134a3`, DB at 0007); owner logged in on his phone.
  Next: 6B (booking buttons + master reviews, needs bot stages 4/6b), or stage 7 admin (0.9.0).
- 0.8.1 (tag `v0.8.1`, local; LIVE 2026-12-16, `0e3c96d`, DB 0008): 6B started with one real master. A master with
  `bot_slug` books via `t.me/<settings.booking.bot_username>?start=s_<slug>_w` (`booking_links.py`); catalog.js keeps
  that link in the master's `bookingUrl` (seed parses it). Azamat (sample card) = bot business `master-azamat`, bot
  `salon_nawbet_bot`. Master reviews wait for bot stage 6b (`SITE_SHARED_SECRET` not set on the bot yet).
- 0.8.1 (live): Azamat's own bot link, migration 0008. Stage 6B DONE = 0.8.2 (tag `v0.8.2`): t.me/jaxa_barber REMOVED (owner: personal account, never on
  the site); general booking = `https://t.me/salon_nawbet_bot`, shop/course/footer = sales bot (`SALON_INFO.shopUrl`,
  settings `salon.shop_url`); master `bookingUrl` = own `s_<bot_slug>_w` link or null ("Jaqında", disabled). Azamat =
  `master-azamat` (no per-service links yet, his choice); Jaxa/Dawlet connect after they register in the bot. Migration
  0009 (data: salon links). Master reviews: `services/visited.py` (signed `/site/visited`, `path` in body, 10 min cache),
  `routes/reviews.py` target=master, modal tabs "Profil | Pikirler" (his A). LIVE 2026-12-16 (`7acf263`, DB 0009, CI
  green on `test-6b`). Bot `https://nawbet-bot.livops.app` has `SITE_SHARED_SECRET` (answers 403 auth unsigned); site has
  `BOT_API_URL` + `BOT_SHARED_SECRET` (owner set them). Not yet proven: a real signed visited check (needs a completed
  booking + logged-in review on his phone).
- Stage 7 DONE = 0.9.0 (tag `v0.9.0`, local). LIVE on Livops 2026-12-17 (deploy `5a81a516`, `62a7509`, DB at 0011;
  one active staff = owner). Media host `s3.livops.app` in CSP. Not yet proven on his phone: admin login, photo + 360 upload.
  CI green on `test-admin` (`9e24e28`, 496 tests, 2026-12-17). Missing in admin: course leads, reviews screens.
- Stage 7 (branch `bosqich/07-admin-panel-statistika`, plan `docs/superpowers/plans/2026-12-16-bosqich-07.md`):
  part A1 server code done locally (migration 0010, `/api/admin/*` catalog/orders/reviews/staff/settings, `require_role`,
  audit, `payment_card` setting replaces the env vars). CI green on `test-admin` (`37936e8`, 461 tests, 2026-12-17).
  `gh` CLI is installed and logged in on his PC (read CI with `gh run view --log`).
  Owner (2026-12-17): statistics = roles owner (him + Jaxa) and manager.
  A2: his pick = variant C (inbox list) + A's search and bulk bar. `/admin/` shell built (`js/admin/app.js`, `i18n.js`
  qq/uz/ru, `styles/admin.css`): bot login, orders list/search/bulk, order sheet; CI green (`ec4ed88`, 462 tests).
  Catalog screen (products/bundles/courses/categories) + masters screen (masters/services/works; masters may list
  categories read-only) done, `js/admin/catalog.js`; CI green (`b0e252b`, 463 tests).
  Settings screen (`js/admin/settings.js`: salon, delivery, card, staff, low-stock, legal) done. Delivery off = his
  variant 4B on the site (greyed button + note, pickup only). CI green (`bbb5035`, 463 tests); site tests 81 green.
  Part B stats done: `GET /api/admin/stats?range=day|week|month` (owner + manager, Tashkent calendar = fixed UTC+5,
  `services/stats.py`), migration 0011 (time indexes; not on Livops yet), screen `js/admin/stats.js` = his variant B.
  "Sayt ochildi" = page_view events (each page load, not unique people). CI green (`54f7fc2`, 469 tests).
  Next: A3 media upload + 360 spin; EXPLAIN plans for stats not pasted yet.
  Media bucket (owner's "ha", 2026-12-17): Livops `jaxabarber-files` (id `6eeb8e1d-57d0-416f-ab39-07f612e9fe39`), FREE
  tier 1 GB, public (assets), no expiry; Livops wrote `S3_*` / `AWS_*` vars into the jaxabarber project itself.
  Paid tiers (so'm/month): 5 GB 15 000, 25 GB 49 000, 100 GB 149 000; after a paid tier, free cannot be chosen again.
  A3 done locally: `POST /api/admin/media` (raw image body, not multipart), photo field (his B), product gallery <= 4 +
  360 spin (`routes/admin_product_media.py`, 2 x 36 WebP under `spin/<uuid>/{1000,600}/NN.webp`); admin makes the spin
  from a phone video in the browser and finds one turn itself (`findTurn`, sliders to correct). Site modal = his variant
  A (tabs 360° | photos, `js/product-media-view.js`); products without spin/gallery keep `product-3d.js`. Not pushed.
- Stages and one prompt per stage: `promptlar/JAXABARBER-BOSQICHLAR.md`, `promptlar/bosqichlar/00..10-*.md`.
