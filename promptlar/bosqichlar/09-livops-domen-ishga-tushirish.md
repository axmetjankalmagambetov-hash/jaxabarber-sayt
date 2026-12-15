# Stage 9: Move to Livops (Tashkent), own domain, launch

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`. Needs stage 8 done
> AND Jaxa's approval recorded in `HISOBOT.md`. Start only after the owner's "ha". First load `superpowers:writing-plans`,
> write the plan to `docs/superpowers/plans/2026-MM-DD-bosqich-09.md`, then execute it.
> **Every paid or account step below needs its own explicit "ha" from the owner, with the price shown first.**

## Goal
The site + API run on Livops (servers in Tashkent, which satisfies the Uzbek personal-data law) on Jaxa's own domain with
HTTPS. Postgres and the image bucket are on Livops. The catalog, settings and staff move over; test customers, orders,
applications, sessions and reviews do NOT. The bot points to the new address. Real orders start here. Backups and alerts
are on. Vercel becomes a redirect (or stays a demo, as the owner decides).

## In scope
Livops project (`python` preset), Postgres, bucket, env, background loop for notifications and cleanup, data copy,
images copy, domain + DNS + HTTPS, bot settings, smoke tests on production, backups/monitoring, Vercel redirect, Supabase
shutdown (with his "ha"), docs.

## Out of scope
Click/Payme (stage 10). The AI assistant (separate project; it will use `/api/health` and the read-only role made here).
New features or visual changes.

## Read first
- `CLAUDE.md`; `docs/ISHGA-TUSHIRISH-TEKSHIRUV.md` (stage 8 launch checklist); `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md`
  §3 (limits, data law), §4 stage 9, §8 (costs); `promptlar/JAXABARBER-AI-YORDAMCHI.md` (only: it needs `/api/health` and a
  read-only DB user).
- `server/` (config names, `static_site.py`, `security.py` headers, `services/notify.py`, `services/ratelimit.py`
  `TRUSTED_IP_HEADER`), `server/requirements.txt`, `vercel.json`.
- Bot repo (read only): `docs/11-SITE-BRIDGE.md`, `DEPLOY.md` (env name `SITE_SHARED_SECRET`, visited check only).
- Sales bot (site stage 5): after the domain move, re-run `server/scripts/set_webhook.py` with the new `API_PUBLIC_URL`.
- The LivOps connector tools' own descriptions before calling them: `list_presets`, `create_project`, `create_database`,
  `create_database_readonly`, `create_bucket`, `set_bucket_public`, `set_bucket_cors`, `wire_services`, `set_variables`,
  `deploy`, `get_deploy_log`, `get_logs`, `add_domain`, `verify_domain`, `set_domain_redirect`, `list_backups`,
  `get_telegram_link`, `get_billing_summary`, `get_balance`.

## Skills and tools to load
`superpowers:writing-plans`, `superpowers:verification-before-completion`, `supabase-postgres-best-practices` (dump/restore,
sequences, roles), `security-review` (production config), `oddiy-tushuntir` (to explain DNS and the cutover to the owner
in plain Uzbek), the **LivOps connector**.

## Tasks

### Task 1: Prices and plan (no spending yet)
Read current prices/balance from Livops (`get_billing_summary`, `get_balance`) and present one short Uzbek table: Python
server (256 MB), Postgres 1 GB, bucket 5 GB, domain (yearly, from the registrar he picks). Confirm the region is Tashkent.
Ask: deploy branch (recommended: merge `v2-dizayn` into `master` and deploy `master`), domain name, registrar, Vercel's
future (redirect to the domain, recommended / keep as demo).

### Task 2: Make the code Livops-ready (commit before creating anything)
- Root `requirements.txt` = `-r server/requirements.txt` (the preset installs the root file; py311 image — run the tests on
  3.11 too).
- Serve command (set on the Livops project):
  `.venv/bin/python -m alembic -c server/alembic.ini upgrade head && exec .venv/bin/python -m uvicorn jaxa_api.main:app --app-dir server --host 0.0.0.0 --port ${PORT:-3000} --proxy-headers`
  with env `SERVE_STATIC=1`, so the same FastAPI app serves `web/obsidian-ice-design` with the stage-2 headers.
- Engine: when `APP_ENV=production` use a small real pool (size 5, overflow 5) instead of `NullPool`; keep
  `statement_cache_size` default (no pgbouncer). Test both settings.
- Background loop (FastAPI lifespan, only when `BACKGROUND_JOBS=1`): every 30 s `notify.flush()`; every 10 min delete
  expired `login_requests`, `login_codes`, `rate_limits` > 1 day, revoked/expired `sessions` > 30 days.
  Errors are caught and logged by type; the loop never dies. Tests with a fake clock.
- `TRUSTED_IP_HEADER`: find which header Livops' proxy sets (log header NAMES once on a test request, never values),
  set it in env; test the rate limiter key with it.
- Turn off the test guard: `APP_ENV=production` hides the test notices and ignores `TEST_TG_IDS`.
- Non-superuser DB access: the app connects with the Livops-provided app user; the read-only role (`jaxa_readonly`,
  migration 0002) gets a LOGIN user via `create_database_readonly` for the future AI assistant (no PII tables).

### Task 3: Create the Livops services (each after its own "ha")
`create_project` (preset `python`, name `jaxabarber`, repo/branch as decided, serve command above) → `create_database`
(Postgres 16, 1 GB) → `create_bucket` (`jaxabarber-media`, public read for `media/*` only; CORS: GET from the site origin) →
`wire_services` so `DATABASE_URL` and the `S3_*` values are injected by Livops (secrets never pass through chat). Non-secret
env through `set_variables` after he approves the list: `APP_ENV=production`, `SERVE_STATIC=1`, `BACKGROUND_JOBS=1`,
`SITE_URL=https://<domain>`, `BOT_API_URL`, `BOT_USERNAME`, `S3_PUBLIC_BASE_URL`, `TRUSTED_IP_HEADER`. Secrets typed by
the owner in the Livops dashboard: `SESSION_SECRET` (new), `BOT_SHARED_SECRET` (NEW production value; the old test one is
retired). Give him the generator command: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

### Task 4: Data and images
- Schema on Livops via Alembic (the serve command runs it on first deploy).
- Copy ONLY these tables, data-only, from Supabase (`DATABASE_URL_DIRECT`) to Livops, in FK order, inside one transaction:
  `categories, masters, master_services, master_works, products, product_media, bundles, bundle_items, courses, settings,
  staff` (staff `tg_id`s are needed for admin; staff rows referencing nothing else). Use
  `pg_dump --data-only --column-inserts --table=… ` then `psql` (or a small Python copier
  `server/scripts/copy_catalog.py --from <env> --to <env>` that also resets identity sequences with `setval`).
  Do NOT copy: `customers, order_contacts, orders, order_items, payments, course_applications, addresses, favorites,
  reviews, events, sessions, login_requests, login_codes, rate_limits, notify_outbox, audit_log`.
  The owner runs the commands that touch the databases (copy-ready PowerShell), or you run them after his "ha".
- Images: `server/scripts/copy_bucket.py` (boto3, source and destination from two env prefixes, copies `media/` keys,
  skips existing, prints counts only). Seeded `./assets/...` paths need nothing.
- Verify: row counts per copied table equal; `/api/catalog` on Livops (temporary Livops URL) equals Supabase's
  (same `version` hash after regenerating with the same data); every image URL returns 200.

### Task 5: Domain and HTTPS
Owner buys the domain at the registrar he chose (his account, his payment). Then `add_domain` (apex + `www`) → give him the
exact DNS records in a copy-ready Uzbek checklist (explain with `oddiy-tushuntir`) → `verify_domain` → HTTPS active →
`set_domain_redirect` `www` → apex. Update `SITE_URL`. HSTS stays `max-age=31536000` (no preload yet).

### Task 6: Bot switch (bot repo values only; no bot code)
The owner updates in the bot's Livops env: `SITE_URL=https://<domain>`, `SITE_SHARED_SECRET` = the new production
secret; restart the bot. (Bot code is unchanged; if a bot change turns out necessary, stop and open a bot-repo session.)

### Task 7: Production smoke test (run `docs/ISHGA-TUSHIRISH-TEKSHIRUV.md`)
On the domain, on the owner's phone and a desktop: page + 4 languages; `/api/health` 200; headers (CSP, HSTS); login via
bot (link and code); a real order by the owner (pickup, cash) → Telegram message to owner and manager → admin sets
`cancelled` → stock restored; course application; booking button opens the bot; admin roles with the three real
accounts; 360/390/412 px checks; error logs clean (`get_logs`).

### Task 8: Cutover and safety nets
- Vercel (after his "ha"): replace `web/obsidian-ice-design/vercel.json` with a permanent redirect of every path to
  `https://<domain>/$1` (or keep the demo with `noindex` if he chose that). Remove the Supabase env vars from Vercel.
- Backups: confirm Livops daily backups exist (`list_backups`); write the restore steps into
  `docs/ISHGA-TUSHIRISH-TEKSHIRUV.md`; take one manual `pg_dump` to his PC as a first offline copy (command for him).
- Alerts: `get_telegram_link` so Livops deploy/down alerts reach his Telegram; note that the AI assistant project will
  watch `/api/health` later.
- Supabase: after 7 days without problems and his "ha", delete the test project (it holds test personal data); until then
  it stays paused/unused.
- SEO: remove `noindex` only if no sample content is active (the stage-8 test decides); submit the sitemap in Google Search
  Console and Yandex Webmaster (his accounts; give steps).

## Security rules
Secrets only in Livops env (owner-typed or injected by `wire_services`); new production secrets (session, bridge); test
secrets retired. Server-side prices; URL checks; escaping; CSP; no PII in logs (check production logs once); data law:
real customer data exists only on Livops from now on; test PII never copied and later deleted with Supabase. Least
privilege: app user without superuser; read-only role without PII tables.

## Tests to write and run
- `server/tests/test_production_config.py`: `test_pool_settings_by_env`, `test_docs_disabled_in_production`,
  `test_test_guard_off_in_production`.
- `server/tests/test_background.py`: `test_loop_flushes_and_cleans`, `test_loop_survives_exceptions`.
- `server/tests/test_copy_catalog.py` (DB, two schemas or two DBs on CI): `test_copies_only_whitelist`,
  `test_sequences_reset`, `test_counts_match`.
- Full suite on Python 3.11 and the CI Python; Playwright suite against the Livops URL (read-only tests only).

## Phone checks
On the real domain: 360, 390, 412 px in qq and uz; Telegram in-app browser; login from the phone; 0 console errors,
0 CSP violations, no horizontal overflow.

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; he runs server and database commands himself (copy-ready PowerShell).
  Short, plain Uzbek (Latin); "Siz nima qilasiz:".
- **Needs his explicit "ha" first, each time:** every Livops service (price shown), the domain purchase (he pays), DNS
  changes, env changes, the deploy, the Vercel redirect, deleting Supabase, merging into `master`.
- **Visual changes:** none; never remove content he has seen without asking.
- **Facts:** no invented phones, addresses, prices.
- **Secrets:** names only; values typed by him or injected by `wire_services`.
- **Security:** as above.
- **One session per folder;** bot changes only in a bot-repo session.
- **Git:** branch `bosqich/09-livops`; merge per his decision; push only after "ha".
- **Version:** this stage releases site version **1.0.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `1.0.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 1.0.0 — ...`), and tag the final commit `git tag -a v1.0.0 -m "..."`. A later small fix to this stage is `1.0.1`, `1.0.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
"ha" for each paid service and the deploy; the domain (bought by him) and DNS changes at his registrar; the new secrets
typed into Livops and the bot env; the real test order on his phone; decisions on Vercel and Supabase.

## Definition of done
`VERSION` = `1.0.0` and tag `v1.0.0` on the final commit; The site works at `https://<domain>` from Livops; a real order goes into the Livops DB and to Telegram; login, booking,
admin and roles work in production; only catalog/settings/staff were copied (counts in `HISOBOT.md`); backups and alerts
on; Vercel redirects (or is a noindex demo); all tests green; commit; `HISOBOT.md` `## 2026-MM-DD — 9-bosqich: Livops'da
ishga tushdi`; `CLAUDE.md` rewritten "Live" section (Livops project, domain, deploy = push to the chosen branch, only with
his OK); stage 9 ✅ in the overview.

## Final message to the owner
```
9-bosqich tayyor ✅ Sayt ishga tushdi: https://<domen>
- Sayt, server, baza va rasmlar Livops'da (Toshkent) — shaxsiy ma'lumotlar qonuniga mos.
- Katalog, sozlamalar va xodimlar ko'chdi. Sinov buyurtmalari va sinov mijozlari ko'chmadi (toza boshlandi).
- Sinov: haqiqiy buyurtma → Telegram xabar → admin → bekor qilish — hammasi ishladi.
- Har kuni zaxira nusxa olinadi, sayt to'xtasa Livops Telegram'ga xabar beradi.
- Oylik xarajat: ~<summa> so'm + domen yiliga <summa>.
- jaxabarber.vercel.app endi <yangi manzilga yo'naltiradi / namuna bo'lib qoldi>.

Siz nima qilasiz:
1. Jaxaga yangi manzilni bering, Instagram va botdagi havolani yangilang.
2. 7 kundan keyin: eski sinov bazasini (Supabase) o'chirishga "ha" deysizmi?
3. Click/Payme uchun Jaxaning hujjatlari (YaTT/MChJ, shartnomalar) tayyor bo'lganda ayting — 10-bosqich.
```
