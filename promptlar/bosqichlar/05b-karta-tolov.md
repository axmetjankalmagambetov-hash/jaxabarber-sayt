# Stage 5b: Card transfer payment with a receipt (chek)

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Needs stage 5 (sales bot, live on Livops since 2026-12-16).
> Plan: `docs/superpowers/plans/2026-12-16-bosqich-05b.md`. Version **0.7.0** (later stages shift: login 0.8.0,
> admin 0.9.0, quality 0.10.0, Livops/domain 1.0.0).

## Owner decisions (2026-12-16)
- Variant **A**: the receipt is attached **on the site** during checkout (not sent to the bot later).
- Receipt is **required** for card transfer: "Yuborish" stays disabled until a picture is attached.
- **Both** payment ways stay: "Kartaga o'tkazish" and "Naqd / joyida" (today's behaviour).

## Customer flow
1. Checkout form gets a payment choice: card transfer / cash on pickup or delivery.
2. Card transfer shows: card number (with a "Nusxalash" copy button), card holder name, the exact total to pay,
   one line "O'tkazib, chek rasmini qo'shing", and a picture field (camera or gallery).
3. Submit sends the order and the receipt in **one request**; an order with card transfer never exists without its receipt.
4. "Rahmat" view says the receipt is being checked; the Telegram follow button stays (variant C).

## Staff flow (sales bot)
1. New card order: the order message (as today, plus a line "💳 Kartaga o'tkazma — chek tekshirilmoqda") and the
   receipt photo right under it, to every active staff member.
2. Buttons while the payment is being checked: "✅ Pul keldi" / "❌ Pul kelmadi" (second confirm, like cancel).
3. "Pul keldi" → payment paid, then the normal status buttons (Qabul qilindi → Tayyor → Topshirildi).
   "Pul kelmadi" → order cancelled, stock returned, payment cancelled.
4. Linked customers get "To'lov tasdiqlandi" / "To'lov topilmadi, buyurtma bekor qilindi" in their language.

## Data and settings
- `PAY_CARD_NUMBER`, `PAY_CARD_HOLDER`: env names; the owner types the values into Livops (stage 7 admin moves them
  to settings). Empty card number = the card option is hidden (cash only), nothing breaks.
- Migration 0006: provider `card_transfer`; order payment status `checking`; table `payment_receipts`.
- The receipt is stored only until it reaches Telegram; then only Telegram's `file_id` is kept (bytes removed).
  No bucket, no extra cost.

## Security rules
Receipt: JPEG/PNG/WebP only, ≤ 8 MB, checked by decoding (not by name), at most 40 megapixels, re-encoded to JPEG
≤ 1600 px (metadata dropped). Same Origin + JSON guard and rate limit as orders; the body limit is raised only for
`POST /api/orders`. Never log names, phones, card numbers or images. Price stays server-side: the amount shown is
the server's total. Staff re-check on every button. No new `innerHTML` with data. CSP unchanged.

## Phone checks
360/390/412 px, qq + uz: payment choice, copy button, picture from camera and gallery (Android Chrome, iPhone
Safari), submit disabled without picture, Rahmat text; the owner's phone: card order → message + photo in ≤ 10 s,
"Pul keldi" / "Pul kelmadi" work, customer message arrives.

## Done
VERSION 0.7.0 + tag `v0.7.0`; tests green (local + CI); owner's real test order with a receipt seen in Telegram;
`HISOBOT.md` `## YYYY-MM-DD — 0.7.0 — 5b-bosqich: karta orqali to'lov`; `CLAUDE.md` status; overview table.
