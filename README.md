# Navbat sayt — ustalarning shaxsiy saytlari

Har bir usta (barber, sartarosh...) uchun alohida chiroyli sayt. Sayt — oddiy fayllar (HTML, rasm, video kadrlar).
Bazaga ham, serverga ham ulanmaydi: "Yozilish" tugmalari mijozni Telegram botga olib boradi.

Bot alohida loyiha: `../barbershop_nawbet_bot/navbat-bot`. Ikkalasini bitta narsa bog'laydi — ustaning `data.json` fayli.

## Papkalar

| Papka | Nima bor |
|---|---|
| `ustalar/<usta>/data.json` | Ustaning ma'lumoti: ism, xizmatlar, narxlar, ish vaqti, manzil, sharhlar |
| `ustalar/<usta>/kadrlar/` | Orqa fondagi mashinka animatsiyasi (s / m / d o'lchamlar, AVIF + WebP) |
| `ustalar/<usta>/video/` | Kadrlar olingan asl video va boshlang'ich rasmlar |
| `ustalar/<usta>/rasmlar/` | (keyin) ustaning rasmlari: avatar, portret, ishlari |
| `templates/usta.html` | Sahifa shabloni (12 bo'lim) |
| `static/` | Dizayn (`motion.css`), animatsiya (`motion.js`, `pointer.js`, `site.js`) |
| `i18n/` | Matnlar: `uz.json`, `qq.json` (qoraqalpoqcha), `ru.json` |
| `tools/` | Videodan kadr qirqish (`video_to_frames.py`), eski chizma mashinka |
| `promptlar/` | JaxaBarber sayti uchun yozilgan topshiriqlar (spec) |
| `dist/<usta>/` | Tayyor sayt (yig'ilgandan keyin). Shu papka Vercelga chiqadi |
| `HISOBOT.md` | Saytdagi har bir o'zgarish haqida hisobot (botniki alohida: bot papkasida `HISOBOT.md`) |

## Qanday ishlatiladi

```bash
.venv/Scripts/python build.py jaxabarber     # dist/jaxabarber/ ni yig'adi (uz, /qq/, /ru/)
.venv/Scripts/python preview.py jaxabarber   # yig'adi va http://localhost:8010/ da ochadi
.venv/Scripts/python -m pytest -q            # testlar
```

Vercelga chiqarish (faqat egasining ruxsati bilan!):

```bash
cd dist/jaxabarber && npx vercel deploy --prod --yes
```

`dist/jaxabarber/.vercel/` — Vercel loyihasi "jaxabarber" bilan bog'lanish. O'chib ketsa: `npx vercel link`.

## Ustaning ma'lumoti qayerdan keladi

- **Namuna (hozir Jaxa):** `data.json` qo'lda yozilgan, `"sample": true`. Sharhlarda "namuna" belgisi chiqadi,
  qidiruv tizimlari ko'rmaydi (noindex).
- **Haqiqiy (usta botga ulangandan keyin):** botdan olinadi:
  `cd ../barbershop_nawbet_bot/navbat-bot && .venv/Scripts/python scripts/export_site_data.py <slug> -o ../../JaxaBarber_sayt/ustalar/<slug>/data.json`
  Keyin `build.py <slug>`. Rasmlar hozircha qo'lda `rasmlar/` ga qo'yiladi (`data.json` dagi `_media` — botdagi rasm kalitlari).

## Yangi usta qo'shish

1. `ustalar/<yangi>/data.json` (Jaxanikidan nusxa olib o'zgartiring yoki botdan eksport qiling).
2. Kadrlar: `python tools/video_to_frames.py video.mp4 <yangi>` (yoki Jaxaning `kadrlar/` papkasidan nusxa).
3. `python build.py <yangi>` va `preview.py <yangi>` bilan tekshiring.
