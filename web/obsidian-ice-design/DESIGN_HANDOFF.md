# Jaxa Barber 2.0 — Asosiy Dizayn: Obsidian Ice (Macro Vertikal Edition)

Ushbu papka (`web/obsidian-ice-design/`) egasi tomonidan tasdiqlangan **Obsidian Ice** asosiy dizaynini, **2-bo‘limdan boshlanuvchi Macro (Vertikal, v12) 60 FPS animatsiyasini**, yangi bo‘limlarni va **Tier-1 E-Commerce CRO** tizimini o‘z ichiga oladi.

---

## 1. Tasdiqlangan arxitektura va dizayn qarorlari

- **Yagona mavzu:** **Obsidian Ice** (tungi qora-grafit `#090C12` + shisha kartalar `#121824` + muzdek ko‘k `#67C6F8` + bosiq shampan `#DEC08F`). Eski Mint/Warm Sand (Variant 1/3) kodlari to‘liq olib tashlangan.
- **1-bo‘lim (`#hero`):** Toza, markazlashtirilgan to‘liq ekran Hero (`min-height: calc(100svh - 76px)`). Orqa fondagi mashinka animatsiyasi Hero’da **100% yashirin (`opacity: 0`, 0% chizish sarfi)** — kelajakdagi maxsus Hero o‘zgarishlari uchun bo‘sh qoldirilgan.
- **2-bo‘limdan boshlanuvchi Macro (Vertikal, v12) 60 FPS animatsiya:**
  - Eski Three.js 3D mashinka (`clipper3d.js`, `vendor/three.*`) olib tashlandi.
  - O‘rniga 20 ta fotorealistik WebP qatlamli (`assets/macro-clipper/qatlamlar/{1x,05x}/*.webp`) va `GSAP ScrollTrigger` bilan ishlaydigan `js/macro-clipper.js` ulandi.
  - `#macro-sections` (`#why-us` → `#masters` → `#works` → `#shop` → `#delivery`) bo‘ylab qat’iy vertikal (`90°`) o‘qda chap/o‘ngga ketma-ket sochiladi va yig‘ilish jarayoni to‘liq ko‘ringan holda qayta yig‘iladi (`?fps=1` telemetriyasi mavjud).
  - Barcha `backdrop-filter: blur(...)` qoidalari olib tashlangan (mobil 60 FPS uchun).

---

## 2. Bo‘limlar va yangi funksiyalar

1. **«Nima uchun biz?» (`#why-us`, 2-bo‘lim):** 6 ta aniq afzallik kartochkasi (custom SVG ikonkalar, resepshn ichimliklarisiz) + 4 ta ko‘rsatkich plitkasi.
2. **Ustalar (`#masters`, 3-bo‘lim) + Interaktiv Usta Profili Modali (`#master-modal`):**
   - Katta dumaloq portret (`96×96 px`), `Ustaz` / `ÚLGI` nishoni, reyting, interaktiv xizmat tanlash.
   - Kartochkani yoki «Profil hám isleri →» tugmasini bosganda to‘liq profil oynasi ochiladi: katta portret (`128×128 px`), tajriba, ish grafigi, mutaxassisliklar, interaktiv narxlar, **ustaning ishlari suratlari** (bosilganda Lightbox ochiladi) va Telegram yozilish tugmasi.
3. **«Bizning ishlar» (`#works`, 4-bo‘lim) + Lightbox (`#lightbox-modal`):**
   - 6 ta Obsidian studiya namuna surati (`assets/works/*.webp`, 640×800, `ÚLGI / NAMUNA` yorlig‘i bilan).
   - Uslub (`all | fade | classic | beard | kids`) va usta bo‘yicha filtrlar.
   - Har bir ishda **Shoppable mahsulot tugmasi** (1 bosishda savatga qo‘shish) va klaviatura bilan ishlaydigan Lightbox (`Esc`, `←`, `→`).
4. **Onlayn do‘kon (`#shop`, 5-bo‘lim) — Tier-1 CRO (6 modul):**
   - Tayyor parvarish toplamlari (`BUNDLES`, `-15%`) — 1 bosishda savatga qo‘shish.
   - 1 qatorli Tez soch/soqol tanlash filtri (`all | thick | fine | dry | beard`).
   - 3 qatlamli filtr (qidiruv, saralash, tor/qator ko‘rinish, to‘plamlar, kategoriyalar, mavjudlik).
   - Kartochkada inline `− / +` soni boshqaruvi va jonli Toast xabarnomasi.
   - Savat ichida `200 000 so‘m` bepul yetkazib berish progress bari, **Salondan olish / Nukus yetkazib berish** tanlovi va **Smart Telegram checkout** (buyurtma matnini nusxalab `@salon_jaziliw_bot`ni ochadi).
5. **Qanday ishlaydi (`#delivery`, 6-bo‘lim) va Footer.**

---

## 3. Shriftlar, 4 til va qat’iy qoidalar

- **Display:** `Unbounded` (600, 800) + `Golos Text` (`Ǵ ǵ`) + `Noto Sans`.
- **Body:** `Onest` (400–700) + `Golos Text` + `Noto Sans`.
- **Taqiqlanganlar:** CSS `text-transform: uppercase` yo‘q (`CAPS(text, 'qq')` bilan `ı → Í`), `backdrop-filter` yo‘q, o‘ylab topilgan telefon (`+998`, `tel:`) yo‘q, resepshn ichimliklari yo‘q.
- **4 til:** `QQ` (standart, 2016 lotin), `UZ` (2026 lotin `Ş Ç Ö Ğ`), `RU`, `EN`.

---

## 4. Fayllar tarkibi

- `index.html` — Toza Obsidian Ice 2.0 sahifasi (`#hero` + `#macro-sections` + 3 ta modal + 2 ta drawer).
- `styles/base.css`, `styles/variants.css`, `styles/sections.css` — Barcha stillar (WCAG AA `>= 4.5:1`, `>= 44px` tugmalar).
- `js/macro-clipper.js` — 2-bo‘limdan boshlanuvchi Macro (Vertikal, v12) GSAP ScrollTrigger dvigateli.
- `js/app.js` — 4 til, «Nima uchun biz?», Ustalar + Profil Modali, «Bizning ishlar» + Lightbox, Do‘kon + Tier-1 CRO, Savat va Smart Telegram checkout.
- `data/catalog.js`, `data/i18n.js` — Katalog, toplamlar, portfolio, ustalar va 4 tilli toza lug‘at.
- `assets/macro-clipper/` — 20 qatlamli fotorealistik Macro WebP aktivlari (`1x`, `05x`, `holatlar.json`).
- `assets/works/*.webp` — 6 ta Obsidian studiya namuna surati.
- `assets/masters/*.webp`, `assets/products/*.webp` — Ustalar va mahsulot suratlari.
- `vendor/gsap.min.js`, `vendor/ScrollTrigger.min.js` — Lokal oflayn GSAP + ScrollTrigger.

### Lokal ko‘rish
```powershell
.venv\Scripts\python.exe -m http.server 8030 --bind 127.0.0.1 --directory web
```
Brauzerda: `http://127.0.0.1:8030/obsidian-ice-design/` (FPS bilan: `?fps=1`)
