# Jaxa Barber — AI yordamchi (alohida loyiha, keyin batafsil)

> Holat: g'oya va xarajat taxmini (2026-12-14). Batafsil reja keyin, egasi bilan. Asosiy sayt rejasi: `JAXABARBER-ISHGA-TUSHIRISH-REJA.md`.

**Vazifasi:** egasi (va menejer) Telegram'da savol beradi: "bugun nechta buyurtma?", "qaysi tovar tugayapti?", "o'tgan hafta
qaysi usta ko'p bosildi?"; har kuni ertalab qisqa hisobot (savdo, xatolar, shubhali kirishlar); haftada bir marta chuqurroq
xavfsizlik tahlili (muvaffaqiyatsiz kirishlar, so'rovlar chegarasi oshishi, admin o'zgarishlari, server xatolari).
**Faqat o'qiydi va xabar beradi.** O'zi hech narsani o'zgartirmaydi: o'zgartirish kerak bo'lsa taklif qiladi, odam tasdiqlaydi.

**Qayerda ishlaydi (egasining qarori, 2026-12-14):** **alohida loyiha, alohida Telegram bot, alohida Livops xizmati.** Sababi: sayt yoki uning
serveri ishlamay qolsa ham AI ishlab tursin va buni egasiga darhol xabar qilsin.
- Saytni tashqaridan kuzatadi: har necha daqiqada `/api/health` va bosh sahifani tekshiradi; javob bo'lmasa — Telegram xabar.
- Bazaga faqat **o'qish huquqli** foydalanuvchi bilan ulanadi; baza ishlamasa, buni ham xabar qiladi.
- Sayt kodi bilan umumiy kodi yo'q (bot va sayt kabi alohida).
- Hosting: Livops bot xizmati ~19 000 so'm/oy (narx ro'yxati bo'yicha, aniqlanadi) — AI model xarajatidan tashqari.
- Batafsil keyin: qaysi tekshiruvlar, qancha tez-tez, kimga xabar, sayt o'chganda nima qila oladi.

**Qurish qoidalari (`agent-quramiz` skilli):** arzon model asosiy (Claude Haiku 5.5), kuchli model (Sonnet 5.5) faqat uzun murakkab
savolga; asboblar avval qisqa natija (son, xulosa) beradi; savolga ko'pi bilan 5 asbob chaqiruvi, 1 500 token javob; har savol
narxi logga yoziladi va oylik chegaradan oshsa egasiga xabar boradi; salomlashish va mavzudan tashqari savolga asbobsiz bir qatorda javob.

**Narxlar (OpenRouter, 2026-12-14, 1 mln token uchun):** Haiku 5.5 — kirish $0.10, chiqish $0.50; Sonnet 5.5 — kirish $2, chiqish $10.
Bir savol ≈ 21 000 kirish + 800 chiqish token (3 ta chaqiruv) → **Haiku ≈ $0.003, Sonnet ≈ $0.05.**
Kunlik hisobot ≈ $0.002 (Haiku). Haftalik xavfsizlik tahlili ≈ $0.13 (Sonnet).

| Variant | Savollar | Model | Oyiga ($) | Oyiga (so'm, 1$ ≈ 12 500 deb) |
|---|---|---|---|---|
| Kichik | kuniga 3 ta + kunlik hisobot | Haiku | ~$0.4 + haftalik tahlil $0.55 ≈ **$1** | ~12 000 |
| O'rta | kuniga 10 ta (20% Sonnet) + hisobot + haftalik tahlil | aralash | ≈ **$4.5** | ~56 000 |
| Katta | kuniga 30 ta (50% Sonnet) + kunlik Sonnet hisobot | aralash | ≈ **$26** | ~325 000 |

Taqqoslash: Navbat botidagi shunga o'xshash "Qo'riqchi" yordamchi (kuniga 1-2 savol) real o'lchovda oyiga ~6 000 so'm.
Bu jadval — reja uchun taxmin. Qurilgach 5-10 ta haqiqiy savol bilan o'lchanadi va mijozga haqiqiy raqam ko'rsatiladi.
Mijozga beriladigan narx = shu xarajat + sizning xizmat haqingiz (siz belgilaysiz). Oylik chegara (masalan $10) qo'yiladi, oshsa yordamchi
to'xtaydi va egasiga xabar boradi.

**Qachon:** sayt Livops'da ishga tushgandan keyin (statistika va loglar tayyor bo'lgach). Mijoz "ha" desa.

**Ixtiyoriy kengaytma:** saytda mijozlar uchun chat-yordamchi ("qaysi shampun quruq sochga?", "ish vaqti?"). Bu boshqa hajm:
kuniga 50 suhbat × ~$0.004 (Haiku) ≈ **$6/oy (~75 000 so'm)**. Alohida kelishiladi.
