# JaxaBarber sayti — 3-versiya prompt (2026-11-13)

Egasining https://jaxabarber.vercel.app bo'yicha fikri tahlil qilinib yozildi. Oldingi promptlar:
`JAXABARBER-SAYT-PROMPT.md` (tuzilma, tillar). Bu versiya ularning ustiga **ko'rinish, rang va sichqoncha harakatini**
qayta quradi. Prompt inglizcha, saytdagi matnlar qoraqalpoq / o'zbek / rus.

## Egasining fikri → muammo → yechim

| № | Egasi nima dedi | Asl sababi | Yechim |
|---|---|---|---|
| 1 | Jaxa Barber yonida dumaloq ava kerak | Tepada faqat matn bor, odam yuzi yo'q | Tepada 36 px dumaloq rasm + ism; rasm yo'q bo'lsa — bosh harf |
| 2 | Qo'ng'ir rang yoqmayapti | Mis rangi #c8a26a qorong'ida qo'ng'ir ko'rinadi | Mis rang butunlay olib tashlanadi; urg'u — mashinkaning qizili yoki oq |
| 3 | Fon xira, yorqin emas | Fon #1d1e21 (kulrang-qora), mashinka 42% ga xiralashtiriladi, kartochkalar ustiga yana kulrang parda | Sof qora #0a0a0b, mashinka hech qachon xiralashmaydi, kartochkalar shaffof qatlam o'rniga aniq sirt |
| 4 | Pastdagi namuna yozuvi kerak emas | — | Olib tashlanadi (sharhlardagi kichik "namuna" belgisi qoladi) |
| 5 | "10+ jil / 30 mıń swm" yoqmadi | Raqamlar mashinka atrofida tarqoq "suzadi"; "30 ming so'mdan" — fakt emas | Bitta toza qator: 3 ta katta, aniq raqam (tajriba · reyting · mijozlar), narx bu yerdan chiqariladi |
| 6 | "Usta haqida" zerikarli | Doira ichida bitta harf + 2 qator matn — bo'sh | Bento-to'r: katta portret, ism ulkan harfda, iqtibos, Instagram ishlari plitkasi, raqamlar |
| 7 | Sichqoncha yurganda tugmalar, kartochkalar harakat qilsin | Hozir faqat surish (scroll) animatsiyasi bor | Magnit tugmalar, kartochkalar sichqonchaga qarab og'adi, kursor ortidan yorug'lik, menyuda suzuvchi belgi |

## Zamonaviy saytlardan olingan xulosa

- 2026 da kuchli saytlar: **toza qora yoki toza och fon + bitta to'yingan urg'u rang**, kulrang-qo'ng'ir "o'rtacha" ranglar emas.
- Urg'u rang mahsulotdan olinadi. Bizda mahsulot — **qizil mashinka**, demak urg'u ham qizil (yoki faqat oq, rang esa
  faqat mashinkada).
- Jonlilik rangdan emas, **mikro-harakatdan** keladi: sichqonchaga javob beradigan tugma va kartochkalar.
- Kontrast: matn har doim aniq o'qilsin (WCAG), "pardalangan" xira qatlamlar ishlatilmaydi.

## Prompt

```text
Redesign the look and the interaction of the "motion" salon page (Navbat project; showcase "Jaxa Barber", live demo
https://jaxabarber.vercel.app). Keep its structure, data, three languages (qq / uz / ru), the scroll-scrubbed clipper
hero and every test. Read CLAUDE.md ("Site, motion page") and JAXABARBER-SAYT-PROMPT.md first.

THE OWNER'S VERDICT ON THE CURRENT PAGE (fix all of it)
1. The header needs a round avatar for the master's photo next to the name.
2. The brown/brass accent is disliked. Remove brass everywhere.
3. The page looks dull and hazy, not bright: the graphite background, the canvas dimmed to 42 %, and the grey glass
   tint on cards all stack into fog.
4. The bottom "sample page" bar must go (keep only the small "namuna / úlgi / пример" tag on each sample review).
5. The floating facts ("10+ jıl tájiriybe", "30 mıń swmnan baslap") look bad; a price is not a fact.
6. The "About the master" card is boring (a letter in a circle and two lines of text).
7. Nothing reacts to the mouse; buttons and cards must come alive when the pointer moves.

STEP 0 — SHOW, THEN BUILD
Render one screen (hero + facts + about) in three palettes and wait for the owner's pick:
  A  "Black + red":   bg #0A0A0B, surface #141416, line rgba(255,255,255,.10), text #F7F7F8, muted #A1A1AA,
                      accent #E5243B (the clipper's red), accent-hover #FF3B4E, on-accent #FFFFFF.   (recommended)
  B  "Black + white": same blacks; the primary button is white with black text; red appears ONLY in the clipper.
  C  "Light":         bg #F4F3EF, surface #FFFFFF, text #0A0A0B, muted #5B5B63, accent #D91E36; the clipper hero keeps
                      a black stage (a full-bleed black band) so the red still glows.
One accent only. No gold, no brown, no beige anywhere in UI (gold stays only inside the clipper photo).

STEP 1 — COLOUR AND LIGHT (whichever palette wins)
- Pure, deep background; the clipper is NEVER dimmed (remove `.is-back` opacity). Readability comes from the cards
  themselves: solid surface (or surface at 0.92 with backdrop-filter: blur(20px) saturate(140%)), a 1 px hairline, a soft
  shadow 0 30px 80px rgba(0,0,0,.45). Measure contrast over the brightest frame again; keep the existing contrast test,
  update its numbers.
- Add light, not grey: one large soft radial glow of the accent behind the clipper (opacity .18-.25), a subtle film
  grain (SVG noise at 3-4 % opacity) on the background so black does not look flat. Nothing that lowers text contrast.

STEP 2 — HEADER WITH AVATAR
- Left: 36 px round avatar (the master's photo; without a photo, his initial on the accent colour) + the name.
  2 px ring in the accent; on hover the ring rotates once (conic-gradient) and the avatar scales 1.06.
- Clicking the avatar opens the About section. On phones the avatar stays, the text name may hide below 380 px.

STEP 3 — FACTS (replace the floating numbers)
- One clean band right after the hero, full width, three equal cells divided by hairlines:
  "10+  yil tajriba" · "4.9 ★  37 baho" · "1 240  mijoz". Numbers 56-72 px, labels 13 px muted. Count up once on view.
- Only real data (rules unchanged: a cell without data is dropped; fewer than 2 = no band). The lowest price moves to
  the Services heading as "60 000 so'mdan".
- Desktop: a horizontal band; phone: three stacked rows, left aligned. No numbers floating around the clipper.

STEP 4 — ABOUT, AS A BENTO GRID (not one card)
- Desktop 12-column bento, phone single column:
  [ large portrait 5 cols × 2 rows, rounded 24, subtle zoom on hover ]
  [ name in display type 7 cols ] [ speciality + years chips ]
  [ his own words as a large quote, 7 cols ] [ Instagram tile with the 4 latest work photos + "@jaxa_barber" ]
- Without a portrait: a large monogram tile with an animated accent gradient, never an empty circle.
- Without work photos: the Instagram tile becomes a big link card ("Ishlarini Instagram'da ko'ring →").

STEP 5 — POINTER INTERACTIONS (desktop and devices with a fine pointer only; phones get tap feedback)
- Magnetic buttons: primary and outline buttons follow the cursor inside a 60 px zone (max 8 px shift, spring back
  with cubic-bezier(.2,.8,.2,1) 400 ms); the label moves a little more than the pill (parallax 1.4x).
- Card tilt: service rows, steps, reviews, bento tiles tilt toward the pointer (max 6 deg, perspective 900 px) and
  lift 4 px; reset on leave.
- Spotlight: every card shows a soft accent glow following the pointer (radial-gradient at --mx/--my, 280 px, .14).
- Nav pill: a sliding highlight that moves under the hovered link (one element, transform only).
- Custom cursor: a 10 px dot + a 36 px ring that lags behind; over buttons the ring grows and shows "Yozilish /
  Jazılıw / Записаться" only on booking buttons. Hidden on touch devices and with prefers-reduced-motion.
- Service rows: on hover the row background fills from the left with the accent at 8 %, the price slides 6 px.
- Phones: :active scale(.97) and a 120 ms highlight on every tappable element; no hover-only information.
- All of it in plain JS (pointermove + requestAnimationFrame, transforms only, one listener), no library, < 4 KB.

STEP 6 — DETAILS THAT MAKE IT LOOK EXPENSIVE
- Section headings: a small numbered kicker ("01 — Xizmatlar") + the display heading; consistent 8 px rhythm.
- Buttons: 52 px pills, primary filled with the accent, an arrow icon that slides 4 px on hover.
- Reviews: large quote mark in the accent, avatar initials, the sample tag stays.
- Rules (FAQ): smooth height animation on open, the "+" turns into "×".
- Footer: big "Jaxa Barber" wordmark in outline type across the width, links and the bot button under it.

RULES (unchanged and binding)
- Phones first; Instagram and Telegram in-app browsers; no WebGL; transforms and opacity only in animations.
- No content hidden without JS; prefers-reduced-motion = no tilt, no magnet, no custom cursor, no count-up.
- Three languages complete (web/i18n_qq.py for qq; app/i18n.py uz + ru); new texts in all three.
- Only real data or clearly tagged sample data; no logo (made separately later).
- Tests green; update tests that check brass, the contrast numbers and the facts markup.

DONE MEANS
The owner opens the new demo on his phone and a laptop: the page is crisp black (or light) with one red accent, the
avatar sits next to the name, the facts are one clean band, About is a bento grid, and on the laptop every button and
card answers the mouse. Re-export with scripts/export_demo_site.py and redeploy to Vercel only after the owner's OK.
Report: palette chosen, what changed, what was not verified (real phones, in-app browsers).
```

## Sizdan kerak bo'ladi

- Rang variantini tanlash (A, B yoki C).
- Jaxaning portret rasmi (ava va "Usta haqida" uchun) va 4 ta ish rasmi (Instagram plitkasi uchun).
