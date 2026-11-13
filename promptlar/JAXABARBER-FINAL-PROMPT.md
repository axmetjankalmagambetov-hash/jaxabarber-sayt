# JaxaBarber sayti — yakuniy prompt (Claude Opus 5.5 uchun), 2026-11-14

Bu fayl hamma fikrlarni bitta joyga yig'adi: kechagi 7 ta kamchilik, mashinka sifati, 360° harakat va odamlar
psixologiyasi. Prompt inglizcha (pastda). Oldingi ikki fayl (tuzilma va tillar; rang va sichqoncha) git tarixida.

> **2026-11-13 izohi:** bu prompt bajarilgan (bot commit 4b6eec7). Ichidagi fayl yo'llari ESKI (sayt o'shanda bot ichida
> edi): yangi yo'llar `CLAUDE.md` ning History bo'limida. Hisobot endi `HISOBOT.md` da.

## Qisqa tahlil (o'zbekcha)

### Nega mashinka xira ko'rinadi (o'lchab chiqildi)

| Sabab | Raqam |
|---|---|
| Asl video past sifatli | 940×940 piksel, 5 soniya, 24 kadr/s, 2,8 Mbit/s (720p da yasalgan) |
| Saytga yana kichraytirib, siqib qo'yilgan | kompyuter: 800 px, WebP sifat 70 (bitta kadr ~12 KB); telefon: 540 px, sifat 66 (~7 KB) |
| Ekranda kattalashtirib chiziladi | MacBook 2x: 800 px kadr 1728 px ga cho'ziladi (**2,2 marta**); iPhone 3x: 540 px → 1381 px (**2,6 marta**) |
| Kadrlar kam | 120 kadr 440vh ga: har ~40 px surishda kadr "sakraydi" |
| Kadrlar orasida silliq o'tish yo'q | kadr birdan almashadi |
| Qora fonda "zinapoya" (banding) | qattiq siqilgan qorong'i gradient |

Xulosa: muammo faqat 720p da emas. Biz uni yana kichraytirib, siqib, keyin 2–2,6 marta cho'zyapmiz.

### Yechim (qisqasi)

1. **Yangi manba video:** kamida 1080p (yaxshisi 1440–2160), 10–12 soniya, 360° aylanish, oldinga-orqaga tebranish.
   Higgsfield'ga tayyor prompt va sozlamalar shu faylning oxirida.
2. **Saytda kadrlar to'g'ri o'lchamda:** telefon 1080 px, kompyuter 1600 px, AVIF formatda (WebP zaxira), hech
   qachon 1,1 martadan ko'p cho'zilmaydi.
3. **Kadrlar orasida silliq o'tish** (ikki qo'shni kadrni aralashtirib chizish) — surish qancha sekin yoki tez
   bo'lmasin, sakrash yo'qoladi.
4. **Harakat:** surganda aylanadi; to'xtaganda prujinadek ozgina orqaga qaytadi; tinch turganda o'zi sekin
   tebranadi; sichqonchaga qarab og'adi.

### Psixologiya: odamlarga nima yoqadi, nima yoqmaydi

Mijoz — Nukusdagi 16–45 yoshli erkak, saytni Instagram yoki Telegram'dan telefonda ochadi, mobil internetda.

- **Yoqadi:** 3 soniyada kim, qayerda, qancha va qanday yozilishni tushunish; ustaning yuzi; haqiqiy ish rasmlari;
  haqiqiy sharhlar; ochiq narx; bitta katta "Yozilish" tugmasi bosh barmoq yetadigan joyda; tez ochilish;
  "bepul bekor qilish" kabi xavfni kamaytiruvchi gaplar; o'z tilida matn.
- **Yoqmaydi:** uzoq yuklanish; ma'lumotga yetish uchun juda ko'p surish (hozir bosh qism 4,4 ekran!);
  narxning yashirilgani; soxta sharhlar; qalqib chiquvchi oynalar; mayda tugmalar; harakatlanayotgan rasm ustidagi
  o'qilmaydigan matn; bir vaqtning o'zida ko'p narsa harakatlanishi.

## Prompt

```text
You are a senior product designer and front-end engineer. Turn the "motion" salon page of the Navbat project
(showcase: "Jaxa Barber", Nukus; live demo https://jaxabarber.vercel.app) into a page that looks premium on a phone
and on a 2x laptop screen, sells the barber in 3 seconds and makes booking effortless. Work in the existing code; do
not start a new project.

================================================================================================================
0. READ FIRST, AND THE HARD RULES
================================================================================================================
Read: salon_ochret-bot/navbat-bot/CLAUDE.md (section "Site, motion page"), JAXABARBER-SAYT-PROMPT.md (structure, three
languages), JAXABARBER-SAYT-PROMPT-V3.md (palette and pointer ideas), the memory note "navbat-site-feedback-2026-11-13".
Code: web/templates/salon_motion.html, web/static/motion.css, web/static/motion.js, web/main.py (motion_facts,
motion_rules, the qq branch), web/i18n_qq.py, scripts/video_to_frames.py, scripts/export_demo_site.py,
scripts/preview_site.py, tests/test_web_motion.py.

Current state: palette A (black #0A0A0B + the clipper's red #E5243B, text accent #FF5A6A) is committed (be5d247) but
NOT deployed; the live demo still shows the old graphite + brass page.

Hard rules (the owner set them; break none):
- Show before you build. Every visual decision with more than one reasonable answer: 2-3 variants first, wait.
- Never spend Higgsfield credits, start a trial or buy anything without the owner's explicit "yes" in chat. State the
  cost first. Never redeploy to Vercel without his OK.
- Never remove content he has already seen without asking. Never present invented data as real: sample reviews keep
  a small "namuna / úlgi / пример" tag; no made-up phone numbers.
- Three languages complete (qq in web/i18n_qq.py, uz + ru in app/i18n.py). No logo work (made separately). No national
  ornaments. No brass, brown or beige in the UI.
- Phones first: Instagram and Telegram in-app browsers, mobile internet. Content is never hidden without JS;
  prefers-reduced-motion and Save-Data get a calm static page.
- One step at a time, tests green before every commit, report in Uzbek in NAVBAT-V2-HISOBOT.md after each step.

================================================================================================================
1. THE CLIPPER: MAKE IT SHARP (measured diagnosis -> fixes)
================================================================================================================
Diagnosis (measured 2026-11-14):
- Source higgsfield/mashinka-higgsfield.mp4 is 940x940, 5 s, 24 fps, 2.8 Mbit/s (generated at 720p).
- Frames are re-encoded smaller: d = 800 px WebP q70 (~12 KB each), m = 540 px WebP q66 (~7 KB).
- The canvas then upscales them: 2.2x on a 2x laptop (800 -> 1728 device px), 2.6x on a 3x iPhone (540 -> 1381).
- 120 frames over a 440vh hero = a visible jump every ~40 px of scroll; frames switch with no blending.
- Heavy compression bands the dark background.

1a. A NEW MASTER VIDEO (the owner's choice; show the cost before anything is spent)
  A new video in Higgsfield, image-to-video with start_image AND end_image = the same frame
  (higgsfield/boshlangich-kadr.png, the current first frame) so it loops seamlessly:
    model seedance_2_5 (or kling3_0), 1:1, 1080p (2160p/4k if the budget allows), 10-12 s, generate_audio false.
    Camera: locked, centred, product turntable framing, the clipper fills ~70 % of the frame.
    Background: one flat pure black (#000000 or #0A0A0B), no floor, no vignette, no gradients (so the page colour can
    match it exactly).
    Motion script, continuous, no cuts:
      0-25 %  a full 360 degree yaw turn, with a gentle 10-15 degree rocking tilt (forward, then back);
      25-55 % the parts separate along the long axis while the whole group keeps turning the other way;
      55-80 % the exploded group pitches over (nose dips forward, then swings back) and rolls a quarter turn;
      80-100% the parts come home and the clipper settles into the exact start pose.
    Prompt words: "photorealistic product commercial, red metallic barber clipper with gold blade and gold cap,
    studio rim light, crisp micro detail, no text, no logos, no letters, no people, no hands, seamless loop".
    Reference images: the owner's 2 photos of the barber's clipper (BaByliss-style red/gold) + the current first frame.
    Before generating, get_cost and tell the owner the price; the account had 10 credits on the free plan (a 5 s 720p
    Seedance clip cost 35), so this needs a paid plan or the trial: his decision.
    The owner may also generate it himself in the Higgsfield web app with the ready-to-paste prompt at the end of
    JAXABARBER-FINAL-PROMPT.md; then take his file from Downloads.
  Do NOT upscale or frame-interpolate the old 940 px video (the owner ruled that path out).
  Until the new video exists, the pipeline (1b, 1c) runs on the current video.
  Keep every master video in D:/Proyektler/Salon_ochret/higgsfield/ and never overwrite one.

1b. FRAMES THAT MATCH THE SCREEN (scripts/video_to_frames.py)
  - Three sets, centre-square crop, sizes chosen by DRAWN device pixels, never upscaled more than 1.1x:
      s = 480 px  (instant preview, every frame, loads first)
      m = 1080 px (phones)
      d = 1600 px (laptops and desktops; 2048 if the source allows)
  - 240-300 frames (10-12 s x 24 fps). Fewer only if the weight budget forces it.
  - Format: AVIF (10-bit, quality ~60, speed 6) with a WebP q82-85 fallback; pick at runtime with a one-pixel AVIF
    decode test. Budget: phone set <= 6 MB, desktop set <= 12 MB; report the real numbers.
  - Add 1-2 % noise before encoding the dark areas (dither) so the black never bands.

1c. DRAWING (web/static/motion.js)
  - Choose the set from drawSize * min(devicePixelRatio, 2): <= 600 -> s, <= 1200 -> m, else d.
  - Load s for all frames first (scrubbable at once), then upgrade frames NEAR the current position to m/d first
    (a moving window of +-30 frames, then the rest); never block scrolling on loading. Pre-decode with
    createImageBitmap where available. Drop the "100 %" counter; show the s frame immediately instead.
  - ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high".
  - Blend neighbours: draw frame floor(x) and, with alpha = frac(x), frame ceil(x) on top. Smooth at any scroll speed.
  - The frame background must equal the page background exactly: sample it once, set it on <body>, and feather the
    frame edges with a radial mask so a square edge can never show.

================================================================================================================
2. MOTION: 360 DEGREES, BACK AND FORTH, ALIVE BUT CALM
================================================================================================================
  - Hero (scroll-driven): scroll scrubs the master video (turn, explode, pitch, reassemble). Shorten the hero:
    300vh on phones, 360vh on desktop (it is 440vh now: too much scrolling before any information).
  - Spring settle ("back and forth"): progress follows scroll through an under-damped spring (stiffness ~120,
    damping ~14): when the thumb stops, the clipper overshoots a little and swings back into place.
  - Idle life: after 1.5 s without scrolling, the clipper rocks gently around the current frame (+-6 frames ping-pong
    over ~3 s, ease-in-out) plus +-2 degrees rotation. Stops instantly when scrolling resumes.
  - Behind the content (after the hero): the loop runs forward or backward with the scroll direction (ping-pong),
    the picture slowly drifts (rotation +-8 deg, scale 0.95-1.08) so it never repeats the same way.
  - Pointer (fine pointers only): the canvas tilts toward the cursor (max 5 deg, perspective) and shifts 12 px.
  - Only ONE thing moves strongly at a time: while a text card is in the middle of the screen, the clipper's motion
    amplitude halves (it is never dimmed or blurred: the owner disliked the haze).
  - prefers-reduced-motion: the first frame, no idle motion, no spring, no tilt.

================================================================================================================
3. THE OWNER'S OPEN FEEDBACK (2026-11-13) - all must be done
================================================================================================================
  1. Header: a 36 px round avatar of the master next to the name (photo; without one, his initial on the accent),
     2 px accent ring, click -> About.
  2. Colour: palette A is chosen (black + clipper red). Keep it crisp: no grey glass fog, no brass anywhere.
  3. Bright, not dull: deep black + one soft red glow behind the clipper + 3 % film grain; cards are solid surfaces
     (#141416, hairline, deep soft shadow), never translucent grey.
  4. The bottom "sample page" bar: removed (keep the tag on each sample review).
  5. Facts: one clean band under the hero, three cells divided by hairlines: years of experience, rating with count,
     clients served. The lowest price moves into the Services heading ("60 000 so'mdan"). No floating numbers.
  6. About the master: a bento grid instead of one card: large portrait tile, the name in display type, speciality and
     years chips, his own words as a big quote, an Instagram tile with 4 work photos (or a big "@jaxa_barber" link card).
  7. Pointer interactions (desktop): magnetic buttons (max 8 px, spring back), cards tilt toward the pointer (max 6 deg)
     and lift 4 px, a red spotlight follows the pointer inside cards, a sliding highlight in the nav pill, a small
     custom cursor (dot + lagging ring; on booking buttons the ring grows and shows the word for "Book"). Phones:
     :active scale(.97) feedback only. Plain JS, one pointermove listener, transforms only.

================================================================================================================
4. DESIGN FOR PEOPLE (psychology -> concrete rules)
================================================================================================================
Audience: men 16-45 in Nukus, arriving from Instagram or Telegram on a phone, often on mobile data; Karakalpak, Uzbek
or Russian speakers. They decide in seconds and book with a thumb.

  First 3 seconds (the 5-second test): above the fold on a 375x667 phone show the master's face (avatar), name,
    "Barber · Nukus", rating "★ 4.9 (37)" when real, and ONE big "Yozilish" button. No scrolling needed to act.
  Trust before the ask: real face, real work photos, reviews with first names, years of experience, a map, Instagram.
    Put one short trust line next to every booking button ("Bepul bekor qilish · 2 soat oldingacha",
    "Eslatma Telegram'da keladi") - it lowers the fear of committing (loss aversion).
  Transparent prices: price on every service, "...dan" when it varies. Hidden prices make people leave.
  Fewer choices (Hick): at most 4-6 services visible, the most booked one marked "Ko'p tanlanadi" (only from real data).
  Thumb zone (Fitts): the primary button is >= 52 px tall and sits in the lower third on phones; the sticky booking
    bar appears after the first scroll and hides when another booking button is on screen.
  One primary action: only booking buttons are filled red; everything else is outlined or text.
  Speed is trust: content and the first clipper frame within ~1.5 s on 4G; nothing waits for the full frame set; no
    loading screen.
  Motion with purpose: motion explains or delights, it never blocks reading; never more than one strong movement at a
    time; no scroll-jacking (normal scrolling everywhere); no autoplay sound; no pop-ups.
  Readability: text never sits on a busy moving picture without a solid surface; contrast >= 4.5:1 (keep the test).
  Peak-end: the final screen is memorable (big call to action, the clipper in its ring, "Telegram orqali yozilish")
    and the booking itself happens in one tap into the bot.
  Speak their language: the language switcher always visible; Karakalpak texts reviewed by the owner.
  Honesty: no fake urgency, no fake reviews, no invented numbers presented as real.

================================================================================================================
5. ORDER OF WORK AND GATES
================================================================================================================
  Step 1  Present (no code): the new video plan with its cost, and a static mockup (phone + laptop) of the
          new header, hero, facts band and About bento in palette A. Wait for the owner.
  Step 2  Frame pipeline and drawing (1b, 1c) with the CURRENT video, so the code is ready; measure sharpness
          (screenshots at 375@3x and 1440@2x) and weights.
  Step 3  New source video (1a) only after his "yes" to the cost; cut it with the new pipeline.
  Step 4  Motion (2).
  Step 5  Feedback items (3) and the psychology rules (4).
  Step 6  Check: 375, 768, 1280, 1920 px; qq / uz / ru; the empty profile (/bosh); reduced motion; a slow-4G
          throttle. Then the owner looks at the local preview (python scripts/preview_site.py).
  Step 7  Only after his OK: scripts/export_demo_site.py and `npx vercel deploy --prod --yes` in jaxabarber-sayt.

DONE MEANS
  On a 3x phone and a 2x laptop the clipper is crisp (no visible upscaling, no banding, no square edge), turns 360
  degrees, rocks back and forth and settles with a small swing; the first screen shows face, name, rating and the
  booking button; all 7 feedback items are visible; tests are green; the report lists frame sizes, total weights,
  load time on throttled 4G, and what was NOT verified (real phones, in-app browsers).
```


---

## Higgsfield uchun tayyor video prompt (o'zingiz yoki men ishga tushiramiz)

Rasmlar tayyor, `D:\Proyektler\Salon_ochret\higgsfield\` papkasida:
- `boshlangich-kadr.png` — butun mashinka (boshlang'ich va oxirgi kadr shu bo'ladi, shunda video uzluksiz aylanadi)
- `orta-kadr.png` — sochilgan holat (faqat B variant uchun)

### Sozlamalar

| Sozlama | Qiymat |
|---|---|
| Model | Seedance 2.5 (boshlang'ich va oxirgi kadrni qabul qiladi). Bo'lmasa Kling 3.0 |
| Rejim | Image to video |
| Start frame | `boshlangich-kadr.png` |
| End frame | `boshlangich-kadr.png` (xuddi o'sha rasm) |
| Reference (agar maydon bo'lsa) | mashinkaning 2 ta rasmi (yonboshdan va tig'i yaqindan) |
| Nisbat | 1:1 |
| Sifat | 1080p (pul yetsa 4K) |
| Davomiylik | 10 soniya |
| Ovoz | o'chiq |
| Generatsiya soni | 1 |

**Generate'dan oldin narxga qarang.** 10 soniyali 1080p video 5 soniyali 720p dan (35 kredit) ancha qimmat bo'ladi.

### A variant: bitta 10 soniyali video (tavsiya)

**Prompt:**

```text
Photorealistic product commercial of the red metallic barber hair clipper from the start frame, gold blade, gold
taper lever and gold bottom cap, knurled red grip. Locked-off camera, the clipper stays centred and fills about 70 %
of the square frame the whole time. One continuous shot, no cuts, smooth slow motion, 24 fps.
0-2.5 s: the clipper makes one full 360-degree turn around its vertical axis while gently rocking its nose forward
and back by about 12 degrees.
2.5-5.5 s: it separates into its parts along its long axis (blade, guard, gold plate, motor, battery, red shells,
gold cap, tiny screws), and the whole exploded group keeps turning slowly the other way.
5.5-8 s: the exploded group pitches over, the nose dips toward the camera and swings back, and it rolls a quarter
turn, revealing the inside.
8-10 s: every part flies back into place and the clipper settles into exactly the same pose as the start frame.
Pure flat black background, the same black as the start frame, only the faint soft shadow under it, studio rim light
from the upper left, crisp micro detail on the metal, sharp focus, no motion blur, no depth-of-field blur.
The gold plate is plain and smooth.
```

**Negative prompt (maydon bo'lsa):**

```text
text, letters, logo, brand name, engraving, watermark, numbers, hands, people, extra parts, deformed parts, melting,
morphing shapes, background objects, floor, table, smoke, particles, vignette, gradient background, camera shake,
zoom, cut, flicker, motion blur, low resolution
```

### B variant: ikkita 5 soniyali video (10 soniya qimmat bo'lsa)

1. **1-video:** Start = `boshlangich-kadr.png`, End = `orta-kadr.png`, 5 soniya.
   Prompt: A variantdagi matnning **0-5,5 s** qismi ("one full 360-degree turn ... keeps turning slowly the other way").
2. **2-video:** Start = `orta-kadr.png`, End = `boshlangich-kadr.png`, 5 soniya.
   Prompt: A variantdagi matnning **5,5-10 s** qismi ("the exploded group pitches over ... same pose as the start frame").

Qolgan sozlamalar va negative prompt bir xil. Ikkalasini men bitta videoga ulayman, ular bir-biriga uzluksiz ulanadi.

### Video tayyor bo'lgach

Faylni yuklab olib, `Downloads` papkasida qoldiring va menga ayting. Men uni `higgsfield/` papkasiga ko'chiraman,
eskisining ustidan yozmayman va yangi kadrlar quvuri bilan saytga qo'yaman.
