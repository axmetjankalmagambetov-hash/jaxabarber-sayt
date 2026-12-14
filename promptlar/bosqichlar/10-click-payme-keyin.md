# Stage 10 (LATER): Online payment with Payme and Click

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`.
> **Only after stage 9 is live on Jaxa's own domain AND Jaxa has signed merchant contracts.** Start only after the owner's
> "ha". First load `superpowers:writing-plans`, write the plan to `docs/superpowers/plans/2026-MM-DD-bosqich-10.md`.

## Goal
Customers can pay an order online with Payme or Click. The amount always comes from the server's order total; a payment is
never counted twice; cancellations and refunds update the order correctly; receipts carry the products' MXIK (IKPU) codes.
Cash/card on the spot keeps working unchanged.

## Prerequisites (check them first; stop and tell the owner what is missing)
- From Jaxa: YaTT or MChJ, bank account, signed merchant contracts with Payme and Click, sandbox (test) credentials, and
  the tax data for every product: MXIK code (17 digits), package code, VAT percent.
- Code from stage 1 (verify it exists, do not recreate): `payments` table (`provider`, `amount`, `status`,
  `provider_txn_id`, `provider_state`, `payload`, `performed_at`, `cancelled_at`, `cancel_reason`, unique
  (`provider`,`provider_txn_id`)), `orders.payment_method`, `orders.payment_status`, `products.mxik_code`,
  `package_code`, `vat_percent` (editable in admin since stage 7).
- The site runs on HTTPS on its own domain (stage 9): both providers call our server.

## In scope
Payme Merchant API endpoint, Click SHOP API endpoints, checkout choice "Payme / Click / joyida", payment status in the
cabinet and admin, sandbox certification, refund/cancel handling, reconciliation report.

## Out of scope
Subscriptions, saved cards, partial payments, other providers. Any skill installation (the only skill found for this had 5
installs: not used). Work only from the official documentation.

## Read first
- Official docs (read them in full, do not rely on memory): Payme Merchant API (developer.help.paycom.uz), Click SHOP API
  (docs.click.uz). Record the exact versions/dates read in the plan file.
- `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` §5; `server/jaxa_api/models.py`, `services/pricing.py`, the order routes,
  `services/notify.py`, admin orders code, cabinet code.

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`api-and-interface-design`, `supabase-postgres-best-practices`, `security-review` + `claude-security:claude-security`.

## Contracts (verify every detail below against the official docs; where they differ, the docs win)
**Payme** — `POST /api/pay/payme`, JSON-RPC 2.0, HTTP Basic auth `Paycom:<PAYME_KEY>` (test key in sandbox), always HTTP 200
with `result` or `error {code, message {ru, uz, en}, data}`. Methods: `CheckPerformTransaction`, `CreateTransaction`,
`PerformTransaction`, `CancelTransaction`, `CheckTransaction`, `GetStatement`. Amounts in **tiyin** (so'm × 100).
Account field: `order_id` = our order number. Transaction states: 1 created, 2 performed, −1 cancelled before perform,
−2 cancelled after perform; creation timeout 12 h. `CheckPerformTransaction` returns `detail` with receipt items
(`title`, `price`, `count`, `code` = MXIK, `package_code`, `vat_percent`). Error codes to implement (check the list):
auth −32504, wrong amount −31001, transaction not found −31003, cannot cancel −31007, cannot perform −31008, order errors
−31050…−31099.

**Click** — `POST /api/pay/click/prepare` and `POST /api/pay/click/complete`, form-encoded fields `click_trans_id`,
`service_id`, `click_paydoc_id`, `merchant_trans_id` (our order number), `merchant_prepare_id` (complete only), `amount`,
`action` (0 prepare / 1 complete), `error`, `error_note`, `sign_time`, `sign_string` =
`md5(click_trans_id + service_id + CLICK_SECRET_KEY + merchant_trans_id + [merchant_prepare_id] + amount + action + sign_time)`.
Answer codes (check the list): 0 ok, −1 sign failed, −2 wrong amount, −4 already paid, −5 order not found, −6 transaction
not found, −9 cancelled. Amount in so'm (compare as integers after parsing the decimal string exactly).

Env (owner types): `PAYME_MERCHANT_ID`, `PAYME_KEY`, `PAYME_TEST_KEY`, `CLICK_SERVICE_ID`, `CLICK_MERCHANT_ID`,
`CLICK_SECRET_KEY`, `CLICK_MERCHANT_USER_ID`, `PAYMENTS_ENABLED` (off by default).

## Tasks (outline)
1. Read the docs; write the provider state machines into the plan; map each provider state to `payments.status` and
   `orders.payment_status` (`paid` only on perform/complete; `refunded` on a cancel after perform; stock is NOT restored by a
   payment cancel unless the order is also cancelled by staff).
2. `services/payments/payme.py` and `services/payments/click.py` as pure functions over a repository interface
   (`find_order(number)`, `find_payment(provider, txn_id)`, `save_payment(...)`), then thin FastAPI routes.
   All DB changes in one transaction with `SELECT … FOR UPDATE` on the order row.
3. Idempotency: the same provider transaction id repeated → the same answer, no second row; a second, different transaction
   for an already paid order → the provider's "already paid"/"cannot perform" error.
4. Checkout: payment choice (variants first, 2–3 at 390 px); for Payme/Click build the provider checkout URL from the
   server's order total; the "Rahmat" page and cabinet show the payment status; admin shows provider + transaction id.
5. Receipts: Payme `detail` items from `order_items` + product tax fields; refuse online payment for an order containing a
   product without `mxik_code` (show "joyida to'lash" only) until the owner fills it.
6. Reconciliation: owner-only admin page/CSV of payments by day (provider, amount, status) to compare with the providers'
   cabinets.
7. Sandbox: pass both providers' test suites (Payme sandbox at test.paycom.uz; Click test tools); save the results
   (screenshots/logs without personal data) in `docs/`. Production keys only after the providers approve.

## Security rules
Amount only from the server (`orders.total`), never from the client or URL; compare provider amounts exactly. Verify Payme
Basic auth and Click `sign_string` with constant-time compares before touching the DB. IP allow-lists if the providers
publish them (setting, not hard-coded). No card data ever touches our server. Log transaction ids and error codes only — no
names, phones. Secrets only in Livops env typed by the owner. `PAYMENTS_ENABLED=0` hides the online options instantly.

## Tests to write and run
- Payme: one test per method and per error code; `test_create_twice_same_id_idempotent`, `test_create_second_txn_for_paid_order_fails`,
  `test_wrong_amount_31001`, `test_bad_auth_32504`, `test_timeout_12h_cancels`, `test_cancel_after_perform_sets_refunded`,
  `test_get_statement_range`, `test_detail_items_have_mxik`.
- Click: `test_sign_ok_and_bad`, `test_prepare_then_complete`, `test_complete_twice_idempotent`, `test_amount_mismatch_minus2`,
  `test_already_paid_minus4`, `test_cancelled_minus9`.
- Concurrency: `test_parallel_perform_and_cancel_one_wins`.
- Site: Playwright checkout with each provider in sandbox mode (mock redirect), cabinet status, admin view.
- Full suite green.

## Phone checks
360/390/412 px: payment choice, redirect return page, "Rahmat" with status, cabinet, admin payment fields; inside Telegram's
in-app browser (provider redirects must come back); 0 console errors, 0 CSP violations (update `form-action`/`connect-src`
only for the providers' official hosts).

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; copy-ready PowerShell. Short, plain Uzbek (Latin); "Siz nima qilasiz:".
- **Needs his explicit "ha" first, each time:** deploy, enabling `PAYMENTS_ENABLED` in production, any account/contract
  step, any real-money test (use sandbox only unless he says otherwise), deleting data.
- **Visual changes:** 2–3 variants first; never remove content he has seen without asking (cash payment stays).
- **Facts:** no invented company details, tax codes or prices.
- **Secrets:** names only; he types values into Livops.
- **Security:** server-side amounts; URL checks; escaping; CSP; no personal data in logs; integer so'm (tiyin only at the
  Payme boundary); UTC.
- **One session per folder;** **Git:** branch `bosqich/10-click-payme`; push only after "ha".
- **Version:** this stage releases site version **2.1.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `2.1.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 2.1.0 — ...`), and tag the final commit `git tag -a v2.1.0 -m "..."`. A later small fix to this stage is `2.1.1`, `2.1.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
Jaxa's contracts, sandbox and production credentials (typed by him), MXIK/package/VAT data for every product, variant pick,
"ha" for enabling payments.

## Definition of done
`VERSION` = `2.1.0` and tag `v2.1.0` on the final commit; Both sandboxes passed; idempotency/amount/auth tests green; a small real payment and refund done by the owner after his
"ha"; reconciliation matches the providers' cabinets for that day; commit; `HISOBOT.md`
`## 2026-MM-DD — 10-bosqich: Click va Payme`; `CLAUDE.md` status; stage 10 ✅.

## Final message to the owner
```
10-bosqich tayyor ✅
- Mijoz buyurtmani Payme yoki Click orqali to'lay oladi. Joyida to'lash ham qoldi.
- Summani faqat server beradi; bitta to'lov ikki marta hisoblanmaydi; bekor qilish va qaytarish to'g'ri ishlaydi.
- Chekda har tovarning MXIK kodi bor. Payme va Click sinov (sandbox) testlaridan o'tdi.
- Kunlik to'lovlar ro'yxati admin panelda (Payme/Click kabineti bilan solishtirish uchun).

Siz nima qilasiz:
1. Kichik haqiqiy to'lov qilib, keyin qaytarib ko'ring.
2. Onlayn to'lovni yoqaymi? ("ha" yoki "yo'q")
```
