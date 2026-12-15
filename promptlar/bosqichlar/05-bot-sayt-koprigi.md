# Stage 5 (BOT REPO): Site bridge — login confirmation, login code, notifications

> **Owner decision 2026-12-15:** shop orders and course leads go to a **separate sales bot** (new bot, not
> `nawbet_bot`), so the manager sees all sales data in one place. `nawbet_bot` only receives visitors who press
> "book a master" on the site. Re-plan the notify part of this stage around the sales bot before starting
> (BotFather token = his "ha" + he types it himself).


> **Run this session in `D:\Proyektler\Barbershop\barbershop_nawbet_bot\nawbet_bot`** (own git, own rules in its
> `CLAUDE.md`). Never edit the site repo from here. Overview (site repo):
> `D:\Proyektler\Barbershop\JaxaBarber_sayt\promptlar\JAXABARBER-BOSQICHLAR.md`. Needs stage 4 done.
> Start only after the owner's "ha". First load `superpowers:writing-plans`, write the plan to the bot repo's
> `docs/superpowers/plans/2026-MM-DD-sayt-05.md`, then execute it.

## Goal
The Navbat bot becomes the identity provider and messenger for the Jaxa Barber site, over a small signed HTTP bridge:
1. **Login:** a client taps "Kirish" on the site → the bot opens with `/start login_<token>` → (first time: shares his phone)
   → the bot confirms the token to the site → "Saytga kirdingiz ✅". The site logs the browser in by itself.
2. **Login code (other device / fallback):** the bot gives a 6-digit code (5 min) that the client types on the site.
3. **Notifications:** the site sends new-order / course-lead / status messages; the bot delivers them to the owner and
   manager.
4. **Visited check:** the site asks whether a Telegram user really visited a master (for reviews).
Nobody without the shared secret can fake any of these.

## In scope
`login_<token>` deep link; the login handler (+ contact request); `/kod` code request; signing helpers; aiohttp routes
`/site/notify` and `/site/visited`; HTTP client calls to the site; texts in uz/qq/ru; tests; `docs/11-SITE-BRIDGE.md` §2;
deploy after the owner's "ha".

## Out of scope
Any site code (site stage 6 implements the other side). Storing site customers or orders in the bot DB. Changing the
booking flow. Multi-site support (one site now; note the extension point only).

## Read first (bot repo)
`CLAUDE.md` (+ `CLAUDE.uz.md`), `app/services/deeplinks.py` (`_MASTER_RE`, `_TOKEN_RE`, `parse_start_param`, `StartParam`),
`app/bot/handlers/start.py`, `app/guard_api.py` + `app/services/guard_reports.py` (the HMAC + freshness pattern to copy),
`app/services/http.py`, `app/services/notify.py` (`send`), `app/services/clients.py` (client phone), `app/main.py`
(`build_dispatcher` router order, where `guard_api.add_routes` is registered), `app/config.py` (`Settings`),
`app/services/guard.py` (`guard.note` for bad callers), `app/i18n.py` / `app/i18n_qq.py`, `docs/11-SITE-BRIDGE.md` §1 (stage 4).

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`api-and-interface-design`, `security-review` (or `claude-security:claude-security`), and the repo's
`.claude/agents/xavfsizlik-auditor.md` agent before deploy.

## Bridge contract (identical copy goes into site stage 6; write it to `docs/11-SITE-BRIDGE.md` §2)
**Secret:** bot env `SITE_SHARED_SECRET` == site env `BOT_SHARED_SECRET` (≥ 32 random bytes; the owner generates and types
it into both). Bot env `SITE_URL` = the site origin (e.g. `https://jaxabarber.vercel.app`). Either missing → the bridge is
OFF: bot routes answer `404 {"error":"off"}`, login links answer a polite "not available" text.

**Every request, both directions:** `POST`, `Content-Type: application/json`, body ≤ 8 KB, header
`X-Signature: <hex HMAC-SHA256(secret, raw body bytes)>`. Body always has `"aud"` (`"bot"` when the bot receives,
`"site"` when the site receives), `"ts"` (unix seconds, int) and `"nonce"` (32 hex). The receiver checks, in order: size →
signature (`hmac.compare_digest`) → JSON → `aud` matches itself → `|now − ts| ≤ 300` → nonce not seen in the last 600 s.
Failures: `413 big`, `403 auth` (bad signature; also `guard.note("site_auth", ip)`), `400 json`, `403 aud`, `403 old`,
`409 replay`. Times are UTC. Phones are E.164 (`+998XXXXXXXXX`).

**Bot → site** (`{SITE_URL}/api/bot/...`, timeout 5 s, one retry on network error only):
| Call | Body (besides aud/ts/nonce) | Answers |
|---|---|---|
| `POST /api/bot/login/confirm` | `token` (32 hex), `tgId`, `name`, `phone` (or null), `lang` (`uz`/`qq`/`ru`) | `200 {"ok":true}`; `404 {"error":"unknown"}`; `410 {"error":"expired"}`; `409 {"error":"used"}` |
| `POST /api/bot/login/code` | `tgId`, `name`, `phone` (or null), `lang` | `200 {"code":"123456","expiresIn":300}`; `429 {"error":"rate_limited"}` |

**Site → bot** (`https://<bot host>/site/...`):
| Call | Body | Answers |
|---|---|---|
| `POST /site/notify` | `kind` (`order_new`/`course_application`/`order_status`/`test`), `recipients` (1–5 Telegram ids), `text` (1–1500 chars, plain text), optional `button` {`text` ≤ 32, `url` starting with `SITE_URL` + `/`} | `200 {"sent":[ids],"failed":[ids]}`; `422 {"error":"validation"}`; `429` above 30 calls/min |
| `POST /site/visited` | `tgId`, `slug` (business slug) | `200 {"visited": true|false}` — at least one booking of that Telegram user at that business that ended as a completed visit |

## Tasks
1. **Signing module** `app/services/site_bridge.py` (pure where possible):
   `sign(secret: str, raw: bytes) -> str`, `verify(secret: str, raw: bytes, header: str | None) -> bool`,
   `fresh(body: dict, now: float, window: int = 300) -> bool`, `class NonceCache` (in-memory, 600 s TTL, bounded size),
   `envelope(aud: str, now: float, **fields) -> bytes` (adds ts + nonce, compact JSON), and the two client calls
   `async def confirm_login(token, tg_id, name, phone, lang) -> str` (returns `"ok"|"unknown"|"expired"|"used"|"error"`)
   and `async def request_code(tg_id, name, phone, lang) -> tuple[str, str | None]` (`("ok", code)` / `("rate_limited", None)`
   / `("error", None)`), using `app/services/http.py`.
2. **Deep link:** in `deeplinks.py` add `_LOGIN_RE = ^login_(?P<token>[0-9a-f]{32})$`, `StartParam(kind="login", token=…)`,
   builder `login_start(token) -> str`. Existing `s_`, `c_`, `m_` behaviour unchanged.
3. **Handler** `app/bot/handlers/site_login.py`, registered so `/start login_…` is handled before salon links:
   bridge off → `site_login_off` text; client has no phone → ask with a one-button "📱 Raqamni yuborish"
   (`request_contact`) reply keyboard, accept only the user's OWN contact (`contact.user_id == from_user.id`), save it via
   `clients` service, then continue; call `confirm_login`; reply by result (`site_login_ok`, `site_login_expired`,
   `site_login_used`, `site_login_error`). The ok reply has an inline button "🔢 Kod bilan kirish" (callback ≤ 64 bytes)
   that calls `request_code` and shows `site_login_code` ("Kod: 123456, 5 daqiqa amal qiladi"). Hidden command `/kod`
   does the same. Show the owner 2–3 wording variants of these texts (uz + qq) before finalising.
4. **Routes** `app/site_api.py` (`add_routes(app, factory, settings, bot)` like `guard_api.py`) for `/site/notify` and
   `/site/visited`; register next to `guard_api.add_routes` in `app/main.py`. `notify` sends with NO parse mode (plain
   text, so no HTML injection), catches `TelegramForbiddenError`/`TelegramBadRequest` per recipient, never logs the text;
   rate limit 30/min (in-memory). `visited` uses a read-only query through the existing booking/statistics services
   (no raw SQL in handlers), filtered by the business slug.
5. **Config:** `SITE_URL`, `SITE_SHARED_SECRET` in `app/config.py` (optional; secret length < 32 → treated as off and a
   startup warning without the value). Add the names to `DEPLOY.md` and `.env.example`.
6. **Docs:** `docs/11-SITE-BRIDGE.md` §2 = the contract above + sequence diagrams in text; `docs/04-BOT-FLOWS.md` gets the
   login flow.
7. **Deploy:** full unit suite, auditor agent, owner's "ha", push `master`, check Livops deploy + logs, GitHub Actions DB
   tests green. The owner then types `SITE_URL` and `SITE_SHARED_SECRET` into the Livops env himself (bridge stays off
   until he does — that is fine before site stage 6).

## Security rules
HMAC on every bridge request, constant-time compare, freshness 300 s, nonce replay cache, `aud` check (a site→bot message
cannot be replayed to the site), body ≤ 8 KB, recipients ≤ 5, plain-text sends, button URL must start with `SITE_URL/`.
Only the user's own contact is accepted. Never log phones, names, codes, tokens, texts — log types only. Secrets only in
Livops env, typed by the owner. Login tokens and codes are never stored in the bot DB.

## Tests to write and run (`tests/test_site_bridge.py`, `tests/test_site_login.py`, `tests/test_site_api.py`)
- `test_sign_verify_roundtrip`, `test_verify_rejects_tampered_body`, `test_verify_rejects_missing_header`,
  `test_fresh_window_300`, `test_nonce_replay_rejected`, `test_envelope_has_aud_ts_nonce`.
- `test_parse_login_param` (`login_` + 32 hex → kind login), `test_login_param_rejects_31_or_33_hex_and_uppercase`,
  `test_salon_links_unchanged` (stage-4 tests still pass).
- Handler (mock the HTTP layer): `test_login_without_phone_asks_contact`, `test_foreign_contact_rejected`,
  `test_login_ok_reply_and_code_button`, `test_login_expired_reply`, `test_bridge_off_reply`, `test_kod_command_shows_code`.
- Routes (aiohttp test client): `test_notify_requires_signature` (403), `test_notify_wrong_aud` (403),
  `test_notify_stale` (403), `test_notify_replay` (409), `test_notify_too_many_recipients` (422),
  `test_notify_button_url_must_match_site` (422), `test_notify_plain_text_no_parse_mode`, `test_notify_off_without_secret`
  (404), `test_visited_true_false` (DB test, runs on GitHub Actions).
- `.venv/Scripts/python -m pytest -q` green (report the count).

## Phone checks
No site pages here. The owner checks on his phone: the contact request, the ok/expired texts and the code message in qq
and uz. Site pages are checked at 360/390/412 px in site stage 6.

## Owner rules (bot repo)
Short, plain Uzbek with emojis; he tests on a real phone. New texts in uz, qq, ru via `t(lang, key)`, same
`{placeholders}`; qq must be grammatical (note in the report that a native speaker should check). 2–3 variants for
client-facing wording. Never remove content he has seen without asking. No invented phone numbers. Push to `master`
= deploy: only after his explicit "ha". Secrets: he sets them in Livops himself; you name them only.

## End of stage (bot repo's definition of done)
Code + tests, pytest green, texts in uz/qq/ru, `docs/03`/`04` updated if behaviour changed, `docs/11-SITE-BRIDGE.md` §2,
`CLAUDE.md` + `CLAUDE.uz.md` short state line, local commit, short Uzbek section in `docs/CHANGELOG.uz.md` (heredoc). The
site stage-6 session records this stage in the site's `HISOBOT.md` and overview table — say so in your report.

## What the owner must provide
Text variant picks; "ha" to push; a generated secret typed into Livops (`SITE_SHARED_SECRET`) and later into Vercel
(`BOT_SHARED_SECRET`, site stage 6). Give him this copy-ready command to generate it:
`python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Definition of done
Site `VERSION` unchanged (bot-repo work; the bot keeps its own history); All bridge tests green; deployed with his "ha"; with the secret unset the bridge is off and harmless; contract written in
`docs/11-SITE-BRIDGE.md` §2 exactly as above.

## Final message to the owner
```
5-bosqich (bot) tayyor ✅
- Bot endi saytga kirishni tasdiqlay oladi: saytda "Kirish" → botda Start → "Saytga kirdingiz ✅".
- Boshqa qurilmada bo'lsa: bot 6 xonali kod beradi (5 daqiqa amal qiladi).
- Bot saytdan kelgan buyurtma va ariza xabarlarini sizga va menejerga yetkaza oladi.
- Hammasi maxfiy kalit va imzo bilan: begona odam soxta xabar yubora olmaydi (testlar bilan tekshirildi).
Testlar: <N> ta, yashil. <Botga chiqdi / Hali chiqmadi>.

Siz nima qilasiz:
1. Maxfiy kalit yarating (buyruq pastda) va Livops'da botga SITE_SHARED_SECRET va SITE_URL qilib yozing.
2. Kalitni saqlab qo'ying: 6-bosqichda Vercel'ga ham yoziladi.
3. Keyingi bosqich — 6 (sayt: kirish, kabinet, yozilish tugmalari). Boshlaymizmi?
```
