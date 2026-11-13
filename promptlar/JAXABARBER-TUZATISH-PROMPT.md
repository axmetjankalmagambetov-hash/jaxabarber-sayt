# JaxaBarber sayti — tuzatishlar prompti (telefon, mashinka qotishi, tillar), 2026-11-13

Egasining 5 ta skrinshoti va izohlari bo'yicha, hamda yashirin tahrirlash (Jaxa saytni o'zi o'zgartiradi). Yuqorida
qisqa tahlil (o'zbekcha), pastda Claude uchun prompt (inglizcha).

## Qisqa tahlil

### Siz ko'rgan muammolar va ularning sababi (kodda tekshirildi)

| # | Siz ko'rgan | Sababi | Yechim |
|---|---|---|---|
| 1 | Kompyuterda dumaloq kursor orqadan sudralib yuradi | `pointer.js` o'z kursorini chizadi: halqa sichqonchaga 18% dan yetib boradi (kechikish) | O'z kursorini butunlay olib tashlash, oddiy kursor qaytadi. Magnit tugmalar qoladi |
| 2 | Pastdagi "Jaxa Barber" yozuvining o'ng qismi kesilgan | Shrift o'lchami ekran eniga moslanmagan: telefonda yozuv 418 px, ekran 335 px (o'lchandi) | Yozuv har doim ekran eniga sig'adi va o'rtada turadi |
| 3 | Katta qizil "J" kvadrat xunuk | Rasm yo'q bo'lsa, butun ekran enidagi kvadrat plitka chiqadi | Dumaloq ava (2 ta variant ko'rsatiladi) |
| 4 | Mashinka sarlavhalar o'tganda qotadi | 6 ta sabab, eng kattalari: (a) AVIF kadr birinchi chizilganda **asosiy oqimda** ochiladi — har yangi kadr 20–80 ms to'xtatadi; (b) sarlavhadagi har bir so'zga har kadrda `blur` filtri qayta hisoblanadi; (c) har kadrda sahifa o'lchamlari qayta o'qiladi (layout thrash); (d) tepadagi panel orqasidagi "shisha" xiralash (`backdrop-filter`) har kadrda qayta hisoblanadi; (e) mashinka hech qachon to'xtamaydi — telefon qiziydi va sekinlashadi | Kadrlar oldindan, alohida oqimda ochiladi; mashinkani alohida oqim (Worker) chizadi; filtrlar va layout o'qishlar olib tashlanadi. O'lchov bilan tekshiriladi |
| 5 | Mashinka orqasida to'rtburchak, uning ortida qizil dumaloq | Kadrlar to'rtburchak, foni shaffof emas (#1a191c). Qizil nur kadrdan **oldin** chiziladi, shuning uchun faqat kvadrat tashqarisida ko'rinadi | Kadrlarga shaffof fon (alfa) beriladi, chetlari yumshoq. Kvadrat va dumaloq yo'qoladi |
| 6 | Tepadagi panel (ism + tillar) tepaga yopishmagan | Kompyuterdagi telefon rejimida panel tepada turibdi. Bo'shliq faqat haqiqiy telefonda: brauzerning xavfsiz zonasi (`safe-area`) yoki ilova ichidagi brauzer (Telegram/Instagram) | Haqiqiy telefonda o'lchab topiladi; panel foni xavfsiz zonani ham qoplaydi |
| 7 | Telefonda bo'limlarga o'tish yo'q | Bo'limlar menyusi faqat kompyuterda (1000 px dan keng) | Panel ostida yoki yonida bo'limlar menyusi (3 ta variant ko'rsatiladi) |
| 8 | "Biypul biykar etiw…" va "↓ tómenge sıdırıń" ortiqcha | — | Ikkalasi olib tashlanadi (3 joyda). Bu ma'lumot "Qoidalar" bo'limida bor |
| 9 | Telefonda tugmalar "jonsiz" | Harakat faqat sichqoncha uchun yozilgan; telefonda o'chiq. Til tugmalari 26 px (barmoq uchun kichik) | Telefonga mos harakatlar: bosganda to'lqin, kartochkalar kirib kelishi, mashinka telefon qiyaligiga qarab og'ishi va h.k. |
| 10 | Shaffoflik: ayrim joyda mashinka ko'rinmaydi, ayrim joyda matn o'qilmaydi | Kartochkalar deyarli to'liq qora (94%); oxirgi bo'limda esa kartochka yo'q — matn mashinka ustida | Har joyga o'z me'yori; matn o'qilishi testda o'lchanadi |

### Tillar bo'yicha topilganlar

- **Qoraqalpoq lotin alifbosi (2016-yilgi oxirgi tahrir):** A Á B D E F G Ǵ H X Í I J K Q L M N Ń O Ó P R S T U Ú V W Y Z
  Sh C Ch. Muhim: kichik **ı** ning kattasi **Í** (I emas). Saytda "Usta haqqında" katta harf bilan "USTA HAQQINDA"
  chiqyapti — to'g'risi **"USTA HAQQÍNDA"**.
- **Shrift:** asosiy matn shrifti (Onest) da **Ǵ ǵ** harfi yo'q (tekshirildi). "aldınǵa", "Telegramǵa" kabi so'zlarda
  bu harf boshqa shriftda chiqadi. Sarlavha shrifti (Unbounded) da hamma harf bor.
- **O'zbek alifbosi:** 2026-yilgi qonun (Senat 2026-09, Prezident imzosi 2026-10-21) bo'yicha **Sh→Ş, Ch→Ç, Oʻ→Ö,
  Gʻ→Ğ**, 28 harf + tutuq belgisi (ʼ). **Kuchga kirishi: 2027-yil 22-aprel**, bosqichma-bosqich; batafsil imlo
  qoidalari hali e'lon qilinmagan. Siz so'raganingiz uchun saytda yangi harflar ishlatiladi, lekin bitta sozlama bilan
  eski yozuvga qaytarish mumkin bo'ladi.
- Hozirgi o'zbekcha matnlarda oddiy apostrof (') ishlatilgan; to'g'risi ʻ (oʻ, gʻ) va ʼ (taʼlim). Yangi alifboda
  oʻ/gʻ yo'qoladi, tutuq ʼ qoladi.
- **Qoraqalpoqcha va ruscha sahifada** ustaning ma'lumoti (o'zi haqida, xizmat nomlari) o'zbekcha chiqyapti — har
  tilga alohida yozish imkoniyati qo'shiladi.

### Yashirin tahrirlash: Jaxa saytni o'zi o'zgartiradi

**Muammo:** hozir sayt oddiy fayllardan iborat (serveri ham, bazasi ham yo'q). Saytdagi har qanday o'zgarish uchun
`data.json` ni tahrirlab, saytni qayta yig'ib, Vercel'ga chiqarish kerak — Jaxa buni qila olmaydi.

**Yechim (tavsiya):**

1. **Kirish:** tepadagi chap burchakdagi dumaloq logotipni 1 soniya ichida 3 marta bosish → "Login / parol" oynasi
   chiqadi. Oddiy mijoz buni ko'rmaydi, sahifa ham sekinlashmaydi: tahrirlash kodi faqat shu 3 bosishdan keyin
   yuklanadi. Yashirinlik — faqat qulaylik; asosiy himoya — parol, u **serverda** tekshiriladi (sahifa kodida parol
   bo'lmaydi). 5 marta xato kiritilsa, 15 daqiqa bloklanadi.
2. **Tahrirlash rejimi:** o'zgartirsa bo'ladigan har bir joy qizil punktir bilan belgilanadi. Jaxa qaysi joyni bossa,
   pastdan shu joyga tegishli oyna chiqadi: uch til (QQ / UZ / RU) uchun matn maydonlari, harf sanagich, o'zgarish
   orqadagi sahifada darhol ko'rinadi. Ekranda ko'rinmaydigan narsalar (ish vaqti, qoidalar, Google uchun tavsif)
   uchun "Barcha bo'limlar" ro'yxati bor.
3. **Nima o'zgartiriladi:** ism, kasbi, tajriba yillari, o'zi haqida matn, bosh qismdagi sarlavhalar, oxirgi bo'lim
   matni, xizmatlar (nomi, tavsifi, narxi, vaqti; qo'shish / o'chirish / tartiblash), ish vaqti, manzil va xaritadagi
   joy, telefon, Instagram. Keyingi bosqichda — rasmlar (ava, ishlar galereyasi).
4. **Nima o'zgartirilmaydi (halollik uchun):** reyting, baholar soni, "kelgan mijozlar" soni va mijozlar sharhlari.
   Bular faqat botdan, haqiqiy ma'lumotdan keladi. Jaxa namuna sharhlarni faqat yashira oladi.
5. **Saqlash:** "Saqlash" (qoralama) → "Saytga chiqarish". O'zgarish 1 daqiqa ichida hamma uchun ko'rinadi. Oxirgi 20
   ta versiya saqlanadi, "Orqaga qaytarish" tugmasi bor. Jaxa parolini o'zi almashtira oladi; siz uni tiklay olasiz.
6. **Texnik tomoni:** Vercel'ning bepul imkoniyatlari: kichik server funksiyalari (parolni tekshiradi, saqlaydi,
   sahifani yangi ma'lumot bilan chiqaradi) + bepul ma'lumot ombori (Upstash Redis, Vercel orqali ulanadi). Rasmlar
   uchun keyin Vercel Blob. Mashinka kadrlari va dizayn fayllari avvalgidek tez ochiladigan oddiy fayllar bo'lib qoladi.

**Nega boshqa yo'llar emas:** faqat brauzerda saqlash — o'zgarish faqat Jaxaning telefonida ko'rinadi;
GitHub orqali tahrirlash — Jaxaga GitHub hisobi kerak bo'ladi; botda tahrirlash — siz saytning o'zida bo'lishini
so'radingiz; o'z serveringiz (Vultr) — siz uni hozircha to'xtatib qo'ygansiz.

**Ogohlantirishlar:**
- **Narxlar ikki joyda bo'lmasligi kerak.** Jaxa botga ulangach, xizmatlar, narxlar, ish vaqti va qoidalar **botdan**
  olinadi. Saytda bu maydonlar "Botda o'zgartiring" yozuvi bilan qulflanadi, aks holda saytdagi narx botdagidan farq
  qilib qoladi.
- Vercel'ning bepul tarifi (Hobby) shartlarga ko'ra **tijoriy bo'lmagan** foydalanish uchun. Jaxaning namunasi uchun
  yetadi; ustalarga sotishni boshlaganda pullik tarif (Pro) yoki o'z serveringiz kerak bo'ladi — bu siz hal qiladigan masala.

### Sizdan nima so'raladi

Ish davomida Claude sizga skrinshotlar yuboradi va tanlashingizni so'raydi: bo'limlar menyusi (3 variant), dumaloq
ava (2 variant). Qoraqalpoqcha so'zlar ro'yxati ham tekshirish uchun yuboriladi. Tahrirlash uchun: Vercel hisobingizda
bepul ombor (Upstash Redis) ochishga ruxsat va Jaxaning logini. Parolni Claude ko'rmaydi: uni siz o'zingiz kiritasiz
(maxsus buyruq bilan). Vercel'ga faqat sizning ruxsatingiz bilan chiqariladi.

Manbalar: [Wikipedia: Karakalpak language](https://en.wikipedia.org/wiki/Karakalpak_language),
[Gazeta.uz, 2026-11-05](https://www.gazeta.uz/oz/2026/11/05/alifbo-suhbat/),
[Kursiv, 2026-09-10](https://uz.kursiv.media/uz/2026-09-10/yangi-ozbek-alifbosi-senat-tomonidan-tasdiqlandi/),
[Zamon.uz, 2026-07-07](https://zamon.uz/uz/2026/07/07/ozbek-lotin-alifbosi-ozgaradi-sh-ch-va-ng-harf-birikmalari-bekor-qilinadi).

---

## Prompt (for Claude)

You are working in `D:\Proyektler\Barbershop\JaxaBarber_sayt` (read `CLAUDE.md` first). The site is the JaxaBarber
"motion" page: `templates/usta.html`, `static/motion.js` (clipper canvas), `static/pointer.js`, `static/motion.css`,
`i18n/{uz,qq,ru}.json`, `build.py`, `tools/video_to_frames.py`, `tests/test_build.py`. The owner tests on a real
Android phone (Samsung) and judges the page with an EMPTY profile too (`/bosh` preview). Most visitors open the page
on a phone from Instagram or Telegram (in-app browsers), on mobile data.

### Standing rules (do not break)

- Palette A only: black #0a0a0b, red #e5243b / #ff5a6a, white. No brass/brown/beige, no hazy or dimmed backgrounds,
  no ornaments. Gold exists only inside the clipper photo.
- Show 2-3 variants (screenshots at 390 px wide) before any visual change the owner did not specify, and wait for his
  pick. This prompt marks where variants are needed. Never remove content he has seen unless this prompt says so.
- No Higgsfield or any paid service. Use the existing video and frames.
- Never deploy to Vercel without his explicit OK. Append a short Uzbek section to `HISOBOT.md` (shell heredoc) after
  the work; keep `CLAUDE.md` short.
- Content must stay visible without JS / with reduced motion / save-data (existing test). Keep all current tests green
  and add the ones listed below.
- Work in this order: P0 → P1 → P5 → P6 → P7 (phase 1) → P2 → P4 → P3 → P7 (phase 2). Commit after each part. P6 comes
  before P7 because the editor stores the per-language fields P6 introduces.

### P0 — The clipper must never freeze (top priority)

Root causes found in the current code:

1. **Synchronous image decode.** `fetchFrame()` (motion.js:220) marks a frame `ok` on `onload`, but an `Image` is not
   decoded until `drawImage()` (motion.js:96-99) needs it. The first draw of every frame decodes a 1080/1440 px AVIF
   on the main thread (AVIF decodes slowly), and the browser may evict decoded data of off-DOM images and decode
   again later. Scrolling through the hero beats walks through new frames every tick, so this is where it stalls.
2. **Per-word blur bound to scroll.** `.js .line .w` (motion.css:115-116) puts `filter: blur(calc(... var(--o)))` on
   every word, and `showBeats()` writes `--o` every frame: style recalc + repaint of every word on every frame.
   `h2.rise` (motion.css:291-292) also animates `filter: blur(7px)` on big display text while the canvas repaints.
3. **Layout thrash in the rAF loop.** `paint()` reads rects in `overCard()` (motion.js:143-150), writes styles in
   `showBeats()`, then reads `finalCall.getBoundingClientRect()` (motion.js:170) — a forced synchronous layout every
   frame; `sweep()` reads every pending `.rise` rect every 12th frame.
4. **`backdrop-filter` over a canvas that changes every frame**: `.js .mtop.is-solid` (motion.css:99) and
   `.mtop__nav` (motion.css:64) re-blur on every canvas frame.
5. **The loop never sleeps.** `tick()` runs forever; idle rocking (motion.js:163) changes the frame every tick, so the
   full-screen canvas repaints at 60 fps even when nobody touches the phone → heat → CPU throttling → more jank.
6. **Per-frame overdraw.** Every paint fills the full canvas, draws a full-screen radial gradient, then 1-2 large
   `drawImage` calls; the canvas is DPR 2 at `100lvh` on phones. Every frame load also forces an immediate repaint
   (`onload → onScroll()`), up to 240 times during the first seconds.

Required solution:

- **Move the clipper into a Worker.** `canvas.transferControlToOffscreen()` → a dedicated worker owns loading,
  decoding and drawing; the main thread only posts `{progress, lean, viewport, zone}` from a passive scroll listener
  and an IntersectionObserver. The worker runs its own spring/rocking loop (`requestAnimationFrame` in the worker,
  fallback `setTimeout(16)`), so main-thread work (layout, fonts, in-app browser chrome) can no longer freeze the
  clipper. Fallback when `transferControlToOffscreen` is missing: the same module on the main thread.
- **Draw only decoded bitmaps.** In the worker: `fetch()` → `createImageBitmap(blob, {resizeWidth, resizeHeight,
  resizeQuality: "high"})` at the DRAWN size × capped DPR (phones: DPR cap 1.5). Never pass an undecoded image to
  `drawImage`. If the wanted frame is not decoded yet, draw the nearest decoded one (never wait).
- **Bounded memory.** Keep all preview frames decoded (small set) plus an LRU window of sharp frames around the current
  position, prefetching in the scroll direction; `bitmap.close()` on eviction. Budget: ≤ 120 MB decoded on phones,
  ≤ 220 MB on desktops (log the estimate in dev mode).
- **Format by decode speed.** Measure AVIF vs WebP decode time per frame on a throttled mobile profile; for the scrub
  sequence prefer the faster one on phones even if it is larger (bytes stay inside the frame budget test).
- **Cheap paint.** Pre-render the red glow once into its own small canvas (or draw it with CSS behind a transparent
  canvas); with alpha frames (P1) use `clearRect` instead of filling; blend the neighbour frame only when both are
  decoded; redraw only when the frame key changes (dirty flag, no forced paint from `onload`).
- **No layout reads in the loop.** Replace `overCard()`, the `finalCall` rect and `sweep()` with IntersectionObservers
  that set state; batch DOM writes once per frame; the beat opacity can stay scroll-driven but must be the only
  per-frame DOM write.
- **Beats: compositor-only.** Words rise with `transform` + `opacity` only, driven by toggling a class with CSS
  transitions (time-based, staggered by `--i`). No `filter` on text anywhere during scroll. Replace the `h2.rise` blur
  with a transform/opacity or `clip-path` reveal.
- **No `backdrop-filter` while the canvas animates.** Use a solid `rgba(10,10,11,.92)` header (and nav) background.
- **Sleep when idle.** Stop drawing when nothing changes; pause on `visibilitychange` (hidden) and while a card fully
  covers the clipper; idle rocking stays (the owner liked it) but at ≤ 30 fps on phones and it fades out after 20 s
  without input.
- Keep the current story: hero 0..1 with beats, then back-and-forth behind the content with drift, spring, rocking and
  lean. Keep reduced-motion / save-data / no-JS behaviour.

Acceptance (attach numbers to the report):

- Chrome DevTools Performance, "Mid-tier mobile" + 4× CPU throttle, 390×844: a slow drag and a fast flick through the
  whole hero and the page. After the first 3 s: no long task > 50 ms, ≥ 95 % of frames under 20 ms, no "Forced reflow"
  and no "Image decode" on the main thread during scroll.
- Real Samsung via `chrome://inspect` remote debugging (ask the owner to connect it), in Chrome, Samsung Internet and
  the Telegram in-app browser: no visible stop while scrolling the beats. If remote debugging is not possible, add a
  temporary `?fps=1` overlay (frame time + dropped frames) for the owner to read off his phone, and remove it after.

### P1 — Clean clipper: no square, no hidden circle

- The frames are opaque squares on #1a191c; the glow is drawn before them (motion.js:89-96), so it only shows outside
  the square: a visible square edge with a faint red circle behind it. `matchInk()` even repaints the page body with
  the frame colour (#1a191c instead of #0a0a0b).
- Extend `tools/video_to_frames.py`: build an alpha channel from the background (soft key on the near-uniform dark
  background with a smooth ramp, then a 6-10 % feathered edge so nothing ends in a hard line), save AVIF/WebP with
  alpha for s/m/d. Re-cut from `ustalar/jaxabarber/video/mashinka-higgsfield.mp4` (no new video). Check the clipper's
  own dark parts (blade teeth, shadow) do not get holes; the ground shadow may fade.
- Canvas: transparent background over the page's own #0a0a0b; glow first, then the alpha frame. Remove `matchInk()`.
- Update the frame budget test if alpha adds bytes (keep it as tight as the real result + 10 %).
- Acceptance: on 1440 px and 390 px screens, at frames 0, 30, 60, 90, 119 and while drifting, no straight edge or
  rectangle is visible around the clipper; the glow is a smooth round light behind it.

### P5 — Desktop: remove the custom cursor

- Delete the dot + ring cursor from `pointer.js` (lines 22-38 and the cursor part of `frame()`), its CSS
  (motion.css:315-324, including `cursor: none`) and `data-book-word` on `<body>`. The native cursor moves freely.
- Keep magnetic buttons, tilting cards, the card spotlight and the nav pill.

### P2 — Phone layout

1. **Header flush to the top.** On the owner's phone the header sits ~28 CSS px below the top with page content
   visible above it; in desktop emulation it is at `top: 0`. Diagnose on the real phone first (`mtop.getBoundingClientRect().top`,
   computed `padding-top`, `env(safe-area-inset-top)`, `visualViewport.offsetTop`, which browser). Then fix: the
   header touches the top edge in every browser, its solid background also fills the safe-area / status-bar zone, and
   nothing of the page shows above it. Header height on phones ≤ 64 px plus the safe area.
2. **Section navigation on phones** (Usta · Xizmatlar · Fikrlar · Qoidalar · Manzil, only sections that exist,
   localized). Build three switchable variants (`?nav=a|b|c` in preview only), screenshot each at 360 and 390 px, send
   to the owner, keep only his pick:
   - A: a chip strip under the header (horizontal scroll with snap, active chip in red, a sliding indicator like the
     desktop nav pill, scroll-spy by IntersectionObserver, the active chip scrolls into view);
   - B: a "Bo'limlar" button beside the language switch that opens a bottom sheet with big rows (thumb zone);
   - C: like A, but the strip hides on scroll down and returns on scroll up.
   Tap targets ≥ 44 px. Smooth scroll with an offset for the header (+ strip).
3. **Round avatar instead of the big red square** (`.tile--photo` / `.mono`). Two variants for the owner: (a) a large
   circle (≈ 180-220 px on phones) centred above the name; (b) a circle (≈ 120 px) left of the name in one row inside
   the name tile. Same circle when a photo exists (`object-fit: cover`). Keep the moving red gradient and the red ring
   of the header avatar. The circle must leave the clipper visible around it.
4. **Final section readable.** On phones the clipper runs behind "Bos waqıt barında jazılıp qoyıń" and the small text.
   When `#final` enters, the clipper glides to the upper part of the screen and shrinks (≈ 70 %) so the title, button
   and links sit on clear black; no dimming layer.
5. **Wordmark fits.** The outlined "Jaxa Barber" (motion.css:286) is 418 px in a 335 px column. Make it always fit
   the content width and centre it, for any name length (e.g. an inline SVG `<text>` with `textLength` +
   `lengthAdjust="spacingAndGlyphs"`, or a font size from `--nl` as `h1` does). Test with "Jaxa Barber" and a
   20-character name at 360 px.
6. **Remove these lines everywhere** (the owner: "ortiqcha"): the trust line (`.trust` in the hero, `.trust--card` in
   services and `.trust` in `#final`; built in `build.py:142-146`) and the scroll hint `↓ {{ web_m_scroll }}`. Delete the
   now unused texts (`web_m_scroll`, `web_m_trust_cancel`, `web_m_trust_remind`) and fix the text-coverage test. The
   same facts remain in the Rules section (check the qq/uz/ru answers still say them).
7. **Touch targets:** language items are 26 px tall (motion.css:59) → at least 44 px tap area without making the
   switch look bigger (padding / pseudo-element hit area).

### P4 — Transparency in balance

- Today every card is `rgba(20,20,22,.94)` and on phones cards are full width, so the clipper is hidden most of the
  time; the final section has no card at all, so text there sits right on the clipper.
- Give each surface its own level instead of one value: small-text cards (services, rules, reviews, hours) stay
  readable; large-text and decorative surfaces (facts band, name tile, avatar, Instagram tile, gaps) are clearly more
  transparent; on phones keep at least ~15-20 vh gaps between cards so the clipper shows between them.
- Rewrite `test_text_stays_readable_over_the_brightest_frame`: take the brightest pixel actually present in the frames
  (Pillow over `kadrlar/s`, alpha-aware after P1) instead of pure white, and check every text colour against every
  surface alpha: ≥ 4.5:1 for small text, ≥ 3:1 for text ≥ 24 px. Pick the lowest alphas that pass; you may lift the
  muted grey a little, staying inside palette A.
- Before/after screenshots at 390 px (about, services, final) for the owner.

### P3 — Touch-first motion (the phone equivalent of the desktop pointer life)

Desktop `pointer.js` stays for fine pointers. Add a small `touch.js` (coarse pointers, not reduced-motion), using only
`transform` / `opacity`, passive listeners and no layout reads in loops:

- Press feedback on every button and service row: a quick spring scale (≈ .96) plus a red ripple from the touch point
  (pointerdown coordinates into CSS variables). The service row shows its red sweep on press.
- A short `navigator.vibrate(8)` on booking buttons where supported (Android); nothing elsewhere.
- Cards enter with a light 3D settle (rotateX ≈ 6° → 0, translateY 24 px → 0) via CSS scroll-driven animations
  (`animation-timeline: view()`) inside `@supports`, fallback IntersectionObserver classes. Content is never hidden
  without `.js`.
- The clipper leans toward the finger while dragging and, on Android, follows the phone tilt (`deviceorientation`
  without a permission prompt; never ask for iOS motion permission), smoothed, max ±6°. Through the worker message.
- The booking bar (`.fab`) appears with a spring; its glow pulses with opacity on a pseudo-element (no animated
  box-shadow).
- Optional, as a variant for the owner: reviews as a horizontal swipe row with scroll-snap and a peek of the next card.
- Frame cost of all of this must stay inside the P0 acceptance numbers.

### P6 — Languages and letters

1. **Karakalpak (current Latin alphabet, 2016 revision):** A Á B D E F G Ǵ H X Í I J K Q L M N Ń O Ó P R S T U Ú V W
   Y Z Sh C Ch, lowercase a á b d e f g ǵ h x ı i j k q l m n ń o ó p r s t u ú v w y z sh c ch. The capital of
   dotless **ı** is **Í** (U+00CD); dotted **i** → **I**. Use precomposed characters only (Á U+00C1, Ǵ U+01F4, ǵ U+01F5,
   Ń U+0143, ń U+0144, Ó U+00D3, Ú U+00DA, ı U+0131). No apostrophe letters (o', g'), no Cyrillic, no Uzbek ʻ.
   Verify the alphabet against a second source before relying on it (e.g. the 2016 alphabet on Karakalpak official or
   academic sites); if sources disagree, stop and tell the owner.
2. **Uppercase:** CSS `text-transform: uppercase` turns "haqqında" into "HAQQINDA" (wrong; correct "HAQQÍNDA"). For
   `qq`, uppercase in `build.py` with a Karakalpak-aware function (ı→Í, i→I, ǵ→Ǵ, ń→Ń …), render those strings already
   uppercased and set `:lang(kaa)` `text-transform: none` on the affected classes (`.kicker`, `.cat`, `.week em`,
   `.demo-tag`, any other uppercase style). Test: the qq page contains "HAQQÍNDA" and no "HAQQINDA".
3. **Font coverage:** Onest (body) has no glyph for Ǵ ǵ (measured: Unbounded 600/800 has every needed letter; Onest
   400/600 falls back for U+01F4/U+01F5). Fix with the least visible change: an extra `@font-face` limited to
   `unicode-range: U+01F4-01F5` from a font that matches Onest closely, placed right after Onest in `--body`; if no
   close match exists, show the owner 2 body-font candidates that cover Latin Ext-B + Cyrillic. Add a dev check (script
   or test) that both fonts cover every character used in `i18n/*.json` and the rendered pages.
4. **Uzbek, newest alphabet (owner's request):** the 2026 law (signed 2026-10-21, in force from 2027-04-22, phased;
   detailed spelling rules not yet published) replaces Sh→Ş, Ch→Ç, Oʻ→Ö, Gʻ→Ğ; 28 letters + the tutuq belgisi ʼ
   (U+02BC); "ng" is no longer a unit (written the same). Implement:
   - keep `i18n/uz.json` in the current official orthography with the correct characters (ʻ U+02BB in oʻ/gʻ, ʼ
     U+02BC for the tutuq; no ASCII `'`, no backticks): e.g. "soʻm", "Qoʻngʻiroq", "Baʼzi";
   - a build setting `UZ_ALIFBO = "2026"` (default, the owner's choice) that converts every Uzbek string at build time
     (UI texts AND Uzbek data from `data.json`): sh→ş, ch→ç, oʻ→ö, gʻ→ğ with correct case (Sh/SH→Ş, Oʻ→Ö), ʼ kept;
     `"1995"` leaves the text as is. Never touch brand names and URLs (Telegram, Instagram, Yandex, bot usernames);
   - attach suffixes to brand names without an apostrophe ("Telegramda", "Instagramda");
   - tests for the converter (case, ʼ kept, brand names untouched, both settings).
   Say in the report that the law is not in force until 2027-04-22 and one setting switches back.
5. **Russian:** typographic quotes «», non-breaking space inside numbers ("60 000 сум") and before "—" in all three
   languages (so prices never wrap).
6. **The master's own data per language:** `bio`, service `name` / `description` / `category`, `title` and
   `address` may be either a string (as now, Uzbek) or `{"uz": …, "qq": …, "ru": …}`; the page picks its language and
   falls back to Uzbek. Add qq and ru for Jaxa's sample bio and services (mark them for the owner's check). Reviews stay
   in the customer's words. Do not change the bot repo; note in the report that `export_site_data.py` can adopt the
   same shape later.
7. **Native review list for the owner:** Karakalpak is not checked by a native speaker. Send him a short table of every
   qq text you changed or are unsure of (word, meaning, source). Already doubtful: "Eslatpe" (reminder; maybe
   "Eskertpe"?), "Biypul biykar etiw", "tastıyıqlaǵannan". Do not change words without a source or his answer.

### P7 — Hidden editor: Jaxa changes his own site without code

The current data is a test. The master must be able to change his site himself, any time, from his phone, without
code: tap the round logo top-left 3 times → login + password → edit mode → tap anything on the page → a text editor
for exactly that part opens → save → publish to every visitor.

Today the site is plain static files deployed with the Vercel CLI (no Git integration), with no server and no
database, so edits have nowhere to live. Architecture:

1. **Content = defaults + overrides.** `data.json` (sample or bot export) stays the default. Edits are stored as an
   overrides document (`{version, updated_at, fields: {...}}`) in a store. One registry in `build.py` (`EDITABLE`)
   lists every editable field: key, section, type (text / multiline / int / money / minutes / time / phone / url /
   instagram / list), max length, per-language or not, and **owner**: `site` or `bot`. The renderer merges
   defaults ← overrides through this registry only; unknown keys are ignored.
2. **Rendering.** HTML pages are no longer files: `/`, `/qq/`, `/ru/` are rewritten to one Vercel Python function
   that reuses `build.context()` + `templates/usta.html` (no second template) and returns the page with
   `Cache-Control: public, s-maxage=60, stale-while-revalidate=86400` and a cache tag, so visitors still get a
   CDN-cached page instantly and a cold start is never on their path. On publish, purge the tag (Vercel cache
   invalidation by tag) so the change shows at once; the 60 s TTL is the fallback. `static/`, `kadrlar/` and photos stay
   static files with long caching. If the store is unreachable, render from `data.json` (never an error page).
   `build.py` keeps producing a fully static `dist/` too (no-editor mode, tests, local preview).
3. **Store.** Upstash Redis from the Vercel Marketplace (free tier) for overrides, the last 20 versions, sessions /
   rate limits and an audit log. Phase 2: Vercel Blob for photos. Hide all store access behind a small adapter
   (`get_overrides / save_draft / publish / versions / restore`) so the content can later move to the bot's own
   server and database (Vultr, on hold) without touching the editor. Check the current free-tier limits and the Vercel
   Hobby terms before building, and tell the owner the facts (Hobby is for non-commercial use; selling sites to
   masters will need Pro or his own server — his decision). **Ask the owner before creating any store, integration,
   env var or token on his account.**
4. **Auth (server-side only).**
   - Env vars per site project: `EDITOR_LOGIN`, `EDITOR_PASSWORD_HASH` (scrypt or argon2id, never the password),
     `SESSION_SECRET`; plus `OWNER_LOGIN` / `OWNER_PASSWORD_HASH` for the platform owner (support: resets, sample
     switch). `tools/parol.py` prints a hash from a password typed by the owner (`getpass`); Claude never sees, types or
     stores a real password.
   - `POST /api/editor/login` → HttpOnly, Secure, SameSite=Strict session cookie (HMAC-signed, 12 h). Every write
     checks the session and the `Origin` header. Generic error text. 5 failures per IP+login → 15 min lock (in Redis).
   - The master can change his password in the editor (new hash stored in Redis, overrides the env var); the owner
     can reset it. No password, hash or secret ever appears in HTML, JS, logs or the repo.
   - The hidden gesture is only convenience, not security. The API stays `noindex` and returns 401 without a session.
5. **Entry.** In `site.js`: 3 taps / clicks on the header avatar (`.mtop__me .ava`) within 1 s, or opening the page
   with `#tahrir`, opens the login sheet. Taps 2-3 must not navigate. The editor code (`editor.js`, `editor.css`) is
   loaded with a dynamic import only after that; normal visitors download nothing extra (test the page weight).
6. **Editor UX (phone first, Uzbek UI; Russian / Karakalpak UI optional).**
   - Edit mode: a slim top bar "Tahrirlash · n ta o'zgarish · Ko'rib chiqish · Chiqarish · Chiqish"; every editable
     element (`data-edit="<key>"` added by the template) gets a dashed red outline and a small pencil badge.
   - Tap an element → a bottom sheet (side panel on desktop) at ~60 % height so the page stays visible behind it:
     QQ / UZ / RU tabs for per-language fields, a character counter with the field's limit, live preview on the page,
     "Bekor qilish" / "Saqlash". A field that changed in one language shows "QQ/RU tarjimasi eski" on the others (no
     machine translation, no paid API).
   - "Barcha bo'limlar": the whole registry as a list grouped by section, for things that are not visible on screen
     (hours, rules numbers, SEO title / description, collapsed FAQ answers, hidden sample reviews).
   - Lists: services add / delete (with confirm) / reorder by drag and by up-down buttons; hours per day with an "off"
     switch; the place by "Mening joylashuvim" (geolocation, only when he taps it) or a pasted Yandex Maps link.
   - "Saqlash" keeps a draft (visible only in edit mode); "Saytga chiqarish" publishes after a confirm with the list
     of changes; "Versiyalar" restores any of the last 20. Optimistic locking by `version`: a stale save is refused with
     a clear message.
7. **What is editable / not.** Editable (`site`): name, master's first name, title, city, experience years, bio,
   hero beat lines, final title and subtitle, Instagram, phone (+998 format), address and coordinates, services (name,
   description, category, minutes, price, "from"), hours, rules numbers (cancel hours, reschedules, deposit on/off —
   the FAQ text is generated from them), SEO title / description. **Never editable by the master:** rating, rating
   count, visits, review texts (from customers via the bot; he may only hide sample reviews), booking links. Turning
   `sample` off (removes noindex and "namuna" tags) is owner-only. Once the master is linked to the bot (`start` set and
   a bot export exists), services, prices, hours and rules become `bot`-owned: shown read-only with "Botda
   o'zgartiring", so prices never differ between the site and the bot.
8. **Input safety.** Plain text only (HTML escaped by Jinja; reject control characters), length limits from the
   registry, numbers in range (price ≥ 0, minutes 5-600, years 0-70), times HH:MM with open < close, Instagram
   username pattern, phone pattern, links only `https://`. Uzbek input goes through the P6 normalizer (`'` → ʻ / ʼ,
   then the alphabet setting) on render, so he can type the way he is used to.
9. **Local development.** `preview.py` serves the same API with a JSON-file store (`ustalar/<slug>/overrides.local.json`,
   git-ignored) and a dev password from a local env file, so the whole flow is testable offline.
10. **Phase 2 (after the owner tries phase 1):** photos — avatar, about photo, gallery: resize in the browser to
    ≤ 1600 px WebP, strip EXIF / GPS, upload to Vercel Blob through the API (session required), delete old blobs.

Acceptance: on a 390 px phone the owner (as Jaxa) taps the logo 3 times, logs in, changes the bio in UZ and QQ, a
service price and Saturday hours, publishes, and a second phone sees the change within 60 s; a wrong password 5 times
locks for 15 min; the visitor page has no editor code and no new requests; the empty profile works; restoring a
version brings the old text back; with the store down the page still renders from `data.json`.

### Tests to add or update

Converter (Uzbek 2026 / 1995), Karakalpak uppercase, no ASCII apostrophe in `uz.json`, glyph coverage of both fonts,
no `cursor: none` and no `.cur` in the shipped CSS/JS, no `filter`/`backdrop-filter` in rules that run while scrolling
(beats, `.rise`, header), wordmark fit markup, removed trust/hint texts, per-language data fields with fallback,
readability test per surface (P4), frame budgets with alpha. Editor: login (right / wrong / lockout, cookie flags,
Origin check), 401 without a session, every registry field validates, `<script>` typed by the master is escaped,
`bot`-owned and never-editable fields are refused by the API (not only hidden in the UI), merge of defaults +
overrides, versions + restore, optimistic lock, store-down fallback, no secret strings in built files, visitor page
does not load `editor.js`. Keep `pytest -q` green.

### Verification and report

- Preview: `.venv/Scripts/python preview.py jaxabarber` (and the empty profile). Widths 360, 390, 412, 430 (portrait)
  and 844×390 (landscape); desktop 1280, 1440, 1920. All three languages.
- For every owner point (cursor, wordmark, round avatar, freezing, square/circle, header gap, section nav, removed
  lines, touch motion, transparency, letters) attach a before/after screenshot and the P0 numbers.
- Variants (nav, avatar, optional reviews row) go to the owner first; build the rest meanwhile.
- Append to `HISOBOT.md` in short plain Uzbek: what changed, how to check on the phone, what he must choose or check
  (variants, Karakalpak words, the alphabet date), and a short "Jaxa uchun qo'llanma" (how to open the editor, edit,
  publish, restore, change the password). Do not deploy; ask him for the OK to run
  `cd dist/jaxabarber && npx vercel deploy --prod --yes` (with P7 the deploy also carries the functions and needs the
  env vars he set himself).
- Update `CLAUDE.md` briefly: the site is no longer "never talks to a server" — pages are rendered by a function from
  `data.json` + overrides; list the env vars by name only.
