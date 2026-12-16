# Stage 7: Admin panel (`/admin`) and statistics

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`. Needs stage 6 done
> (staff log in through the bot). Start only after the owner's "ha". First load `superpowers:writing-plans`, write the plan to
> `docs/superpowers/plans/2026-MM-DD-bosqich-07.md`, then execute it. Two parts, each ending in its own commit:
> **Part A** admin, **Part B** statistics.

> **Owner (2026-12-15), from stage 3's UX review:** when delivery is switched off in the admin (`deliveryEnabled` =
> false in `/api/site-config`), the checkout still shows "Yetkazib beriş" and the customer learns it only after submit.
> Fix it here: show the owner variants 4A (hide the button) / 4B (greyed button + "Yetkaziş vaqtincha işlamayapti")
> and remind him of this note.

## Goal
Jaxa (owner), his manager and each master manage the site from a phone, with no password: they log in through the bot
(stage 6) and the `staff` table gives the role. Everything the site shows comes from here: masters, services, works,
products, categories, bundles, courses, settings, the site's numbers. Orders, course applications and reviews are handled
here. Every change is written to `audit_log`. Photos are uploaded, converted to WebP in two sizes and stripped of EXIF.
Part B adds an owner-only statistics page.

## In scope
`web/obsidian-ice-design/admin/` page, `/api/admin/*`, roles and their tests, uploads to S3, audit log, order status
workflow (with stock restore), review moderation, staff management, catalog cache refresh, statistics.

## Out of scope
Real data entry (stage 8). Tilmoch "Translate" button (optional idea, later — ask). Online payments (10). Livops (9).

## Read first
- `CLAUDE.md`; `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` §2, §4 (old stage 2 = this admin, old stage 7 = statistics).
- Server: `models.py` (all tables), `routes/`, `services/pricing.py` (bundle price rule), `services/notify.py`,
  `services/ratelimit.py`, `security.py` (`safe_url`), stage-6 auth (`sessions`, `/api/me` role).
- Site: `DESIGN_HANDOFF.md`, `styles/*.css` (tokens to reuse), `js/safe.js`, `data/i18n.js` (`CAPS()`), `js/app.js` (how
  cards look: the admin should feel like the same product).
- `promptlar/ilhom/admin-geosales-dashboard.md` — the owner's admin look reference (orders table, tabs, badges).

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`sayt-dizayn` + `design-taste-frontend` (admin look, variants), `supabase-postgres-best-practices`,
`api-and-interface-design`, `security-review` + `claude-security:claude-security`, `audit-suite:audit-as-ux-eng` and
`audit-suite:audit-as-a11y-eng`, `dataviz` (Part B charts).

## Roles (the source of truth; one parametrised test covers every row × role)
| Area | owner | manager | master |
|---|---|---|---|
| Staff (add/remove, roles) | ✅ | ❌ | ❌ |
| Settings (address, phone, hours, map, Instagram, delivery fee/threshold, legal facts for oferta/maxfiylik (`settings.legal`, owner's wish 2026-12-14), card for transfers (`settings.payment_card`, owner's wish 2026-12-16), site numbers, `notify_lang`) | ✅ | ❌ | ❌ |
| Products, categories, bundles, stock, MXIK fields | ✅ | ✅ | ❌ |
| Orders (view incl. contact, change status) | ✅ | ✅ | ❌ |
| Course applications | ✅ | ✅ | ❌ |
| Courses | ✅ | ✅ | ❌ |
| Masters: any master | ✅ | ❌ | ❌ |
| Masters: own profile, own services/prices, own works | ✅ | ❌ | ✅ (only where `staff.master_id` = that master) |
| Reviews: reply / hide | ✅ | ✅ | own master's reviews only |
| Statistics | ✅ | ❌ | ❌ |
| Audit log (read) | ✅ | ❌ | ❌ |
Customers and anonymous users: every `/api/admin/*` → `401`/`403`. Nobody can edit review texts, ratings, or the
`sample` flag of real content without the owner.

## API contract (`/api/admin/*`, JSON, `Origin == SITE_URL`, session cookie, role check in one dependency)
`require_role(*roles, master_scope: bool = False)` — a FastAPI dependency returning `StaffContext(staff_id, role,
master_id)`; every route declares it (a test walks the app's routes and fails if one under `/api/admin` lacks it).
- Collections: `GET /api/admin/{masters|products|categories|bundles|courses|works}` (list, includes inactive),
  `POST` (create), `PATCH /{id}` (partial, must send `updatedAt`; mismatch → `409 stale`), `DELETE /{id}` = set
  `active=false` (no hard delete; hard delete only by the owner with a confirm step, and never for rows referenced by orders).
- Multilingual fields are sent as `{qq, uz, ru, en}`; empty strings allowed; the API stores trimmed text, max lengths per
  field (name 80, description 600, bio 600); Uzbek stays as typed (the page shows it).
- Bundles: the admin sends items + `discountPct`; the price shown in the form comes from `GET /api/admin/bundles/{id}/price`
  using the same `services/pricing.py` rule. No price field accepted.
  **Stage 5 note:** cancelling an order returns bundle stock by the bundle's *current* composition
  (`services/order_status.py`). Before bundle items become editable, snapshot the composition per order line (e.g.
  `order_items.parts jsonb`) and return stock from that snapshot.
- Products: `mxikCode` (17 digits or empty), `packageCode`, `vatPercent` (0–100 or empty) editable now (needed for stage 10).
- Orders: `GET /api/admin/orders?status=&q=` (q = number or last 4 phone digits), `GET /{number}` (with contact),
  `POST /{number}/status` {to}. Allowed transitions: `new→preparing→ready→delivered`, any non-final → `cancelled`.
  `cancelled` restores stock (same transaction) and sets the cash payment to `cancelled`; `delivered` sets
  `payment_status='paid'` and the cash payment `paid` with `performed_at`. Each change → outbox `order_status`.
- Course applications: list, `POST /{id}/status` {to: contacted|enrolled|rejected}.
- Reviews: list (with hidden), `POST /{id}/reply` {text ≤ 600}, `POST /{id}/hide` {hidden: bool}.
- Staff (owner): `GET /api/admin/staff`, `GET /api/admin/staff/candidates` (customers who logged in during the last 7 days:
  name + masked phone, so the owner can pick someone without typing Telegram ids), `POST` {customerId, role, masterId?},
  `PATCH /{id}`, `DELETE /{id}` (deactivate; the last active owner cannot be removed).
- Settings (owner): `GET/PUT /api/admin/settings/{key}` with a JSON schema per key; `map` = {lat −90..90, lon −180..180};
  `instagram` must be `https://instagram.com/<name>` or `https://www.instagram.com/<name>`; phone `+998XXXXXXXXX`.
  `delivery.fee` = integer so'm >= 0 or null (null = "narxi kelishiladi"); `legal` = the keys stage 3 created
  (business name, owner form, address, tax id, contact phone), each a short string or null (null = visible `[...]`).
  `payment_card` (owner's wish 2026-12-16) = {number: 16 digits, holder: short text} or null (null = card transfer
  off, cash only). It replaces the env vars `PAY_CARD_NUMBER` / `PAY_CARD_HOLDER` of stage 5b: `site-config.card` reads
  the setting first and falls back to the env vars; a change shows on the site without a restart. Audit-log every change
  (old and new last 4 digits only); confirm before saving ("Mijozlar shu kartaga pul o'tkazadi").
- Uploads: `POST /api/admin/media` multipart, field `file`, ≤ 4 MB (Vercel's request limit is 4.5 MB: the admin page
  downsizes on the client first with canvas to max 2400 px JPEG q 0.9); server opens with Pillow (`Image.open` +
  `verify()`, then reopen), rejects anything Pillow can't read or > 40 MP, applies `ImageOps.exif_transpose`, saves WebP
  480 px and 1600 px wide (quality 82) WITHOUT EXIF/ICC, keys `media/YYYY/MM/<uuid4>-480.webp` / `-1600.webp`, uploads with
  boto3 (`ContentType=image/webp`, `CacheControl=public, max-age=31536000, immutable`) → `{"key": "...", "url480": "...",
  "url1600": "..."}`. Rate limit 30 uploads / 10 min per staff. Files the DB no longer references are listed by a
  maintenance script (no auto-delete).
- Audit: every successful write inserts `audit_log(staff_id, action, entity, entity_id, diff)` in the same transaction;
  `diff` = changed fields only, with phone/name/address values replaced by `"***"`.
- After any catalog write, bump a `settings.catalog_version` row so `/api/catalog`'s ETag changes; keep `s-maxage=60`.
  Regenerate `data/catalog.snapshot.json` only via the script (document: before each release).

## Admin page (Part A front-end)
- **Owner's reference (2026-12-14):** `promptlar/ilhom/admin-geosales-dashboard.md` (a React/Tailwind "GeoSales Order
  Dashboard"). At the start of this stage tell the owner "siz bergan GeoSales namunasi shu bosqich uchun" and make one
  of the variants follow it. Rebuild its ideas in plain HTML/JS (no React/Tailwind/shadcn), see the notes in that file.
- Show 2–3 look variants first (390 px, qq + uz): Obsidian Ice tokens, big buttons, bottom tab bar on phones
  (Buyurtmalar · Katalog · Ustalar · Sozlamalar · Ko'proq), list → detail sheets, sticky save bar.
- Files: `admin/index.html`, `js/admin/*.js` (one module per area), `styles/admin.css`. Same CSP; no new third-party code.
  `noindex` + `X-Robots-Tag: noindex`; linked from nowhere on the public site.
- Language: the admin UI in qq/uz/ru (staff choice, saved via `PATCH /api/me`); content forms show 4 language tabs, qq first.
- Every text rendered with `textContent`; image previews via `safeUrl()`. Unsaved changes warn before leaving.
- An order notification's button (`/admin/#orders/<number>`) opens that order directly after login.

## Product 360° view from a short video (owner's decision, 2026-12-15)
Why: products come in many shapes (shampoo bottles differ), and the product's face must stay sharp. Template 3D shapes
cannot follow every shape; AI image-to-3D blurs labels and costs money per product. A real 360° photo spin gives both.
- **Admin form:** a "360° video" field on the product. The admin films 8–10 s on a phone while the product turns once
  (by hand or on a turntable) and picks the video. A short Uzbek hint shows how (plain background, product in the middle,
  one full turn).
- **Frames are made in the admin's browser**, the video is never uploaded (Vercel 4.5 MB limit, privacy): `<video>` +
  canvas; the admin marks the start and end of one full turn with two sliders and sees a preview spin before saving;
  36 frames evenly over that range, centre-square crop, 1000 px and 600 px WebP (`canvas.toBlob('image/webp', 0.85)`).
- **Upload:** `POST /api/admin/media/spin` multipart, exactly 36 frames per size, each ≤ 300 KB; the server re-opens every
  frame with Pillow (same checks as photos), strips EXIF, stores `spin/<uuid4>/<size>/00.webp … 35.webp` in the bucket and
  saves `{count, base}` on the product (`product_media` row kind `spin`; migration if the kind check needs it). Old spins
  are listed by the maintenance script, not auto-deleted.
- **Public site (product modal):** if the product has a spin → 360° viewer: drag/swipe turns it, inertia, arrow keys,
  first frame at once and the rest lazily after the modal opens (600 px on phones, 1000 px on desktop), one short
  auto-turn hint unless `prefers-reduced-motion`. No spin → the 2–3 photos as a gallery.
- The current generic Three.js product viewer (`js/product-3d.js`, code-drawn shapes per category): the owner has seen it,
  so **ask him before removing it**; until then it stays as the fallback when a product has neither spin nor photos.
- Variants first: 2–3 looks of the viewer (390 px, qq + uz).
- Tests: `test_media.py::test_spin_needs_36_frames_each_size`, `::test_spin_frames_reencoded_without_exif`,
  `::test_spin_rejects_big_or_non_image_frames`; `tests/site/test_product_spin.py`: dragging changes the frame, arrow keys
  work, a product without a spin shows its photos, 0 CSP violations.
- Phone checks: the spin turns smoothly on a mid-range phone; frames for one product ≤ ~1.5 MB at 600 px.

## Part B: statistics (owner only)
- `GET /api/admin/stats?range=day|week|month` (Tashkent calendar boundaries, computed in SQL with
  `AT TIME ZONE 'Asia/Tashkent'`): revenue = Σ `total` of `delivered` orders; orders count by status; average order;
  top 5 products by quantity; low stock (`stock_count <= settings.low_stock_threshold`, default 3); page views; booking
  clicks per master; course applications count. Aggregates only, no personal data. Index what the queries need
  (`EXPLAIN` the three heaviest queries and paste the plans into the plan file).
- Page: number tiles + one bar chart (revenue per day) + two small lists, `dataviz` rules, readable at 360 px.

## Security rules
Role check on every admin route (enforced by test); master scope enforced in SQL (`WHERE master_id = :ctx_master_id`), never
by hiding buttons. Server-side prices (bundle price computed). `safe_url()` on every stored URL/key; uploads only through
Pillow re-encode (never store the original bytes). Origin + JSON checks (multipart only for `/media`). No PII in logs or
`audit_log` diffs. S3 keys from env only. Optimistic locking against lost updates.

## Tests to write and run
- `server/tests/test_admin_roles.py::test_matrix[...]` — every endpoint × {anon, customer, master(own), master(other),
  manager, owner} → expected status from the table above; `::test_every_admin_route_has_require_role`.
- `server/tests/test_admin_catalog.py`: create/edit/deactivate product → `/api/catalog` changes and ETag changes;
  `test_stale_update_409`; `test_bundle_price_never_accepted`; `test_mxik_validation`; `test_master_cannot_touch_other_master`;
  `test_inactive_hidden_from_public`.
- `server/tests/test_admin_orders.py`: transitions table (allowed/denied), `test_cancel_restores_stock`,
  `test_delivered_marks_paid`, `test_status_change_enqueues_notify`, `test_search_by_last4`.
- `server/tests/test_admin_staff.py`: `test_cannot_remove_last_owner`, `test_candidates_masked_phone`.
- `server/tests/test_media.py`: `test_webp_two_sizes`, `test_exif_gps_removed` (fixture JPEG with GPS → output has no EXIF),
  `test_rejects_svg_and_html_and_polyglot`, `test_rejects_over_4mb`, `test_rejects_40mp_bomb` (S3 mocked with `moto` or a stub).
- `server/tests/test_audit.py`: `test_every_write_audited`, `test_audit_masks_personal_fields`.
- `server/tests/test_reviews_admin.py`: `test_reply_and_hide`, `test_review_text_not_editable`.
- `server/tests/test_stats.py` (Part B): fixed fixture orders across a Tashkent midnight → day/week/month numbers exact;
  `test_stats_owner_only`.
- `tests/site/test_admin.py` (Playwright, staff session fixture): add a product with a photo → it appears on the public page;
  change an order status; master sees only his own profile.

## Phone checks
360/390/412 px for every admin screen (lists, forms with 4 language tabs, photo upload, order detail, stats): no horizontal
overflow, taps ≥ 44 px, inputs ≥ 16 px, the save bar not hidden by the keyboard (test at ~500 px height), 0 console errors,
0 CSP violations, qq + uz screenshots. The owner tries it on his own phone before Part A is called done.

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; copy-ready PowerShell. Short, plain Uzbek (Latin); "Siz nima qilasiz:".
- **Needs his explicit "ha" first, each time:** push to `v2-dizayn` (= live), the S3 bucket/keys (Supabase Storage bucket
  `media`, public read), any account, money, skill installs, deleting data.
- **Visual changes:** 2–3 variants first; never remove content he has seen without asking.
- **Facts:** no invented phones, addresses, prices, ratings, reviews.
- **Secrets:** names only (`S3_*`); he types values into `.env` / Vercel himself.
- **Security:** server-side prices; `safeUrl()`/`safe_url()`; escaping; CSP; no personal data in logs; integer so'm; UTC.
- **Personal-data law:** test data only on Vercel/Supabase.
- **Site look:** Obsidian Ice; no `backdrop-filter`; no CSS uppercase (`CAPS()`); 2026 Uzbek alphabet on public pages.
- **One session per folder;** **Git:** branch `bosqich/07-admin-panel-statistika`; Part A and Part B separate commits;
  fast-forward locally; push only after "ha".
- **Version:** this stage releases site version **0.9.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `0.9.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 0.9.0 — ...`), and tag the final commit `git tag -a v0.9.0 -m "..."`. A later small fix to this stage is `0.9.1`, `0.9.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
Admin look pick; "ha" for the `media` bucket and its keys typed into Vercel; the manager and real masters log in once
through the bot so he can add them as staff; a phone test.

## Definition of done
`VERSION` = `0.9.0` and tag `v0.9.0` on the final commit; Part A: the owner adds a product with a photo from his phone and sees it on the site; a master cannot edit another master
(test); the role matrix test is green; uploads strip EXIF; every write audited. Part B: stats correct on fixtures and
owner-only. All tests green; phone checks passed; commits; `HISOBOT.md` `## 2026-MM-DD — 7-bosqich: admin panel`;
`CLAUDE.md` status; stage 7 ✅ in the overview.

## Final message to the owner
```
7-bosqich tayyor ✅
- Admin panel: <sayt>/admin. Parol yo'q — bot orqali kirasiz.
- Siz (egasi): hammasi. Menejer: buyurtmalar, arizalar, tovarlar. Usta: faqat o'z profili, narxlari va ishlari.
- Tovarga 8–10 soniyalik video yuklansa, saytda u barmoq bilan 360° aylanadi.
- Telefondan tovar, usta, kurs, rasm qo'shish mumkin. Rasm o'zi kichrayadi, joylashuv ma'lumoti o'chiriladi.
- Buyurtma holatini o'zgartirasiz (bekor qilinsa, qoldiq qaytadi). Kim nimani o'zgartirgani yozib boriladi.
- Statistika: tushum, buyurtmalar, eng ko'p sotilgan, kam qolgan tovarlar, ustalar bo'yicha bosishlar.
Testlar: <N> ta, yashil.

Siz nima qilasiz:
1. Telefoningizdan /admin ga kirib, bitta sinov tovar qo'shing.
2. Menejer va ustalar bir marta botdan saytga kirsin — keyin ularni "Xodimlar"da qo'shasiz.
3. Keyingi bosqich — 8 (haqiqiy ma'lumot, matnlar, tekshiruv, Jaxaga ko'rsatish). Boshlaymizmi?
```
