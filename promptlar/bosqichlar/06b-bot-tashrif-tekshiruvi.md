# Stage 6b (BOT REPO): Visit check for site reviews

> **Run this session in `D:\Proyektler\Barbershop\barbershop_nawbet_bot\nawbet_bot`** (own git, own rules in its
> `CLAUDE.md`). Never edit the site repo from here. Overview (site repo):
> `D:\Proyektler\Barbershop\JaxaBarber_sayt\promptlar\JAXABARBER-BOSQICHLAR.md`. Needs bot stage 4. Can run before or
> during site stage 6 (site stage 6 needs it only for master reviews). Start only after the owner's "ha". First load
> `superpowers:writing-plans`, write the plan to the bot repo's `docs/superpowers/plans/2026-MM-DD-sayt-06b.md`.

## Why this stage is small now (owner decision 2026-12-15)
Site login, order and lead notifications moved to the site's own **sales bot** (site stage 5, inside the site's server).
`nawbet_bot` keeps only booking. The site still needs one answer from it: **did this Telegram user really visit this
master?** — so only real clients can review a master. That one signed endpoint is this stage. (The old plan's login
bridge, `/kod` and `/site/notify` are dropped.)

## Goal
`POST /site/visited` {tgId, slug} → `{"visited": true|false}`: true when that Telegram user has at least one booking at
that business that ended as a completed visit. Nobody without the shared secret can call it.

## Contract (write it to `docs/11-SITE-BRIDGE.md` §2; site stage 6 copies it)
Secret: bot env `SITE_SHARED_SECRET` == site env `BOT_SHARED_SECRET` (≥ 32 chars, the owner generates and types it into
both: `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Missing or short → endpoint answers
`404 {"error":"off"}`.
Request: `POST`, `Content-Type: application/json`, body ≤ 8 KB, header `X-Signature: <hex HMAC-SHA256(secret, raw body)>`;
body `{"aud":"bot","ts":<unix s>,"nonce":"<32 hex>","tgId":<int>,"slug":"<business slug>"}`.
Checks in order: size (`413 big`) → signature, constant time (`403 auth`, plus `guard.note("site_auth", ip)`) → JSON
(`400 json`) → `aud == "bot"` (`403 aud`) → `|now − ts| ≤ 300` (`403 old`) → nonce unseen for 600 s (`409 replay`).
Answer `200 {"visited": bool}`; unknown slug → `{"visited": false}` (no "not found" leak). Rate limit 60/min.

## Tasks
1. `app/services/site_bridge.py`: `sign`, `verify`, `fresh`, `NonceCache` (in-memory, 600 s, bounded). Copy the HMAC +
   freshness pattern of `app/guard_api.py` / `app/services/guard_reports.py`.
2. `app/site_api.py` with `add_routes(app, factory, settings)`, registered next to `guard_api.add_routes` in `app/main.py`.
   The query goes through the existing booking/statistics services (no raw SQL in the handler), filtered by slug.
3. Config `SITE_SHARED_SECRET` (optional; startup warning without the value when short). Names in `DEPLOY.md` and
   `.env.example`.
4. Deploy: full unit suite, the repo's `.claude/agents/xavfsizlik-auditor.md`, owner's "ha", push `master`, check Livops
   deploy and logs, GitHub Actions DB tests green.

## Tests
`test_sign_verify_roundtrip`, `test_verify_rejects_tampered_body`, `test_missing_signature_403`, `test_wrong_aud_403`,
`test_stale_403`, `test_replay_409`, `test_too_big_413`, `test_off_without_secret_404`, `test_unknown_slug_false`,
`test_visited_true_false` (DB, GitHub Actions). Report the unit-test count.

## Security rules
HMAC on every call, constant-time compare, freshness, nonce cache, `aud` check; answers carry a boolean only; never log
Telegram ids with slugs; secret only in Livops env, typed by the owner.

## End of stage
Code + tests green, `docs/11-SITE-BRIDGE.md` §2, `CLAUDE.md` + `CLAUDE.uz.md` short state line, local commit, short Uzbek
section in `docs/CHANGELOG.uz.md`. Site `VERSION` unchanged. The site stage-6 session records this stage in the site's
`HISOBOT.md`.

## Final message to the owner
```
6b (bot) tayyor ✅
- Navbat boti saytga faqat bitta narsani aytadi: "bu mijoz shu ustaga kelganmi" — sharhni faqat haqiqiy mijoz qoldirishi uchun.
- Maxfiy kalit bilan himoyalangan, boshqa hech qanday ma'lumot bermaydi.
Testlar: <N> ta, yashil.

Siz nima qilasiz:
1. Maxfiy kalit yarating va Livops'da botga SITE_SHARED_SECRET qilib yozing (6-bosqichda saytga ham yoziladi).
```
