# Stage 6: Login through the bot, real cabinet, booking buttons, notifications, reviews

> **Owner decision 2026-12-15:** shop orders and course leads go to a **separate sales bot** (new bot, not
> `nawbet_bot`), so the manager sees all sales data in one place. `nawbet_bot` only receives visitors who press
> "book a master" on the site. Re-plan the notify part of this stage around the sales bot before starting
> (BotFather token = his "ha" + he types it himself).


> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`.
> Needs site stage 3 and bot stages 4 + 5 deployed (check the bot repo's `docs/11-SITE-BRIDGE.md`; read it, do not edit it).
> Start only after the owner's "ha". First load `superpowers:writing-plans`, write the plan to
> `docs/superpowers/plans/2026-MM-DD-bosqich-06.md`, then execute it.

## Goal
1. **Login:** "Kirish" on the site opens the Navbat bot with a one-time `login_<token>`; after Start (and a phone share the
   first time) the site logs in by itself. Fallback: a 6-digit code from the bot typed on the site (5 min, 5 tries, then
   15 min lock). Staff (owner/manager/master) log in the same way; their role comes from the `staff` table.
2. **Cabinet:** order history with status, favourites (synced), saved addresses, language. The stage-0 placeholder goes.
3. **Booking buttons:** every "Yozilish" goes to the right master/service in the bot via the stage-4 links.
4. **Notifications:** the stage-3 outbox is delivered through the bot to the owner and manager.
5. **Reviews:** a customer who bought the product (delivered order) or visited the master (bot `visited`) can leave one
   review per target; it shows on the site. Moderation comes with admin (stage 7).
6. **Events:** anonymous page-view and booking-click counts for stage 7's statistics.

## Out of scope
Admin panel (7). Review replies/hiding (7). Real customer data on Vercel (data law: test accounts only, see below).

## Read first
- `CLAUDE.md`; `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` §2, §4 stages 4–6; overview table.
- Bot repo (read only): `../barbershop_nawbet_bot/nawbet_bot/docs/11-SITE-BRIDGE.md` §1 (slugs, link export) and §2
  (bridge contract — the copy below must match it; if they differ, stop and ask).
- Site: `js/app.js` (cabinet code from stage 0, `renderMasters()`, `renderMasterModal()`, `renderCourseModal()`,
  favourites `state.favorites`, `renderFavoritesUI()`), `index.html` (the hard-coded `https://t.me/jaxa_barber` links:
  11 places), `js/data-source.js`, `js/safe.js`; server `models.py`, `services/ratelimit.py`, `services/pricing.py`,
  `routes/`, the `notify_outbox` table.

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`supabase-postgres-best-practices`, `api-and-interface-design`, `sayt-dizayn` + `design-taste-frontend` (login, cabinet,
reviews, booking-button variants), `security-review` + `claude-security:claude-security` (auth is the riskiest part of the
project), `audit-suite:audit-as-ux-eng`.

## Bridge contract (copy of bot `docs/11-SITE-BRIDGE.md` §2)
Secret: site env `BOT_SHARED_SECRET` == bot env `SITE_SHARED_SECRET`. Site env `BOT_API_URL` (bot origin, e.g.
`https://nawbet-bot.livops.app`), `BOT_USERNAME`. Every request: `POST`, JSON, ≤ 8 KB, `X-Signature: hex HMAC-SHA256(secret,
raw body)`, body has `aud` (`"site"` when the site receives, `"bot"` when the bot receives), `ts` (unix s), `nonce` (32 hex).
Receiver order: size → signature (constant time) → JSON → aud → `|now−ts| ≤ 300` → nonce unseen for 600 s.
Errors: `413 big`, `403 auth`, `400 json`, `403 aud`, `403 old`, `409 replay`.
- Bot → site `POST /api/bot/login/confirm` {token, tgId, name, phone|null, lang} → `200 {"ok":true}` | `404 unknown` |
  `410 expired` | `409 used`.
- Bot → site `POST /api/bot/login/code` {tgId, name, phone|null, lang} → `200 {"code":"123456","expiresIn":300}` | `429`.
- Site → bot `POST /site/notify` {kind, recipients[1–5], text ≤ 1500 plain, button?{text ≤ 32, url starts with SITE_URL/}}
  → `200 {"sent":[…],"failed":[…]}`.
- Site → bot `POST /site/visited` {tgId, slug} → `200 {"visited": bool}`.
The site stores seen nonces in Postgres (serverless has no shared memory): table `bridge_nonces(nonce text pk, seen_at)`.

## Data model (migration `0005_auth`)
- `login_requests(id, token_hash text unique, browser_hash text, status text CHECK in ('pending','confirmed','used','expired'),
  customer_id null, created_at, expires_at)` — token = 32 hex (`secrets.token_hex(16)`), TTL 10 min; `browser_hash` =
  sha256 of a random value in the HttpOnly cookie `__Host-jb_login` set by `start`.
- `login_codes(id, code_hash text, customer_id, tries int default 0, created_at, expires_at, used_at null)` — TTL 5 min;
  only the hash stored; index on `expires_at`.
- `sessions(id, token_hash text unique, customer_id, created_at, expires_at, last_seen_at, revoked_at null)` — 30 days,
  sliding; cookie `__Host-jb_session` (`HttpOnly; Secure; SameSite=Lax; Path=/`).
- `bridge_nonces(nonce text primary key, seen_at timestamptz)`; old rows deleted opportunistically.
- `reviews`: add unique (`customer_id`, `target_kind`, `master_id`, `product_id`) via a partial-index pair (one per target).
- Staff identity = `customers.tg_id` joined to `staff.tg_id` (active) → role on `/api/me`.

## API contract (site)
- `POST /api/auth/login/start` → `200 {"deepLink": "https://t.me/<BOT_USERNAME>?start=login_<token>", "expiresIn": 600}`,
  sets `__Host-jb_login`. Rate limit 10 / 10 min per client key.
- `GET /api/auth/login/status` (needs `__Host-jb_login`) → `{"state": "pending"|"confirmed"|"expired"}`; on `confirmed`
  it creates the session (sets `__Host-jb_session`), marks the request `used`, clears `__Host-jb_login`. The page polls
  every 2 s for at most 10 min, pauses while the tab is hidden.
- `POST /api/auth/code` {code} → `200 {"ok":true}` + session cookie | `400 bad` (with `triesLeft`) | `423 locked` |
  `410 expired`. Lock: 5 wrong codes per client key → 15 min lock; also a global cap of 100 wrong codes / 10 min.
- `POST /api/auth/logout` → revokes the session.
- `GET /api/me` → `{"name", "phoneMasked": "+998 ** *** ** 67", "lang", "role": null|"owner"|"manager"|"master"}`;
  `PATCH /api/me` {name?, lang?}.
- `GET /api/me/orders` → own orders only (number, date, status, total, items); `GET/PUT/DELETE /api/me/favorites/{productSlug}`;
  `GET/POST/DELETE /api/me/addresses[/{id}]` (≤ 5 addresses, text 5–200).
- `POST /api/reviews` {target: "master"|"product", slug, rating 1–5, text 0–1000} → `201` | `403 not_eligible` |
  `409 already_reviewed`. Eligible: product → the customer has a `delivered` order containing it (directly or in a bundle);
  master → bot `/site/visited` with the customer's `tg_id` and that master's `bot_slug` returns true.
  `GET /api/reviews?target=master&slug=jaxa` → visible reviews: first name + initial only, rating, text, reply, date.
- `POST /api/events` {kind: "page_view"|"booking_click", masterSlug?, serviceId?, lang} → `204`; no cookies read, no IP
  stored; rate limit 60/min per client key; sent with `navigator.sendBeacon`.
- Orders placed while logged in get `customer_id`; contact fields prefilled from `/api/me` (editable).
- All state-changing endpoints: JSON content type + `Origin == SITE_URL`.

## Booking buttons
- Import the stage-4 export for each real master into `masters.bot_slug` and `master_services.bot_service_id`
  (`server/scripts/import_bot_links.py <export.json> --master <site slug>`; match services by name with a printed table the
  owner confirms; unmatched services keep no link). Put `BOT_USERNAME` in env.
- `/api/catalog`: master `bookingUrl` = `https://t.me/<BOT_USERNAME>?start=s_<bot_slug>_w`; service `bookingUrl` =
  `…start=s_<bot_slug>_v<bot_service_id>_w`; null when unknown. Build with a strict slug regex
  `^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$` and int ids; pass through `safe_url()` (host `t.me`).
- Front: master card, master modal and each service use these URLs; `booking_click` event on tap.
  The 11 hard-coded `https://t.me/jaxa_barber` links in `index.html` get their href from the catalog at boot; the static
  fallback href = Jaxa's `s_<slug>_w` link (so no-JS visitors still reach the bot).
- **Owner decisions (variants):** (1) sample masters (Dawlet, Azamat) have no bot business: A) button shows
  "Tez kunda" disabled, B) button opens Jaxa's booking, C) no button, "NAMUNA" badge only. (2) The general hero/footer
  "Yozilish": A) Jaxa's link, B) scroll to `#masters` to pick a master first.

## Notifications delivery
`server/jaxa_api/services/notify.py`: `def render(kind, payload, contact) -> str` (plain text, settings `notify_lang`
default `qq`, 4 languages in a small dict; includes order number, items, total, method, the customer's name + phone for
staff), `async def flush(session, limit=10) -> int` (pending rows due → recipients = active staff with role owner/manager →
`POST /site/notify` → `sent` / `tries+1` with backoff 1, 5, 30, 120 min → `failed` after 5). Called right after the order /
application commit (inline, 3 s timeout, never failing the customer's request) and at the start of later API requests at
most once per minute (serverless has no background worker; Livops gets a loop in stage 9). Button URL =
`SITE_URL/admin/#orders/<number>` (works from stage 7).

## Front-end
- Login modal (variants first): A) "Telegram orqali kirish" button + QR on desktop (QR drawn locally, no external service) +
  "Kod bilan kirish" link; B) two tabs: Telegram / Kod. Clear states: waiting, success, expired (restart), locked.
- Cabinet (variants first, Obsidian Ice, phone-first): orders list with status chips, favourites, addresses, language,
  logout. Remove the stage-0 placeholder only after he picks.
- Favourites: when logged in, server is the source; on login, local favourites are merged up once, then the local copy
  is cleared.
- Reviews UI (variants first): list under the master modal and product modal; the "Sharh qoldirish" form appears only for
  eligible logged-in customers. Text rendered with `textContent`.

## Data-law guard for the test site
While `APP_ENV=test`, login and orders work only for Telegram ids in `TEST_TG_IDS` (comma list in env; the owner fills it
with his own and his testers' ids) plus active staff; others get a friendly "sinov rejimi" message. Stage 9 removes the
guard on Livops and migrates none of these rows.

## Security rules
Server-side prices (unchanged). Tokens/codes only hashed; `secrets.compare_digest` / `hmac.compare_digest`; cookies
`__Host-`, `HttpOnly`, `Secure`, `SameSite=Lax`; session rotated at login; logout revokes; every `/api/me/*` and review
query filtered by the session's customer id (no ids from the client); order view still needs its token. `safeUrl()` for
every link (bot links allowed host `t.me` only). CSP unchanged (`connect-src 'self'`; the QR is local). No personal data,
tokens or codes in logs. Secrets (`BOT_SHARED_SECRET`, `SESSION_SECRET`) only in `.env` / Vercel, typed by the owner.

## Tests to write and run
- `server/tests/test_bridge_signing.py`: same cases as the bot's (`roundtrip`, `tampered`, `missing header`, `wrong aud`,
  `stale`, `replay via bridge_nonces`, `413`).
- `server/tests/test_login.py` (DB): `test_start_sets_cookie_and_link`, `test_confirm_then_status_creates_session`,
  `test_status_from_other_browser_does_not_log_in` (no/other `__Host-jb_login` → pending forever),
  `test_token_single_use` (second confirm → 409), `test_expired_token_410`, `test_confirm_requires_signature`,
  `test_code_login_ok`, `test_code_5_wrong_then_locked_15_min`, `test_code_expired`, `test_logout_revokes`,
  `test_session_cookie_flags`, `test_test_mode_blocks_unknown_tg_id`, `test_staff_role_on_me`.
- `server/tests/test_me.py`: `test_customer_a_cannot_see_b_orders` (IDOR), `test_favorites_scoped`,
  `test_address_limit_5`, `test_phone_masked`.
- `server/tests/test_reviews.py`: `test_product_review_needs_delivered_order`, `test_master_review_uses_bot_visited`
  (mock bridge), `test_one_review_per_target`, `test_review_text_escaped_in_api`, `test_hidden_reviews_not_listed`.
- `server/tests/test_notify.py`: `test_render_contains_number_and_total`, `test_flush_marks_sent`,
  `test_flush_backoff_and_failed_after_5`, `test_order_request_succeeds_when_bot_down`.
- `server/tests/test_booking_links.py`: `test_master_and_service_urls`, `test_bad_bot_slug_gives_null`,
  `test_sample_master_has_null_url`.
- `server/tests/test_events.py`: `test_event_stores_no_ip_or_user`, `test_events_rate_limited`.
- `tests/site/test_login_flow.py` (Playwright + a fake bot that signs confirm calls): login via link, login via code,
  cabinet shows own orders, logout, booking buttons have the expected hrefs, review form only when eligible.
- End-to-end with the real bot (manual, owner's phone, after his "ha" to deploy): login on phone, login on desktop with
  the phone's Telegram, code login, a test order produces a Telegram message for the owner.

## Phone checks
360/390/412 px for login modal (each state), cabinet (empty and with 3 orders), review list/form, master modal with booking
buttons: no horizontal overflow, taps ≥ 44 px, 0 console errors, 0 CSP violations, qq + uz screenshots. Also open the site
inside Telegram's in-app browser on his phone (login from there must work).

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; copy-ready PowerShell. Short, plain Uzbek (Latin); "Siz nima qilasiz:".
- **Needs his explicit "ha" first, each time:** push to `v2-dizayn` (= live), Vercel env changes, any account, money,
  skill installs, deleting data.
- **Visual changes:** 2–3 variants first (390 px, qq + uz); never remove content he has seen without asking.
- **Facts:** no invented phones, addresses, prices, ratings, reviews (no sample reviews: the section starts empty).
- **Secrets:** names only; he types values into `.env` / Vercel himself.
- **Security:** server-side prices; `safeUrl()`; escaping; CSP; no personal data in logs; integer so'm; UTC.
- **Personal-data law:** test site = `TEST_TG_IDS` only; real customers only on Livops (stage 9).
- **Site look:** Obsidian Ice; no `backdrop-filter`; no CSS uppercase (`CAPS()`); qq default; 4 languages; 2026 Uzbek alphabet.
- **One session per folder;** never edit the bot repo here — a bot problem goes to a bot-repo session.
- **Git:** branch `bosqich/06-kirish-kabinet-sharhlar`; fast-forward locally; push only after "ha".
- **Version:** this stage releases site version **0.6.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `0.6.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 0.6.0 — ...`), and tag the final commit `git tag -a v0.6.0 -m "..."`. A later small fix to this stage is `0.6.1`, `0.6.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
Variant picks (login, cabinet, reviews, sample-master buttons, hero button); `BOT_SHARED_SECRET`, `SESSION_SECRET`,
`BOT_API_URL`, `BOT_USERNAME`, `TEST_TG_IDS` typed into Vercel; confirmation of the service-matching table; "ha" to push;
a real-phone test of the login.

## Definition of done
`VERSION` = `0.6.0` and tag `v0.6.0` on the final commit; Login works on phone and desktop (both ways), IDOR and token tests green, notifications reach his Telegram, booking buttons
open the right master/service, reviews only from eligible customers, events counted without personal data, all tests green,
phone checks passed; commit; `HISOBOT.md` `## 2026-MM-DD — 6-bosqich: kirish, kabinet, yozilish` (also record bot stages
4–5 there in 2 lines); `CLAUDE.md` status; stages 4, 5, 6 ✅ in the overview.

## Final message to the owner
```
6-bosqich tayyor ✅
- Saytga kirish bot orqali: "Kirish" → botda Start → sayt o'zi kirgan holatga o'tadi. Boshqa qurilmada — 6 xonali kod.
- Kabinet haqiqiy: buyurtmalar va holati, sevimlilar, manzillar, til. Eski soxta kabinet o'chirildi.
- "Yozilish" tugmalari botda kerakli ustani va xizmatni ochadi.
- Yangi buyurtma va kurs arizasi Telegram'ingizga keladi.
- Sharhni faqat haqiqiy mijoz qoldiradi (sotib olgan yoki ustaga kelgan).
- Begona odam boshqa mijozning buyurtmasini ko'ra olmaydi (test bilan). Testlar: <N> ta, yashil.

Siz nima qilasiz:
1. Telefoningizda saytga kirib ko'ring va sinov buyurtmasi bering — Telegram'ga xabar kelishini tekshiring.
2. Keyingi bosqich — 7 (admin panel va statistika). Boshlaymizmi?
```
