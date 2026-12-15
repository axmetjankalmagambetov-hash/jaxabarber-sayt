# Stage 5: Sales bot (inside the site's API server)

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`.
> Needs stage 3 (orders, `notify_outbox`) and stage 2's Livops API server running (the bot needs a long-running process
> and a public HTTPS address for its webhook). Start only after the owner's "ha". First load `superpowers:writing-plans`,
> write the plan to `docs/superpowers/plans/2026-MM-DD-bosqich-05.md`, then execute it.

## Owner decisions (2026-12-15)
- Shop orders and course leads go to a **separate sales bot**, not `nawbet_bot` (the manager sees all sales in one place;
  `nawbet_bot` only gets visitors who press "book a master").
- The sales bot lives **inside the site's FastAPI server** (`server/jaxa_api`), same database, no extra server or cost.
- Site login (stage 6) also goes through **this** bot, so `nawbet_bot` needs no login bridge.
- Staff get: new-order messages, **status buttons**, course-lead messages, an open-orders list.
- Customers get status messages **if they are linked to the bot** (logged in, or followed the order from "Rahmat").

## Goal
1. A new order or course lead reaches the owner and manager in Telegram within seconds (from the stage-3 outbox).
2. Staff change the order status with buttons under the message; every staff copy of the message updates.
3. `/buyurtmalar` lists open orders; `/arizalar` lists new course leads.
4. A customer linked to the bot gets "Qabul qilindi / Tayyor / Yetkazildi / Bekor qilindi" messages in his language.
5. Nobody but active staff sees customer data; nobody can fake Telegram updates.

## In scope
Telegram webhook route, Bot API client (plain `httpx`, no framework needed; the plan may pick `aiogram` if it is clearly
simpler), outbox sender loop, staff invite, status buttons with stock return on cancel, lists, customer follow link,
texts, tests, BotFather setup guide for the owner.

## Out of scope
Site login and cabinet (stage 6 adds `/start login_<token>` and `/kod` to this same bot). Admin panel (7). Payments (10).
Any change in `nawbet_bot`.

## Read first
`CLAUDE.md`; `server/jaxa_api/models.py` (`Staff`, `Customer`, `Order`, `OrderContact`, `OrderItem`, `Payment`,
`CourseApplication`, `NotifyOutbox`), `services/orders.py` (stock reservation: cancel must undo it the same way),
`routes/guard.py`, `main.py` (lifespan: where the sender loop starts), `config.py`, migration `0004`.

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`api-and-interface-design`, `supabase-postgres-best-practices`, `security-review`, `design:ux-copy` (bot texts).

## Environment (names only; the owner types the values into Livops)
`SALES_BOT_TOKEN` (from BotFather), `SALES_BOT_USERNAME`, `TG_WEBHOOK_SECRET` (random, ≥ 32 chars; sent by Telegram in
`X-Telegram-Bot-Api-Secret-Token`), `API_PUBLIC_URL` (the API's https origin), `OWNER_TG_ID` (the first owner; others are
invited from the bot). Token missing → the bot is OFF: the webhook route answers 404, the outbox just waits (orders keep
working).

## Data (migration `0005_sales_bot`)
- `tg_messages(id, kind text CHECK in ('order','course_application'), ref_id bigint, chat_id bigint, message_id bigint,
  created_at)` — every staff copy of a notification, so a status change edits all of them; unique (`kind`,`ref_id`,`chat_id`).
- `staff_invites(id, token_hash text unique, role text CHECK in ('manager','owner'), created_by bigint, created_at,
  expires_at, used_at null)` — 24 h, single use.
- `order_follows(id, order_id, token_hash text unique, created_at)` — the "follow in Telegram" token (see task 6).
- `tg_updates(update_id bigint primary key, seen_at)` — Telegram retries a webhook; one update is handled once.
- `orders.status_changed_at`, `course_applications.status_changed_at` (timestamptz null).
- Owner seed: on startup, if `OWNER_TG_ID` is set and no active owner exists, insert `staff(tg_id, role='owner')`.

## Tasks
1. **Bot API client** `services/telegram.py`: `send_message`, `edit_message_text`, `answer_callback_query`,
   `set_webhook` (with `secret_token`, `allowed_updates=["message","callback_query"]`); 5 s timeout; plain text (no
   `parse_mode`), inline keyboards only; returns typed results; treats 403 (user blocked the bot) as "skip", 429 as
   "retry after".
2. **Webhook** `POST /api/tg/webhook`: check the secret header with `hmac.compare_digest` (403 otherwise), body ≤ 64 KB,
   drop already-seen `update_id`, route `message` / `callback_query`, always answer 200 fast (errors logged by type only).
   `set_webhook` is a script the owner runs once (`server/scripts/set_webhook.py`, after his "ha"), not done at startup.
3. **Sender loop** (asyncio task in the lifespan): every 5 s take due `notify_outbox` rows with `FOR UPDATE SKIP LOCKED`,
   render, send to every active owner/manager, store `tg_messages`, mark `sent`; failures `tries+1`, backoff 1, 5, 30,
   120 min, `failed` after 5. The customer's request never waits for Telegram.
4. **Messages to staff** (variants first, uz + qq; staff language = setting `staff_lang`, default `uz`):
   order: number, time, items × qty, total, pickup/delivery + address, comment, name, phone (Telegram makes it tappable),
   status line. Course lead: course, name, phone, language, status. Contacts are read from `order_contacts` at send time
   (the outbox payload has ids only, keep it so).
5. **Status buttons** (callback data `o:<order_id>:<status>` / `c:<app_id>:<status>`, ≤ 64 bytes):
   order `new → preparing ("Qabul qilindi") → ready ("Tayyor") → delivered ("Topshirildi")`; "Bekor qilish" from any
   state but `delivered`, with a second confirm button. Every press: re-check the presser is active staff, then a
   conditional `UPDATE … WHERE status = :expected` (two managers pressing at once: one wins, the other sees the fresh
   state). Cancel returns reserved stock in the same transaction (mirror of the stage-3 reservation) and sets the payment
   `cancelled`; `delivered` sets the cash payment `paid`. After a change: edit every staff copy, write `audit_log`
   (actor tg id, old → new), enqueue `order_status` for the customer. Course lead: `contacted / enrolled / rejected`.
6. **Customer link** (variants first for the "Rahmat" button): the "Rahmat" view gets "Telegram'da kuzatish" →
   `https://t.me/<SALES_BOT_USERNAME>?start=o_<token>` (token 32 random url-safe chars, only its hash stored, made at
   order creation and returned once with the order). `/start o_<token>` → find or create `customers` by Telegram id, set
   `orders.customer_id` if empty, reply with the order's current status. Logged-in orders (stage 6) are linked already.
   `order_status` messages go only to linked customers, in the order's language (qq/uz/ru/en), no other order data.
7. **Lists:** `/buyurtmalar` (open orders: number, status, total, pickup/delivery; buttons open each one),
   `/arizalar` (new leads). Staff only; others get the normal greeting.
8. **Staff invite:** owner sends `/xodim` → the bot gives a one-time link `start=staff_<token>` (role manager, 24 h); the
   new manager opens it → `staff` row. `/xodimlar` lists staff with a "O'chirish" button (owner only, confirm step).
9. **Plain `/start`:** customer greeting with a "Do'konni ochish" button (`SITE_URL`), languages by Telegram locale.
10. **Owner guide** (Uzbek, in `HISOBOT.md`): create the bot in BotFather (his "ha", he does it), name/username ideas,
    where to type the env values in Livops, how to run `set_webhook.py`, how to invite the manager.

## Security rules
Webhook secret header (constant time); handled-once updates; staff re-check on every command and button; customers never
see other orders; callback data carries ids only and is validated (ints, known status); plain-text messages (no HTML
injection from names/comments); never log names, phones, addresses, message texts, tokens; tokens stored hashed;
`audit_log` for every status change; the bot token only in Livops env.

## Tests to write and run
- `server/tests/test_telegram_webhook.py`: `test_webhook_rejects_wrong_secret`, `test_webhook_off_without_token`,
  `test_duplicate_update_handled_once`, `test_body_too_big`.
- `server/tests/test_sales_notify.py`: `test_render_order_has_number_items_total_contact`,
  `test_sender_marks_sent_and_stores_messages`, `test_sender_backoff_and_failed_after_5`, `test_blocked_staff_skipped`,
  `test_order_request_succeeds_when_telegram_down`.
- `server/tests/test_status_buttons.py` (DB): `test_staff_moves_new_to_preparing`, `test_non_staff_press_rejected`,
  `test_double_press_one_wins`, `test_cancel_returns_stock_and_cancels_payment`, `test_delivered_marks_payment_paid`,
  `test_cannot_cancel_delivered`, `test_audit_log_written`, `test_customer_status_message_only_when_linked`.
- `server/tests/test_follow_and_invite.py` (DB): `test_follow_link_links_customer`, `test_follow_token_wrong_or_reused`,
  `test_invite_single_use_and_expires`, `test_only_owner_invites_and_removes`.
- Site test: "Rahmat" shows the follow button with the bot link (stubbed API), CSP unchanged.
- Local `pytest -q` green; DB tests on CI (`test-*` push after his "ha").

## Phone checks
The owner on his phone: a test order → message in his Telegram in ≤ 10 s; buttons change the status and the message;
cancel asks twice; `/buyurtmalar`; the follow link from "Rahmat" → status messages arrive. Site: the "Rahmat" view at
360/390/412 px, qq + uz, 0 CSP violations.

## Standing rules
Owner: non-technical, Windows, no Docker; short plain Uzbek; "Siz nima qilasiz:". His "ha" each time for: BotFather bot,
Livops env, push, `set_webhook.py`. Visual changes and client-facing bot texts: 2–3 variants first. No invented facts.
Secrets: names only. No new `innerHTML` with data. Branch `bosqich/05-sotuv-boti`. Version **0.6.0** (`VERSION`,
`HISOBOT.md` heading, `git tag -a v0.6.0`); fixes 0.6.1…; tags local, push after "ha".

## What the owner must provide
A bot from BotFather (name and username are his pick) and its token typed into Livops; his Telegram id (`OWNER_TG_ID`;
the guide shows how to get it); the manager's phone for the invite test; variant picks (staff message, "Rahmat" button,
customer texts); "ha" to push.

## Definition of done
`VERSION` = `0.6.0`, tag `v0.6.0`; a test order reaches the owner's Telegram; buttons work with stock return on cancel;
leads arrive; customer status messages work for a linked order; all tests green (local + CI); `HISOBOT.md`
`## YYYY-MM-DD — 0.6.0 — 5-bosqich: sotuv boti`; `CLAUDE.md` status; stage 5 ✅ in the overview.

## Final message to the owner
```
5-bosqich tayyor ✅
- Yangi buyurtma va kurs arizasi sotuv botiga keladi: sizga va menejerga.
- Xabar tagidagi tugmalar: Qabul qilindi → Tayyor → Topshirildi, yoki Bekor (bekor qilinsa tovar omborga qaytadi).
- /buyurtmalar — ochiq buyurtmalar, /arizalar — yangi arizalar. Menejerni /xodim bilan qo'shasiz.
- Mijoz "Rahmat" oynasidan botga ulansa, buyurtmasi holatini Telegram'da oladi.
Testlar: <N> ta, yashil.

Siz nima qilasiz:
1. Sinov buyurtmasi bering — Telegram'ga xabar keladimi, tugmalar ishlaydimi, ko'ring.
2. Menejerga /xodim havolasini yuboring.
3. Keyingi bosqich — 6 (kirish, kabinet, yozilish tugmalari). Boshlaymizmi?
```
