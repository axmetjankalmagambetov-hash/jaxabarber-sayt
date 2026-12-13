# Jaxa Barber 2.0 (Obsidian Ice) — Master Promptlar & Skillar Xaritasi

Ushbu hujjat egasi tasdiqlagan 5 bo‘limli reja (Option A · Tier 1 CRO · Essential Skills) asosida bajarilgan ishlar uchun qayta ishlatiladigan Master Promptlar va qo‘llanilgan skillar xaritasini saqlaydi.

---

## O‘rnatilgan va qo‘llanilgan skillar

| Bosqich | Skill | Maqsad |
|---|---|---|
| 1. Fade tozalash | — | Eski Fade frontend va aktivlarini xavfsiz o‘chirish (`Option A`) |
| 2. Macro (Vertikal, v12) | `gsap-scrolltrigger`, `animation-vocabulary` | Hero’dan 100% yashirin (`opacity: 0`), 2-bo‘limdan boshlanadigan 60 FPS vertikal sochilish + yig‘ilish |
| 3. E-Commerce CRO (Tier 1) | `cro`, `copywriting` | Tayyor toplamlar (`-15%`), 200 000 so‘m bepul yetkazib berish progress bari, Shoppable galereya, Smart Telegram checkout, Tez soch/soqol tanlash, inline `+ / -` stepper + Toast |
| 4. UI/UX & Tozalash | `ui-ux-pro-max`, `web-design-guidelines`, `impeccable` | Variant 1/3 qoldiqlarini o‘chirish, Obsidian Ice favikon, `QQ / UZ 2026 / RU / EN` imlosi, 0 ta `backdrop-filter`, `>= 44px` tugmalar, WCAG AA `>= 4.5:1` |
| 5. Yangi bo‘limlar & Modallar | `ui-ux-pro-max`, `copywriting`, `cro` | «Nima uchun biz?» (`#why-us`), «Bizning ishlar» (`#works` + `#lightbox-modal`), interaktiv Usta Profili Modali (`#master-modal`) |

---

## Master Prompt 1 — Eski Fade fayllarini xavfsiz o‘chirish (Option A)

> Loyiha ildizidan eski Fade dizayniga tegishli frontend va media fayllarini (`DESIGN.md`, `templates/`, `static/`, `dist/jaxabarber/`, `ustalar/jaxabarber/kadrlar/`, eski Higgsfield video va qoralama PNGlar, `tools/video_to_frames.py`, `tools/render_clipper_frames.py`, `tests/test_motion.py`) batamom o‘chir.
> `web/obsidian-ice-design/`, `ustalar/jaxabarber/macro-vertikal/`, `ustalar/jaxabarber/data.json`, `promptlar/`, `HISOBOT.md`, `alifbo.py` va Python backend fayllariga (`build.py`, `content.py`, `auth.py`, `sayt_app.py`) tegma. O‘chirishdan so‘ng `web/obsidian-ice-design/` va `ustalar/jaxabarber/macro-vertikal/` joyida ekanini tasdiqla.

---

## Master Prompt 2 — Obsidian Ice + 2-bo‘limdan boshlanuvchi Macro (Vertikal) 60 FPS animatsiyasi

> `web/obsidian-ice-design/` loyihasidan eski sintetik Three.js 3D mashinkani (`js/clipper3d.js`, `vendor/three.module.js`, `vendor/three.core.js`, `assets/clipper/`) olib tashla.
> `ustalar/jaxabarber/macro-vertikal/` ichidagi tasdiqlangan fotorealistik **Macro (Vertikal, v12)** 20 qatlamli WebP aktivlarini (`qatlamlar/`, `holatlar.json`) va lokal `vendor/gsap.min.js` + `vendor/ScrollTrigger.min.js` fayllarini ko‘chir.
> `js/macro-clipper.js` dvigatelini shunday bog‘la:
> 1. 1-bo‘limda (`#hero`, `scrollY = 0`) kanvas `opacity: 0` va 0% chizish sarfi bilan mutlaqo ko‘rinmasin (Hero kelajakdagi maxsus dizayn uchun toza qolsin).
> 2. 2-bo‘limdan (`#macro-sections` -> `#why-us`) boshlab `ScrollTrigger` orqali silliq paydo bo‘lsin, qat’iy vertikal (`rz = 90°`) holatda detallar chap/o‘ngga ketma-ket sochilsin va `#delivery` oxirigacha **yig‘ilish jarayoni to‘liq ko‘ringan holda** (`Math.max(e, shellOpen)`) qayta yig‘ilsin.
> 3. Barcha `backdrop-filter: blur(...)` qoidalarini CSS’dan olib tashla, `prefers-reduced-motion` va `?fps=1` telemetriyasini qo‘lla.

---

## Master Prompt 3 — Tier 1 E-Commerce CRO modullari (6 ta modul)

> `cro` va `copywriting` skillari asosida `web/obsidian-ice-design/` onlayn do‘koniga faqat tasdiqlangan 6 ta Tier-1 CRO modulini qo‘sh (7–8 qo‘shimcha modullarni qo‘shma):
> 1. **Tayyor parvarish toplamlari (`BUNDLES`, `-15%`)** — 1 bosishda savatga qo‘shiladi.
> 2. **Bepul yetkazib berish progress bari (`200 000 so‘m`) + Salondan olish / Nukus yetkazib berish tanlovi** savat ichida.
> 3. **Shoppable galereya** — «Bizning ishlar»dagi har bir rasm va Lightbox oynasida ishlatilgan kosmetika mahsuloti 1 bosishda savatga qo‘shiladi.
> 4. **Smart Telegram checkout** — savatdagi buyurtma ro‘yxatini tanlangan tilda matnga yig‘adi, buferga nusxalaydi va `@salon_jaziliw_bot`ni ochadi.
> 5. **Tez soch/soqol tanlash qatori** (`all | thick | fine | dry | beard`) — 1 qatorli filtr.
> 6. **Kartochkada inline `− / +` soni boshqaruvi va jonli Toast xabarnomasi**.

---

## Master Prompt 4 — Saytni to‘liq tartibga keltirish (Obsidian Ice + 4 til)

> `ui-ux-pro-max` va `web-design-guidelines` qoidalari bilan `web/obsidian-ice-design/` ni tozala:
> - Eski Mint / Warm Sand (`Variant 1/3`) qoldiqlarini va `data/tokens.js` ni olib tashla.
> - Favikonni Obsidian Ice (`#090C12` + `#67C6F8`) SVG’ga almashtir.
> - Barcha `"Faza 0/2/4"` dasturchi yozuvlarini olib tashla.
> - 4 tildagi (`QQ` asosiy, `UZ 2026`, `RU`, `EN`) imloni to‘g‘rila (`ș` → `ş`, `Barchasi` → `Barçasi`, `Qımba` → `Qımbat`, `Jaña` → `Jańa`, `Buyurtmalarim` → `Buyırtpalarım`).
> - `text-transform: uppercase` taqiqlanadi (`CAPS(text, 'qq')` bilan `ı → Í`), barcha bosiladigan tugmalar `>= 44px`, narxlar `tabular-nums`, kontrast WCAG AA `>= 4.5:1`.
> - O‘ylab topilgan telefon raqami (`+998`, `tel:`) va resepshn ichimliklari (kofe/choy) mutlaqo bo‘lmasin.

---

## Master Prompt 5 — «Nima uchun biz?», «Bizning ishlar» va Interaktiv Usta Profili Modali

> 1. **«Nima uchun biz?» (`#why-us`, 2-bo‘lim):** 6 ta aniq afzallik kartochkasi (10+ yil tajriba, tibbiy sterillik, original kosmetika, 1 daqiqada Telegram navbat, ochiq narx/vaqt, toza muhit — kofe/choysiz) + 4 ta ko‘rsatkich plitkasi.
> 2. **«Bizning ishlar» (`#works`, 4-bo‘lim):** 6 ta Obsidian studiya namuna surati (`640×800 WebP`, `ÚLGI / NAMUNA` belgisi bilan), uslub (`all|fade|classic|beard|kids`) va usta bo‘yicha filtr, Shoppable mahsulot tugmasi va Lightbox kattalashtirish oynasi (`#lightbox-modal`, `Esc / ← / →`, «Ushbu uslubga yozilish»).
> 3. **Interaktiv Usta Profili Modali (`#master-modal`):** Har bir usta kartochkasini bosganda katta dumaloq portret, reyting, tajriba, ish grafigi, mutaxassisliklar, interaktiv xizmatlar ro‘yxati, **ustaning o‘z ishlari suratlari** (bosilganda Lightbox ochiladi) va Telegram yozilish tugmasi ochilsin.
