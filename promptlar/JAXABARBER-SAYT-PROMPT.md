# JaxaBarber sayti: to'liq tuzilma va prompt (2-versiya, 2026-11-13)

Birinchi versiya faqat bosh qismni (mashinka) qamragan edi. Bu versiya butun saytni qamraydi.
Prompt inglizcha (model shunda aniqroq ishlaydi), saytdagi matnlar o'zbekcha va ruscha bo'ladi.

## Sayt tuzilmasi (12 bo'lim)

| № | Bo'lim | Nima ko'rsatadi | Ma'lumot qayerdan | Holati |
|---|---|---|---|---|
| 1 | Tepa panel | Usta nomi, bo'limlarga havolalar, til, "Yozilish" | bot | bor (havolalarsiz) |
| 2 | Bosh ekran | Mashinka videosi surganda aylanadi, 4 ta sarlavha, reyting, ochiq/yopiq | bot + video | bor |
| 3 | Raqamlar | 3–4 ta katta raqam: tajriba yili, tashriflar soni, reyting, eng arzon narx | bot | yo'q |
| 4 | Usta haqida | Rasm, ism, mutaxassislik, qisqa tarjimai hol, Instagram | bot | yo'q |
| 5 | Xizmatlar va narxlar | Toifalar bo'yicha, davomiylik, narx, har birida "Yozilish" | bot | bor |
| 6 | Qanday yozilaman | 3 qadam: xizmatni tanlang → vaqtni tanlang → eslatma keladi | matn | yo'q |
| 7 | Ishlarim | Rasmlar to'ri, bosganda kattalashadi, surib o'tkaziladi | bot | qisman (kattalashmaydi) |
| 8 | Mijozlar fikri | Oxirgi 6 ta sharh, usta javoblari, o'rtacha baho | bot | bor |
| 9 | Qoidalar (savol-javob) | Deposit, bekor qilish, ko'chirish, kechikish | botdagi sozlamalar | yo'q |
| 10 | Ish vaqti va manzil | Hafta jadvali, bugun belgilangan, xarita, yo'l ko'rsatish, telefon | bot | bor (xaritasiz) |
| 11 | Oxirgi chaqiriq | Katta sarlavha + "Telegram orqali yozilish" | matn | bor |
| 12 | Pastki qism | Instagram, telefon, "Navbat orqali" | bot | qisman |

Telefonda "Yozilish" tugmasi doim ekran pastida turadi (bor).

## Prompt

```text
Finish the "motion" salon page of the Navbat project as a COMPLETE one-page site for a barber (the showcase is
"JaxaBarber"); it must stay a template that works for any other master by swapping frames, photos and data.

ALREADY BUILT (keep, do not rewrite): web/templates/salon_motion.html, web/static/motion.css, web/static/motion.js,
enabled by SITE_TEMPLATE=motion. Graphite #1d1e21 + cream #f3efe6 + ONE brass accent #c8a26a. The hero is an image
sequence (web/static/motion/clipper/{d,m}/000..119.webp, cut from a real video of the barber's red-and-gold clipper)
scrubbed by scroll on a canvas fixed behind the whole page; content sits in colourless glass cards in the middle.
Preview without a database: python scripts/preview_site.py -> http://localhost:8010/jaxabarber and /bosh (empty).
Read CLAUDE.md ("Site, motion page") first.

THE FULL STRUCTURE (top to bottom). Sections marked NEW are missing today.
 1. Top bar: the name as text, the 3-language switcher, anchor links to the sections that exist on this page, language, "Yozilish". NEW: the anchor links
    (hidden on phones behind a compact menu or dropped; never a hamburger that hides the booking button).
 2. Hero: as built (4 text beats over the clipper).
 3. NEW Facts: 3-4 big numbers counted up when they enter the screen, ONLY from real data: years of experience,
    completed visits, rating with the number of ratings, the lowest price. A fact without data is not shown; fewer
    than 2 facts = the section is not shown.
 4. NEW About the master: photo (or initials on a brass ring when there is none), name, speciality, bio, Instagram.
    Without a bio the section shows only the photo line; without photo AND bio it is not shown.
 5. Services and prices: as built; keep categories, duration, price "...dan", a booking button per service.
 6. NEW How booking works: 3 numbered steps (choose a service -> choose a time -> a reminder comes in Telegram),
    one line each, ends with the booking button. Static text, always shown.
 7. Works: as built, plus NEW a lightbox (keyboard, swipe, close button, no library) instead of opening a new tab.
 8. Reviews: as built.
 9. NEW Rules (FAQ accordion, <details>): how to cancel or move a booking (salon.cancel_before_hours,
    max_reschedules), the deposit rule when the master uses a deposit (3 free hours after the master confirms the
    payment; docs/08 par. 26), what happens when the client is late. Only rules that apply to this master.
10. Hours and place: as built, plus NEW the Yandex map widget (CSP already allows the frame) when coordinates exist.
11. Final call: as built.
12. Footer: NEW phone and Instagram links next to "Navbat orqali".

LANGUAGES: Karakalpak, Uzbek, Russian (the owner's request)
- Three languages on the site: qq (Qaraqalpaqsha, Latin script), uz (O'zbekcha), ru (Русский). A switcher in the
  top bar shows all three; ?lang=qq|uz|ru; <html lang> and hreflang links for each; the default is uz.
- The BOT stays uz + ru: do not add a third language to app/i18n.py TEXTS (tests/test_i18n.py checks parity for the
  whole bot). Put the Karakalpak site texts in their own module (for example web/i18n_qq.py: every web_* key the
  page uses, weekday and month names, price and duration words) with a test that it covers every key the motion
  template uses; a missing key falls back to Uzbek, never to a raw key.
- Text typed by the master (name, bio, service names, reviews) is shown as written in every language.
- Karakalpak wording must be checked by the owner (he lives in Karakalpakstan): list the translated strings in the
  final report so he can correct them.

PROFESSIONAL DESIGN (treat this as the main quality bar, not decoration)
- Type: two families only, Unbounded (display) and Onest (text). One modular scale (1.25) from 13 px to the hero
  size; display lines 0.95-1.08 line height and slight negative tracking; body 16-18 px, 1.5 line height, lines of
  45-75 characters; kickers 12 px uppercase with 0.2em tracking. Numbers in prices are tabular.
- Space: an 8 px grid; one content width (max 1040 px) and one card width (max 760 px); section spacing follows one
  rhythm (large / medium / small), never ad hoc values. Generous empty space around the clipper.
- Colour: graphite, cream, ONE accent (brass). Red belongs only to the clipper, never to UI. Text contrast at least
  4.5:1 over the moving picture too (measure the worst frame; dim the canvas or raise the card tint until it holds).
- Hierarchy: one primary action per screen (book); secondary actions are outlined; nothing else is filled brass.
- Details: consistent corner radius (26 cards / 999 buttons / 14 media), hairline borders, visible focus rings,
  touch targets at least 44 px, hover only where there is a pointer, no layout shift while frames load, images with
  width and height, real Uzbek / Karakalpak / Russian typography (correct quotes and apostrophes: oʻ gʻ in uz,
  « » in ru), no widows in headings.
- Check like a designer before calling it done: screenshots at 375, 768, 1280 and 1920 px in all three languages,
  with the longest realistic name and service titles; fix every wrap, overlap and orphan you see.

THE MASTER (from his public Instagram @jaxa_barber, to confirm with him before publishing)
- "Jaxa Barber", Nukus; a men's barbershop; 10+ years of experience; "10 000+ happy clients"; he owns the salon.
  These are HIS claims: show them only as his own words in "About" (or as data once the bot has it), never as
  numbers the site counted.
  LOGO: not part of this task (the owner will have it made separately). Until then the top bar shows the name as
  text; do not draw or generate a logo.

MOTION (keep it light; phones first)
- One scroll story only: the clipper. No second video (the owner has no free generations left). Variety comes from
  the built "drift" (turn + scale behind the content) and from section-level motion: numbers counting up, the steps
  of section 6 lighting up one by one, cards rising a little. Nothing is ever hidden without JS.
- The clipper must not fight the text: while a card with long text (reviews, rules) is in the middle of the screen,
  dim the canvas further; between cards bring it back.

ANIMATIONS TAKEN FROM MOTIONSITES (the owner asked for them)
From "Freight Scroll Hero" (already opened; its prompt text is the reference):
- Headline lines that rise one after another along the object's axis and leave through the top (hero beats: split
  each beat into lines, one span per line, staggered).
- Blocks mirrored across the object: on desktop the Facts (section 3) sit left and right of the clipper, right-
  aligned on the left side and left-aligned on the right side, each with a small icon near the axis; on phones they
  become one centred column.
- A two-part scroll mapping with a "knee": while text is on screen the object moves through less than half of its
  frames, and it finishes its motion only after the last block has left.
- A takeover at the end of the hero: the picture brightens / the ring closes and the next section rises out of it,
  instead of a hard edge.
- The typographic review layout: name and role on the left, the quote large on the right, hairline rules between
  rows, no photos (use it for Reviews on desktop; cards stay on phones).
The free MotionSites plan has 2 prompt opens left. Before building, ask the owner whether to spend them on
"cordex" (dark product close-up: lighting and type of a product hero) and "digital-experiences" (a full dark
cinematic landing: section rhythm, serif + sans pairing). "obsidian" is premium and locked: imitate its look
(huge centred type behind / around one object, gold accent) from the preview only, never copy its code.
Every MotionSites idea must follow the RULES below (no hidden content without JS, phones first, one accent).

DATA
- Everything from web.main.load_salon_page; add what is missing with as few queries as possible (the page loads in
  7 queries today; a test counts them - raise the number only with a reason and say so). New fields: completed
  visits count, cancel_before_hours, max_reschedules, deposit mode. The web service stays read-only.
- Every booking link through app/services/deeplinks.py. Texts through app/i18n.py in BOTH uz and ru.
- Reviews show the client's first name only.

RULES
- An EMPTY profile (no photos, reviews, address, bio) must still look complete: /bosh is what the owner judges.
- No national ornaments. No brand names or logos of the clipper's maker anywhere.
- Plain JS, no framework, no WebGL. prefers-reduced-motion and Save-Data get the static page.
- Do not touch the bot. One commit per finished section group; tests green before every commit.

BEFORE BUILDING
Show the owner the section list above as a simple wireframe (phone and desktop) and wait for his OK or changes.
For every visual choice with more than one reasonable answer, show 2-3 variants first.

DONE MEANS
/jaxabarber shows all 12 sections with demo data; /bosh shows only the sections that make sense for an empty
profile and no gaps; phone and desktop checked in the browser; pytest green. Report: what was built, what was not,
what was not verified (real phone, Instagram and Telegram in-app browsers), total page weight.

LATER, NOT IN THIS TASK
- The Navbat landing page that sells the service to masters ("ulaning"), with JaxaBarber as the live example.
- The catalog page (find a master by district / on the map).
- Putting the site on the internet (server and domain are on hold until the owner says so).
```

## Sizdan kerak bo'ladigan narsalar

- Jaxaning o'zi haqida 2–3 jumla (necha yil ishlaydi, nimaga ixtisoslashgan)
- Jaxaning 1 ta rasmi va 6–10 ta ish rasmi
- Instagram manzili
- Xizmatlar va narxlar botda to'ldirilgan bo'lishi kerak
