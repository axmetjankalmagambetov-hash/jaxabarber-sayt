# Stage 1: Server foundation (database + read API)

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`. Needs stage 0 done.
> Start only after the owner's "ha". First load `superpowers:writing-plans`, write the task plan to
> `docs/superpowers/plans/2026-MM-DD-bosqich-01.md`, then execute it.

## Goal
A Python API (FastAPI + SQLAlchemy 2 async + asyncpg + Alembic + boto3, the Navbat bot's stack) on plain PostgreSQL
(Supabase used only as "a Postgres + an S3 endpoint", no Supabase Auth, no RLS), holding every table the later stages need,
including the payment preparation. The data now hard-coded in `web/obsidian-ice-design/data/catalog.js` is seeded into
the database with its `sample` flags. `GET /api/catalog` returns it in the same shape as `catalog.js`. The site itself is
NOT switched yet and looks exactly the same.

## In scope
Layout and Vercel wiring decision, config, models, first Alembic migrations, seed, `GET /api/health`, `GET /api/catalog`,
read-only DB role for the future AI assistant, DB test setup, local run.

## Out of scope
The site reading from the API, CSP (stage 2). Orders (3). Login (6). Admin and uploads (7). Supabase Auth, RLS, Supabase
client libraries, Edge Functions. The AI assistant itself.

## Read first
- `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` §2, §3 (architecture, Vercel/Supabase limits, data law), §4 stage 1, §5, §10.
- `web/obsidian-ice-design/data/catalog.js` (all exports: `SALON_INFO`, `HIGHLIGHTS`, `WHY_US`, `MASTERS`,
  `WORK_CATEGORIES`, `PORTFOLIO_WORKS`, `BUNDLES`, `HAIR_TYPES`, `SHOP_CATEGORIES`, `SHOP_COLLECTIONS`, `PRODUCTS`,
  `COURSES`, `formatPrice`) and how `js/app.js` reads them.
- `CLAUDE.md`, `vercel.json` (site folder). Bot for style only: `../barbershop_nawbet_bot/nawbet_bot/app/db/models.py`,
  `migrations/`, `.github/workflows/tests.yml` (do not edit the bot).
- Vercel docs on Python/FastAPI functions and Root Directory (use the Vercel connector's `search_vercel_documentation`).

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`supabase-postgres-best-practices` (BEFORE writing any table), `api-and-interface-design`, `security-review` (end of stage).
Optional: the official `supabase/agent-skills@supabase` skill (390K installs) — install only after the owner's "ha".

## Decisions to take with the owner (Task 1, one message)
1. **Supabase project:** create a free project (region: Frankfurt `eu-central-1`, name `jaxabarber-sinov`) — needs his "ha";
   creation through the Supabase connector (`get_cost` → `confirm_cost` → `create_project`) only after that.
   He then copies the connection strings and S3 keys into `.env` himself (you give the variable NAMES only).
2. **Where DB tests run** (his PC has no Docker): (A, recommended, same as the bot) GitHub Actions with a `postgres:16`
   service on pushes of `test-*` branches; add `"git": {"deploymentEnabled": {"test-*": false}}` to `vercel.json` so those
   pushes never deploy; (B) a portable PostgreSQL 16 zip in `.tools/pg16` (download ~300 MB, his "ha").
3. **Vercel wiring** (check the docs first, then recommend one): (A) keep Root Directory `web/obsidian-ice-design`, put the
   function entry inside it as `web/obsidian-ice-design/api/index.py` and vendor nothing else there — only if the docs
   confirm files outside the root (the `server/` package) are bundled; (B) change Root Directory to the repo root, add a
   root `vercel.json` (static output = `web/obsidian-ice-design`, function = `api/index.py`), which is a Vercel setting
   change (his "ha"). Either way `/api/*` must be same-origin with the site.

## Target layout (create)
```
server/
  requirements.txt            # runtime pins: fastapi, uvicorn[standard], sqlalchemy[asyncio]>=2, asyncpg, alembic,
                              # pydantic-settings, boto3, pillow (stage 7), httpx (stage 6); Python 3.11 compatible
  requirements-dev.txt        # pytest, pytest-asyncio, httpx
  alembic.ini
  migrations/                 # env.py async, versions/0001_initial.py, 0002_readonly_role.py
  jaxa_api/
    __init__.py
    main.py                   # create_app() -> FastAPI; module-level app = create_app()
    config.py                 # Settings (pydantic-settings), reads .env
    db.py                     # engine/sessionmaker; get_session() dependency
    models.py                 # all tables below
    i18n_text.py              # pick(text: dict | None, lang: str) -> str  (fallback lang -> qq -> uz -> "")
    serializers.py            # catalog_payload(session) -> dict  (catalog.js-compatible shape)
    routes/public.py          # /api/health, /api/catalog
  scripts/export_catalog.mjs  # node: imports ../web/obsidian-ice-design/data/catalog.js, prints JSON
  scripts/seed.py             # loads that JSON into an empty DB (idempotent: upsert by slug)
  tests/
api/index.py (or web/obsidian-ice-design/api/index.py, per decision 3)   # from jaxa_api.main import app
.env.example                  # NAMES only, no values
```
Python must run on 3.11 (Livops `python` preset image is py311): no 3.12-only syntax. Local run:
`.venv/Scripts/python -m uvicorn jaxa_api.main:app --app-dir server --port 8040`. Add a `jaxa-api` entry to the parent
folder's `.claude/launch.json` (do not touch the existing `sayt` entry).

## Config (env variable names; values only in `.env` / Vercel)
`APP_ENV` (`local` | `test` | `production`), `DATABASE_URL` (pooled, Supabase transaction pooler port 6543, used by the API),
`DATABASE_URL_DIRECT` (port 5432, used by Alembic and scripts), `S3_ENDPOINT_URL`, `S3_REGION`, `S3_BUCKET`,
`S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_PUBLIC_BASE_URL`, `SITE_URL`, `SESSION_SECRET`, `BOT_API_URL`,
`BOT_SHARED_SECRET`, `BOT_USERNAME`. Only `DATABASE_URL*` and `APP_ENV` are required in this stage; the rest may be empty.
Engine on serverless: `NullPool`, asyncpg `connect_args={"statement_cache_size": 0}` (pgbouncer transaction mode),
`pool_pre_ping` not needed with NullPool. A missing required variable fails fast with the variable NAME in the error.

## Data model (migration `0001_initial`)
Follow `supabase-postgres-best-practices`: `bigint generated always as identity` ids, `timestamptz` defaults `now()`,
`text` + CHECK constraints instead of Postgres enums (easier migrations), an index on every foreign key, money as `integer`
so'm (`CHECK (x >= 0)`), multilingual text as `jsonb` `{"qq","uz","ru","en"}` (`T` below). `sample boolean not null
default false` where catalog.js has `sample`. `sort integer not null default 0`, `active boolean not null default true`
on catalog tables. `created_at`, `updated_at` on every mutable table.

| Table | Columns (besides id / sort / active / timestamps) |
|---|---|
| `staff` | `tg_id bigint unique not null`, `name text`, `role text CHECK in ('owner','manager','master')`, `master_id → masters null` (required when role = master) |
| `customers` | `tg_id bigint unique not null`, `name text`, `phone text`, `lang text`, `last_login_at` |
| `masters` | `slug text unique`, `name text`, `sample`, `badge_type text`, `experience_years int`, `rating numeric(2,1) null`, `avatar text` (site path or S3 key), `monogram text`, `tint text`, `schedule text`, `role T`, `bio T`, `specialties jsonb {lang: [text]}`, `bot_slug text null` (stage 6 fills), `starting_price int null` |
| `master_services` | `master_id`, `name T`, `minutes int`, `price int`, `bot_service_id bigint null` |
| `categories` | `kind text CHECK in ('product','work')`, `slug text`, `name T`; unique (`kind`,`slug`) |
| `master_works` | `slug unique`, `master_id null`, `category_id`, `title T`, `image text`, `sample`, `product_id null` (shoppable tag) |
| `products` | `slug unique`, `category_id`, `collections text[]`, `hair_types text[]`, `sample`, `price int`, `old_price int null`, `stock_count int CHECK >= 0`, `volume text`, `tint text`, `image text`, `name T`, `description T`, `notes T`, **`mxik_code text null CHECK (mxik_code ~ '^[0-9]{17}$')`**, **`package_code text null`**, **`vat_percent smallint null CHECK 0..100`** |
| `product_media` | `product_id`, `kind text CHECK in ('front','back','gallery')`, `path text` |
| `bundles` | `slug unique`, `sample`, `discount_pct smallint CHECK 0..90`, `tint text`, `title T`, `subtitle T` (price is NOT stored: computed from items) |
| `bundle_items` | `bundle_id`, `product_id`, `qty int CHECK > 0`; pk (`bundle_id`,`product_id`) |
| `courses` | `slug unique`, `sample`, `mentor_master_id null`, `price int`, `old_price int null`, `lessons_count int`, `duration T`, `format T`, `level T`, `certificate bool`, `cover text`, `title T`, `description T`, `modules jsonb {lang: [text]}` |
| `course_applications` | `course_id`, `customer_id null`, `name text`, `phone text`, `comment text`, `lang text`, `status text CHECK in ('new','contacted','enrolled','rejected')` |
| `orders` | `number text unique` (`JB-00001`, from sequence `order_number_seq`), `customer_id null`, `status text CHECK in ('new','preparing','ready','delivered','cancelled')`, `delivery_method text CHECK in ('pickup','delivery')`, `subtotal int`, `discount_total int`, `delivery_fee int`, `total int`, **`payment_method text CHECK in ('cash','card_on_site','click','payme')` default 'cash'**, **`payment_status text CHECK in ('unpaid','paid','refunded','cancelled')` default 'unpaid'**, `lang text`, `comment text`, `view_token_hash text`, `idempotency_key text unique` |
| `order_contacts` | `order_id pk → orders`, `name text`, `phone text`, `address text null` (personal data kept OUT of `orders`) |
| `order_items` | `order_id`, `kind text CHECK in ('product','bundle')`, `product_id null`, `bundle_id null`, `title T` (snapshot), `unit_price int`, `qty int`, `line_total int` |
| `payments` | `order_id`, `provider text CHECK in ('cash','card_on_site','click','payme')`, `amount int` (so'm), `status text CHECK in ('pending','paid','cancelled','refunded')`, `provider_txn_id text null`, `provider_state int null`, `payload jsonb null`, `performed_at null`, `cancelled_at null`, `cancel_reason int null`; unique (`provider`,`provider_txn_id`) |
| `favorites` | `customer_id`, `product_id`; pk both |
| `addresses` | `customer_id`, `label text`, `text text` |
| `reviews` | `customer_id`, `target_kind text CHECK in ('master','product')`, `master_id null`, `product_id null`, `rating smallint CHECK 1..5`, `text text CHECK length <= 1000`, `reply text null`, `replied_by → staff null`, `hidden bool default false` |
| `events` | `kind text`, `master_id null`, `product_id null`, `path text`, `lang text` (NO ip, NO user id) |
| `settings` | `key text pk`, `value jsonb`, `updated_by → staff null`. Seed keys: `salon` {name, address T, phone null, map {lat, lon} null, instagram null, hours}, `delivery` {fee: null, free_threshold: 200000, enabled: true}, `highlights` (the `HIGHLIGHTS` array), `booking` {bot_username: null, default_slug: null} |
| `audit_log` | `staff_id null`, `action text`, `entity text`, `entity_id text`, `diff jsonb` |

Do not invent values: `delivery.fee`, `salon.phone`, `salon.map`, `salon.instagram` stay null until the owner gives them.
`WHY_US` stays in `catalog.js` (marketing copy, no admin editing).

Migration `0002_readonly_role`: `CREATE ROLE jaxa_readonly NOLOGIN`; `GRANT USAGE ON SCHEMA public`; `GRANT SELECT` only on
catalog and aggregate-safe tables (`masters`, `master_services`, `categories`, `master_works`, `products`, `product_media`,
`bundles`, `bundle_items`, `courses`, `orders`, `order_items`, `payments`, `events`, `settings`, `reviews`); NO select on
`customers`, `order_contacts`, `addresses`, `course_applications`, `staff`, `audit_log`. Give the owner the copy-ready SQL to
create a LOGIN user in that role with a password he chooses (he runs it in the Supabase SQL editor). Downgrade drops the role.

## API contract (this stage)
- `GET /api/health` → `200 {"ok": true, "db": "ok", "version": "<git sha or 'dev'>"}`; DB unreachable → `503 {"ok": false,
  "db": "down"}` within 3 s (statement timeout). No secrets, no hostnames in the body.
- `GET /api/catalog` → `200` JSON with exactly the catalog.js keys, camelCase, same field names as now:
  `{"salon": {...SALON_INFO}, "highlights": [...], "masters": [...], "workCategories": [...], "works": [...],
  "bundles": [...], "hairTypes": [...], "shopCategories": [...], "shopCollections": [...], "products": [...],
  "courses": [...], "version": "<hash of content>", "generatedAt": "<ISO UTC>"}`. All 4 languages included (the page
  switches language without refetching). Derived fields computed here: product `inStock = stock_count > 0`,
  `discountPct` from `old_price`, bundle `originalPrice` = Σ item price × qty, bundle `price` =
  `originalPrice × (100 − discount_pct) / 100` rounded to 1 000 so'm (state the rounding rule in a test), master
  `bookingUrl` = the current `SALON_INFO.bookingUrl` until stage 6. Only `active` rows. Headers: `ETag` = version,
  `Cache-Control: public, max-age=0, s-maxage=60, stale-while-revalidate=300`; `If-None-Match` → 304.
- Errors are JSON `{"error": "<code>"}` with a stable code; never a stack trace.

## Tasks (outline; detail them in your plan)
1. Decisions with the owner (above). Create `.env.example`; ask him to fill `.env`.
2. Skeleton: `config.py`, `db.py`, `main.py` with `/api/health`; test with `httpx.AsyncClient(app=...)`.
3. Models + `0001_initial` + `0002_readonly_role`; `alembic upgrade head` then `alembic downgrade base` then `upgrade head`
   on the test DB (both directions must work).
4. `scripts/export_catalog.mjs` + `scripts/seed.py` (idempotent: running it twice changes nothing; keeps `sample`).
5. `serializers.catalog_payload()` + `GET /api/catalog`; golden test: the payload equals the JSON exported from
   `catalog.js` for every field the site reads (allow only the documented derived-field differences).
6. Vercel entry (`api/index.py`) per decision 3; local run documented in `CLAUDE.md`. No push without "ha".
7. Run migrations on the Supabase test DB: give the owner the PowerShell command (or run it after his "ha"), then seed.

## Security rules
- `.env` and `.env.*` (except `.env.example`) in `.gitignore` before the first secret exists; verify with `git check-ignore`.
- DB user for the API: the Supabase `postgres` user is acceptable for the test phase only; note in `CLAUDE.md` that stage 9
  uses a non-superuser owner role. The read-only role never gets PII tables.
- No CORS (`/api` is same-origin). Request body limit 64 KB on these routes. Statement timeout 5 s.
- Server-side derived prices (bundle price is computed, never stored or taken from the client).
- No personal data in logs; log exception types. `APP_ENV=production` disables FastAPI docs (`/docs`, `/openapi.json`).

## Tests to write and run
- `server/tests/test_config.py::test_missing_database_url_names_the_variable`.
- `server/tests/test_health.py::test_health_ok`, `::test_health_db_down_returns_503_quickly` (bad URL, < 3.5 s).
- `server/tests/test_migrations.py::test_upgrade_downgrade_upgrade` (DB).
- `server/tests/test_seed.py::test_seed_is_idempotent` (counts equal after 2 runs: 3 masters, 6 works, 6 products,
  3 bundles, 3 courses) and `::test_sample_flags_kept` (Dawlet, Azamat `sample=true`, Jaxa `false`).
- `server/tests/test_catalog.py::test_catalog_matches_catalog_js`, `::test_bundle_price_rule`,
  `::test_inactive_rows_hidden`, `::test_etag_304`, `::test_mxik_code_check_rejects_16_digits` (DB).
- `server/tests/test_readonly_role.py::test_readonly_cannot_select_customers` (DB: `SET ROLE jaxa_readonly`, select
  from `customers` raises permission denied; select from `products` works).
- The existing `tests/` (site smoke tests) stay green.

## Phone checks
No visible change in this stage: run the stage-0 Playwright suite at 360/390/412 to prove the page is unchanged.

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; runs server commands himself (give copy-ready PowerShell). Short, plain
  Uzbek (Latin); "Siz nima qilasiz:" with 1–3 steps. Unclear → one short question.
- **Needs his explicit "ha" first, each time:** any deploy (`git push` to `v2-dizayn` = live), creating the Supabase
  project or any account/bucket/key, anything that costs money, installing a skill, changing Vercel/Supabase settings,
  deleting data.
- **Visual changes:** 2–3 variants first; never remove content he has seen without asking; samples stay tagged.
- **Facts:** no invented phone numbers, addresses, prices, ratings, reviews or company details.
- **Secrets:** names only; he types values into `.env` / Vercel himself; never print, log or commit them.
- **Security:** server-side prices; `safe_url()` for data URLs (stage 2 adds it); escape data text; CSP (stage 2);
  no personal data in logs; integer so'm; UTC.
- **Personal-data law:** Supabase/Vercel hold sample and test data only; real customers only on Livops (stage 9).
- **One session per folder;** never edit the bot repo here.
- **Git:** local branch `bosqich/01-server-asosi` from `v2-dizayn`; fast-forward locally at the end; no push without "ha".
- **Version:** this stage releases site version **0.3.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `0.3.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 0.3.0 — ...`), and tag the final commit `git tag -a v0.3.0 -m "..."`. A later small fix to this stage is `0.3.1`, `0.3.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
"ha" for the Supabase project; the `.env` values (he copies them from the Supabase dashboard); his choice for DB tests and
Vercel wiring; the read-only user's password (he sets it himself).

## Definition of done
`VERSION` = `0.3.0` and tag `v0.3.0` on the final commit; Migrations apply and roll back; seed idempotent; `/api/health` and `/api/catalog` work locally and against Supabase;
catalog golden test green; read-only role proven; all tests green (unit locally, DB tests where he chose); site unchanged;
commit; `HISOBOT.md` section `## 2026-MM-DD — 1-bosqich: server asosi`; `CLAUDE.md` "Current state" + run commands;
stage 1 ✅ in `JAXABARBER-BOSQICHLAR.md`.

## Final message to the owner
```
1-bosqich tayyor ✅
- Baza ochildi (Supabase, faqat sinov uchun) va saytdagi hamma ma'lumot unga ko'chdi: 3 usta, 6 ish, 6 tovar, 3 to'plam, 3 kurs.
- Server (API) bazadan katalogni beradi. Sayt hali eskicha ishlaydi — ko'zga hech narsa o'zgarmadi.
- Keyingi to'lovlar (Click/Payme) uchun joy hozirdan tayyor: to'lov jadvali va tovarlarda MXIK kodi maydoni.
- AI yordamchi uchun faqat o'qiy oladigan foydalanuvchi bor; u mijozlarning ismi va telefonini ko'ra olmaydi.
- Testlar: <N> ta, hammasi yashil.

Siz nima qilasiz:
1. Supabase'da o'qish foydalanuvchisiga parol qo'ying (buyruq pastda).
2. Keyingi bosqich — 2 (sayt serverdan o'qiydi + himoya). Boshlaymizmi?
```
