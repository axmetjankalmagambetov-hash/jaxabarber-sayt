# Stage 3: Shop, orders and course applications

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`. Needs stage 2 done.
> Start only after the owner's "ha". First load `superpowers:writing-plans`, write the task plan to
> `docs/superpowers/plans/2026-MM-DD-bosqich-03.md`, then execute it.

## Goal
A customer can place a real order from the site (no login needed): the cart survives a reload, the order form asks for
name, phone, pickup or delivery (+ address) and a comment, the server re-prices everything from the database, checks and
reserves stock, stores the order and its cash payment row, and shows a "Rahmat" page with the order number. A course
"Yozilish" sends a lead (name + phone). Offer (oferta) and privacy pages exist. Telegram notifications are written to an
outbox now and delivered from stage 6 (when the bot bridge exists).

## In scope
Cart persistence; checkout form and "Rahmat" view (variants first); `POST /api/orders`, `GET /api/orders/{number}`;
`POST /api/course-applications`; `notify_outbox`; test-mode notice; legal pages (drafts, owner approves the text);
personal-data consent on both forms.

## Out of scope
Delivery to Telegram (stage 6), order status changes by staff (stage 7 admin), login (6), online payment (stage 10).

## Read first
- `CLAUDE.md`; `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` §2 (to'lov, yetkazish), §3 (data law), §4 stage 3, §5.
- `web/obsidian-ice-design/js/app.js`: `state.cart`, `state.deliveryMethod`, `addToCart()`, `changeCartQty()`,
  `cartSubtotal()`, `getCartItemInfo()`, `renderCart()`, `handleTelegramCheckout()` (to be replaced), `renderCourseModal()`,
  `openCourseModal()`; `index.html` cart drawer and course modal markup; `data/i18n.js` `STRINGS[lang].cart`.
- `server/jaxa_api/models.py` (`orders`, `order_contacts`, `order_items`, `payments`, `course_applications`, `settings`),
  `services/ratelimit.py`, `security.py` from stages 1–2.

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`supabase-postgres-best-practices`, `api-and-interface-design`, `sayt-dizayn` + `design-taste-frontend` (form + thank-you
variants), `design:ux-copy` (labels, errors, consent text), `security-review`, `audit-suite:audit-as-ux-eng`.

## Owner decisions (ask with variants)
1. Checkout form placement and "Rahmat" view: 2–3 variants at 390 px (e.g. A: form as a second step inside the cart drawer;
   B: full-height sheet; C: separate `buyurtma.html` page). Screenshots in qq and uz.
2. Test-mode notice on forms while `APP_ENV=test` (Vercel): 2 variants of the wording/placement, e.g.
   "Sinov rejimi: bu buyurtma haqiqiy emas" (4 languages). Real customers must not leave real data on the test site.
3. Delivery fee: he gives the number (stays `null` until then → delivery shows "narxi kelishiladi" and the fee is 0 in
   totals; do NOT invent a fee). Free-delivery threshold stays 200 000 from `settings.delivery`.
4. Legal pages: you draft `oferta.html` and `maxfiylik.html` from his real facts only (business name, owner form, address);
   missing facts stay as visible `[...]` placeholders and the pages are `noindex` until he approves the text.

## Data / API contract
Migration `0004_notify_outbox`: `notify_outbox(id, kind text CHECK in ('order_new','course_application','order_status'),
payload jsonb, status text CHECK in ('pending','sent','failed') default 'pending', tries int default 0, next_try_at
timestamptz default now(), last_error text null, created_at, sent_at null)`; index on (`status`,`next_try_at`).
Payload holds ids and numbers only (order id/number, total, item count) — contact data is read at send time from
`order_contacts`, so the outbox carries no personal data.

`POST /api/orders` (JSON, `Content-Type: application/json` required, `Origin` must equal `SITE_URL`):
```json
{ "items": [{"kind": "product", "id": "carbon-shampoo", "qty": 2}, {"kind": "bundle", "id": "bundle-fade-styling", "qty": 1}],
  "customer": {"name": "Ali", "phone": "+998 90 123 45 67"},
  "delivery": {"method": "pickup"} | {"method": "delivery", "address": "…"},
  "comment": "…", "lang": "qq", "consent": true, "idempotencyKey": "<uuid v4 from the browser>" }
```
- Ids are slugs. Any `price`/`total` field in the body is ignored (and a test proves it).
- Validation → `422 {"error": "validation", "fields": {"phone": "format"}}`: 1–30 items, qty 1–20, name 2–60 chars
  (letters, spaces, `'ʻʼ-`), phone normalised to `+998XXXXXXXXX` (exactly 9 digits after 998), address 5–200 chars when
  delivery, comment ≤ 500, `lang` in qq/uz/ru/en, `consent` must be true, unknown/inactive slug → `422 item_unavailable`.
- Pricing in `server/jaxa_api/services/pricing.py`:
  `async def price_cart(session, items: list[CartItem], method: str) -> PricedCart` where `PricedCart` has
  `lines: list[PricedLine(kind, ref_id, title: dict, unit_price, qty, line_total)]`, `subtotal`, `discount_total`,
  `delivery_fee`, `total`. Product unit price = `products.price`; bundle unit price = the stage-1 bundle rule;
  `discount_total` = Σ (bundle originalPrice − price) × qty; delivery fee = `settings.delivery.fee` (null → 0) when
  method = delivery and `subtotal < free_threshold`, else 0. One function used by both the endpoint and the tests.
- Stock, in ONE transaction: for every product (bundles expand to their products × qty) run
  `UPDATE products SET stock_count = stock_count - :q WHERE id = :id AND stock_count >= :q AND active`; any zero-row update
  → rollback → `409 {"error": "out_of_stock", "items": ["<slug>"]}`.
- Then insert `orders` (`number` from `order_number_seq` formatted `JB-%05d`, `payment_method='cash'`,
  `payment_status='unpaid'`), `order_contacts`, `order_items` (title snapshot), `payments(provider='cash',
  amount=total, status='pending')`, `notify_outbox(kind='order_new')`.
- Idempotency: same `idempotencyKey` again → `200` with the first order (no second stock change); different body with the
  same key → `409 idempotency_conflict`.
- Rate limit: 5 orders / 10 min per client key → `429 {"error": "rate_limited", "retryAfter": s}`.
- Response `201 {"number": "JB-00042", "viewToken": "<random 32 bytes urlsafe>", "total": 248000, "subtotal": …,
  "deliveryFee": …, "discountTotal": …, "items": [...], "status": "new"}`; only `sha256(viewToken)` is stored.
- `GET /api/orders/{number}?t=<viewToken>` → order without contact data (`404` for a wrong token — same answer as a missing
  order, constant-time compare). `Cache-Control: no-store`.

`POST /api/course-applications` `{courseId, name, phone, comment?, lang, consent, idempotencyKey}` → `201 {"ok": true}`;
same validation and rate limit (3 / 10 min); writes `course_applications(status='new')` + outbox `course_application`.

## Front-end tasks
- Cart persistence: `localStorage['jb_cart_v1'] = [{kind, id, qty}]` only (no prices, no names); on load, items no longer in
  the catalog are dropped with a toast; prices always from the current catalog; favourites stay local until stage 6.
- Replace `handleTelegramCheckout()` with the chosen form flow: client-side validation mirrors the server rules (same
  messages from `data/i18n.js`, 4 languages), the submit button disables while sending, network error → retry keeps the
  same `idempotencyKey`, `409 out_of_stock` → mark the lines and refresh the catalog, success → "Rahmat" view with the
  number and a "Buyurtmani ko'rish" link `?order=JB-00042&t=…` (token kept in `sessionStorage`, not in analytics).
- The cart total shown before submit is labelled as preliminary; the "Rahmat" view shows the server's numbers.
- Course modal: "Yozilish" opens the lead form (name, phone, consent) instead of `t.me/jaxa_barber`.
- Consent checkbox text links to `maxfiylik.html`; both legal pages in 4 languages, Obsidian Ice styles, linked from the footer.

## Security rules
Server-side pricing only (`price_cart`); client prices ignored. Origin + JSON content-type check on every POST (CSRF).
Escape every echoed value; `safeUrl()` for links. Phones and names never in logs, outbox payloads or URLs (the view token
is not personal data). `.env` only for secrets. Personal-data law: while `APP_ENV=test` the forms show the test notice;
stage 9 does NOT migrate orders, contacts or applications.

## Tests to write and run
- `server/tests/test_pricing.py`: `test_product_line`, `test_bundle_price_and_discount_total`,
  `test_delivery_fee_below_threshold`, `test_free_delivery_at_threshold` (subtotal == 200 000 → fee 0),
  `test_null_fee_means_zero`, `test_pickup_never_charges`.
- `server/tests/test_orders.py` (DB): `test_client_price_ignored` (body with `"price": 1` → server total),
  `test_out_of_stock_rolls_back_everything` (two lines, second fails → first stock unchanged, no order row),
  `test_concurrent_last_item` (two parallel orders for stock 1 → one 201, one 409),
  `test_idempotent_retry_returns_same_order`, `test_idempotency_conflict`, `test_phone_normalisation[...]`,
  `test_rejects_bad_origin`, `test_rejects_form_encoded_body`, `test_rate_limit_429`,
  `test_order_view_needs_token` (wrong token → 404, no contact fields in the right-token response),
  `test_payment_row_cash_pending`, `test_outbox_payload_has_no_personal_data`.
- `server/tests/test_course_applications.py`: happy path, validation, rate limit, outbox row.
- `tests/site/test_checkout.py` (Playwright on FastAPI static + test DB): `test_cart_survives_reload`,
  `test_order_happy_path_shows_number`, `test_validation_messages_in_uz_and_ru`, `test_double_click_creates_one_order`,
  `test_out_of_stock_message`, `test_course_lead_form`, `test_test_mode_notice_visible_when_app_env_test`.
- All earlier tests green.

## Phone checks
360/390/412 px: the cart drawer + form + "Rahmat" view and the course form fit without horizontal scroll, keyboard does
not hide the submit button (check with the on-screen keyboard height simulated by a smaller viewport height ~ 500 px),
inputs ≥ 16 px font (no iOS zoom), taps ≥ 44 px, `inputmode="tel"` and `autocomplete="tel"` on the phone field,
0 console errors, 0 CSP violations. Screens in qq and uz.

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; copy-ready PowerShell. Short, plain Uzbek (Latin); "Siz nima qilasiz:".
- **Needs his explicit "ha" first, each time:** push to `v2-dizayn` (= live), Vercel env/settings, accounts, money,
  skill installs, deleting data.
- **Visual changes:** 2–3 variants first (390 px, qq + uz); never remove content he has seen (the Telegram checkout text
  disappears only because he approves the new form; ask explicitly).
- **Facts:** no invented phones, addresses, delivery fee, company details in legal pages.
- **Secrets:** names only; he types values himself.
- **Security:** server-side prices; `safeUrl()`; escaping; CSP; no personal data in logs; integer so'm; UTC.
- **Personal-data law:** test site shows the test notice; real customers only on Livops (stage 9).
- **Site look:** Obsidian Ice; no `backdrop-filter`; no CSS uppercase (`CAPS()`); qq default; 4 languages; 2026 Uzbek alphabet.
- **One session per folder;** **Git:** branch `bosqich/03-dokon-buyurtmalar`; fast-forward locally; push only after "ha".
- **Version:** this stage releases site version **0.5.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `0.5.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 0.5.0 — ...`), and tag the final commit `git tag -a v0.5.0 -m "..."`. A later small fix to this stage is `0.5.1`, `0.5.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
Picks for the form/"Rahmat" variants and the test notice; the delivery fee (or "keyin"); real facts for the legal pages and
approval of their text; "ha" to push.

## Definition of done
`VERSION` = `0.5.0` and tag `v0.5.0` on the final commit; A test order on the test site lands in the DB with correct server totals, stock reserved, cash payment row and outbox row;
the price-tampering, stock-race and idempotency tests pass; course leads stored; legal pages linked (noindex until approved);
phone checks passed; all tests green; commit; `HISOBOT.md` `## 2026-MM-DD — 3-bosqich: do'kon va buyurtmalar`;
`CLAUDE.md` status; stage 3 ✅ in the overview.

## Final message to the owner
```
3-bosqich tayyor ✅
- Savat endi sahifa yangilanganda yo'qolmaydi.
- Buyurtma formasi ishlaydi: ism, telefon, olib ketish yoki yetkazish. Narxni server o'zi hisoblaydi — mijoz narxni o'zgartira olmaydi.
- Buyurtmaga raqam beriladi (masalan JB-00001), "Rahmat" sahifasi chiqadi. Tovar qoldig'i avtomatik kamayadi.
- Kurslarga ariza qoldirish ishlaydi. Oferta va maxfiylik sahifalari tayyor (matnni siz tasdiqlaysiz).
- Telegram'ga xabar 6-bosqichda ulanadi (hozir xabarlar navbatda saqlanadi).
Testlar: <N> ta, yashil.

Siz nima qilasiz:
1. Sinov buyurtmasi berib ko'ring (sinov rejimi yozuvi ko'rinadi).
2. Oferta va maxfiylik matnidagi [...] joylarini to'ldirib bering.
3. Keyingi bosqich — 4 (bot: yozilish havolalari, bot papkasida). Boshlaymizmi?
```
