# Jaxa Barber sayti (Obsidian Ice)

Jaxa Barber salonining sayti: ustalar, ishlar galereyasi, onlayn do'kon (buyurtma Telegram orqali).
Sayt — oddiy fayllar (HTML, rasm, skript), `web/obsidian-ice-design/` papkasida. Hozircha server ham, baza ham yo'q.

Bot alohida loyiha: `../barbershop_nawbet_bot/nawbet_bot`.

## Papkalar

| Papka | Nima bor |
|---|---|
| `web/obsidian-ice-design/` | Saytning o'zi (shu papka saytga chiqadi) |
| `web/obsidian-ice-design/data/` | Tovarlar, ustalar (`catalog.js`) va 4 tildagi matnlar (`i18n.js`) |
| `ustalar/jaxabarber/macro-vertikal/` | Orqa fondagi mashinka animatsiyasining asl nusxasi (arxiv) |
| `tests/` | Avtomatik testlar (`tests/site/` — saytni telefon va kompyuter o'lchamida tekshiradi) |
| `promptlar/` | Topshiriqlar; `JAXABARBER-BOSQICHLAR.md` — ishga tushirish bosqichlari |
| `docs/` | Rejalar va eski tarix |
| `HISOBOT.md` | Saytdagi har bir o'zgarish haqida hisobot |

## Qanday ishlatiladi

Kompyuterda ko'rish (keyin brauzerda http://localhost:8020/):

```powershell
.venv\Scripts\python -m http.server 8020 --directory web/obsidian-ice-design
```

Testlar:

```powershell
.venv\Scripts\python -m pytest -q
```

## Saytga chiqarish

`v2-dizayn` tarmog'ini GitHub'ga push qilish = sayt o'zi yangilanadi (https://jaxabarber.vercel.app).
Faqat egasining "ha"si bilan.
