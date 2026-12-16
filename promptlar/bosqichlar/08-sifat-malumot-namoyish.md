# Stage 8: Real data, texts through Tilmoch, SEO, full quality pass, demo to Jaxa

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt`. Overview: `promptlar/JAXABARBER-BOSQICHLAR.md`. Needs stage 7 done.
> Start only after the owner's "ha". First load `superpowers:writing-plans`, write the plan to
> `docs/superpowers/plans/2026-MM-DD-bosqich-08.md`, then execute it.

## Goal
The site carries Jaxa's real information, clean texts in 4 languages, correct SEO for launch, and passes a full quality,
performance, accessibility and security review on real phones. It is shown to Jaxa on the test address and he approves it.
After this stage, only the move to Livops (stage 9) is left.

## In scope
Real data entry (through the admin, with the owner); sample content decisions; Tilmoch proofreading/translation (free tier);
Karakalpak check by a person; SEO (meta, Open Graph, JSON-LD, sitemap, robots, noindex while samples remain); audits;
fixing what the audits find (visual fixes as variants); demo on Vercel; launch checklist for stage 9.

## Out of scope
Livops, domain (9). Payments (10). The AI assistant. New features. A paid Tilmoch plan or any purchase without his "ha".
Admin "Translate" button (ask whether he wants it; if yes, it is its own small stage after launch).

## Read first
`CLAUDE.md`; `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` §4 stage 8, §7, §9 (open questions); the overview table;
`DESIGN_HANDOFF.md`; `data/i18n.js` (`STRINGS`, `CAPS()`, `HTML_LANG`); `alifbo.py` (Uzbek current → 2026 alphabet) and
`tests/test_alifbo.py`; `index.html` `<head>`; the latest `HISOBOT.md` sections; `docs/` audit notes if any.

## Skills and tools to load
`superpowers:writing-plans`, `superpowers:verification-before-completion`, `audit-suite:full-audit` (or at least
perf, ux, a11y, prod-readiness lenses), `jury` (scored review of the finished site), `searchfit-seo` (`seo-audit`,
`technical-seo`, `schema-markup`, `on-page-seo`), `security-review` + `claude-security:claude-security` (full scan),
the `sayt-dizayn-auditor` agent, `design:accessibility-review`, `design:ux-copy`; the **Tilmoch connector**
(`my_limits`, `proofread`, `translate`, `polish`, `add_glossary_term`, `my_glossary`; check `my_limits` before every batch).

## Tasks

### Task 1: Real data (with the owner)
- Give the owner a short Uzbek checklist to collect from Jaxa: each real master (photo, name, experience, specialties,
  services with minutes and prices), real work photos (with the client's consent to publish), products (photo front/back,
  name, volume, price, stock, MXIK code if known), courses (program, price, dates), full address, phone, map point,
  Instagram, working hours, delivery fee and area, the "site numbers" (years, clients) — only true numbers.
- Enter them through `/admin` (the owner, or you with his "ha" on his staff session). Never type a fact he did not give.
- Samples (Dawlet, Azamat, sample works/products/bundles/courses): ask per item — delete, deactivate, or keep with the
  ÚLGI/NAMUNA tag. Do not remove anything he has seen without his explicit answer.

### Task 2: Texts through Tilmoch (free tier first)
- Inventory: `data/i18n.js` + every multilingual DB field. Count characters/words per language; compare with `my_limits`
  (free tier on 2026-12-14: 20 000 translation characters and 3 000 proofreading words per day). Plan batches over days;
  if the free tier is not enough, ask the owner before any paid plan.
- Glossary first: `add_glossary_term` for names that must not change (Jaxa Barber, Fade, Skin Fade, Taper, Nókis/Nukus,
  product brand names).
- Uzbek: the site shows the 2026 alphabet (Ş Ç Ö Ğ). Proofread the CURRENT-orthography source: convert 2026 → current with
  a small reverse map next to `alifbo.py` (add tests: round trip current → 2026 → current is identity on the site texts),
  proofread, then convert back. No `ʻ`/`ʼ` may remain in shown Uzbek (test).
- Russian: `proofread`. English: `polish` (keep it short and plain).
- Karakalpak: try Tilmoch on a small sample first and show the owner; the final check is by a native speaker (the owner
  names the person). Capitals only via `CAPS()` (ı → Í).
- Missing translations: `translate` from uz into the missing language, then mark them in a list for the native check.
- Every change goes through the admin/DB or `data/i18n.js` with a diff the owner can read (old → new) before applying.

### Task 3: SEO (`searchfit-seo`)
- Per language: `<title>`, `meta description` (≤ 155 chars), canonical, `hreflang` alternates for `?lang=qq|uz|ru|en`
  (+ `x-default` = qq), Open Graph + Twitter card with a 1200×630 image (made from real photos; show 2 variants).
- JSON-LD `BarberShop` (LocalBusiness) generated from `settings` (name, address, geo, opening hours, URL, image, sameAs
  Instagram, telephone ONLY if he gave one; `aggregateRating` only from real reviews, never from samples) + `Product`
  for products with price/availability + `Course`. Validate with the schema test.
- `sitemap.xml`, `robots.txt` (disallow `/admin`, `/api`), `X-Robots-Tag: noindex` on `/admin` and `/api`.
- While any sample content is active: `noindex` on the whole site (meta + header) — a test enforces this rule.

### Task 4: Quality pass
- `audit-suite:full-audit` and `jury` on the test site; `sayt-dizayn-auditor` agent; `claude-security` full scan +
  `security-review` of the whole branch; fix confirmed findings (visual ones as 2–3 variants first).
- Performance: Lighthouse mobile (`npx lighthouse <url> --preset=perf --form-factor=mobile`, 3 runs, median) — targets
  LCP ≤ 2.5 s, CLS ≤ 0.1, TBT ≤ 300 ms; record the numbers. Samsung/real phone at 60 fps with `?fps=1` (the owner reports).
- Browsers: Chrome Android, Safari iOS (owner or a friend), Telegram in-app browser, Instagram in-app browser.
- Roles: run the stage-7 role matrix + a manual walk-through with three real accounts (owner, manager, a master).
- Write `docs/ISHGA-TUSHIRISH-TEKSHIRUV.md` (launch checklist used by stage 9): env vars, migrations, smoke tests, rollback.

### Task 5: Demo to Jaxa
- With the owner's "ha", push; send the owner a short Uzbek demo script (what to show Jaxa in 5 minutes: site, booking,
  order, login, admin on phone). Collect Jaxa's comments as a checklist in `HISOBOT.md`; fix them (variants for visual).

## Security rules
Server-side prices; `safeUrl()`/`safe_url()` everywhere; escaping; CSP enforced with 0 violations; no PII in logs; no
secrets in the repo (run `git grep` for key patterns and the security scan); Tilmoch receives only public site texts —
never customer data. Data law: still test data only on Vercel.

## Tests to write and run
- `tests/test_alifbo.py::test_reverse_roundtrip_on_site_texts`, `::test_no_apostrophe_letters_in_uz`.
- `tests/site/test_i18n_complete.py::test_every_key_in_4_languages`, `::test_no_empty_db_texts_for_active_rows`.
- `tests/site/test_seo.py`: `test_title_description_lengths[lang]`, `test_hreflang_set`, `test_jsonld_valid_and_no_invented_phone`,
  `test_noindex_while_samples_active`, `test_robots_and_sitemap`.
- Full suite green (unit + DB + Playwright); report counts. Lighthouse numbers recorded.

## Phone checks
Every public page and the admin at 360, 390 and 412 px in all 4 languages (qq, uz, ru, en): no horizontal overflow, taps
≥ 44 px, contrast ≥ 4.5:1, 0 console errors, 0 CSP violations; the real-phone 60 fps check; in-app browsers. Screenshots of
the 390 px set go to the owner.

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; copy-ready PowerShell. Short, plain Uzbek (Latin); "Siz nima qilasiz:".
- **Needs his explicit "ha" first, each time:** push (= live), any paid Tilmoch plan, any purchase or account, deleting or
  deactivating any content, skill installs.
- **Visual changes:** 2–3 variants first; never remove content he has seen without asking.
- **Facts:** no invented phones, addresses, prices, ratings, reviews, client counts.
- **Secrets:** names only.
- **Security:** server-side prices; URL checks; escaping; CSP; no personal data in logs; integer so'm; UTC.
- **Personal-data law:** test data only until Livops.
- **Site look:** Obsidian Ice; no `backdrop-filter`; no CSS uppercase (`CAPS()`); qq default; 4 languages; 2026 Uzbek alphabet.
- **One session per folder;** **Git:** branch `bosqich/08-sifat-malumot-namoyish`; fast-forward locally; push only after "ha".
- **Version:** this stage releases site version **0.10.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `0.10.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 0.10.0 — ...`), and tag the final commit `git tag -a v0.10.0 -m "..."`. A later small fix to this stage is `0.10.1`, `0.10.2`... Tags stay local; push only after the owner's "ha".

## What the owner must provide
Jaxa's real data and photos (with consent), sample-content decisions, the Karakalpak reviewer, answers to the open
questions (English stays? delivery fee?), "ha" for pushes, Jaxa's feedback after the demo.

## Definition of done
`VERSION` = `0.10.0` and tag `v0.10.0` on the final commit; Real data in; texts proofread (Tilmoch report + native qq check noted); SEO tests green; audits done and confirmed findings
fixed; Lighthouse targets met or the gap explained; launch checklist written; **Jaxa approved** (owner's words quoted in
`HISOBOT.md`); commit; `HISOBOT.md` `## 2026-MM-DD — 8-bosqich: sifat va namoyish`; `CLAUDE.md` status; stage 8 ✅.

## Final message to the owner
```
8-bosqich tayyor ✅
- Saytda Jaxaning haqiqiy ma'lumotlari: <ustalar, tovarlar, kurslar soni>. Namunalar: <o'chirildi / NAMUNA bo'lib qoldi>.
- Matnlar Tilmoch orqali tekshirildi (bepul tarif yetdi / yetmadi). Qoraqalpoqchani <ism> ko'rib chiqdi.
- Google uchun sozlandi: sarlavhalar, xaritadagi ma'lumot, sayt xaritasi. <Namuna bor ekan, Google'dan yashirilgan.>
- Tekshiruv: telefon (360/390/412), Telegram va Instagram ichida, tezlik (LCP <X> s), xavfsizlik — topilganlar tuzatildi.
- Jaxa loyihani <tasdiqladi / izohlari: ...>.

Siz nima qilasiz:
1. Domen nomini tanlang (masalan jaxabarber.uz) — 9-bosqichda olinadi.
2. Keyingi bosqich — 9 (Livops'ga ko'chish va ishga tushirish, pullik qismlar sizning "ha"ingiz bilan). Boshlaymizmi?
```
