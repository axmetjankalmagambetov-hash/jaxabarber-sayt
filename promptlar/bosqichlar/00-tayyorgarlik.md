# Stage 0: Preparation and cleanup (Jaxa Barber site)

> Repo: `D:\Proyektler\Barbershop\JaxaBarber_sayt` (git, branch `v2-dizayn`). Stage overview: `promptlar/JAXABARBER-BOSQICHLAR.md`.
> Start only after the owner's "ha" for this stage. First load `superpowers:writing-plans` and turn this prompt into a
> task-by-task plan (save it to `docs/superpowers/plans/2026-MM-DD-bosqich-00.md`), then execute it.

## Goal
Make the current static Obsidian Ice site a safe base for the backend stages: settle git and the dead Python files, add
automated browser tests, stop three.js from slowing the first screen on phones, and stop the fake "Kabinet" from
storing plaintext passwords. The site must look and behave as it does now (except the cabinet, which the owner picks).

## In scope
1. Git and old files: ask the owner (2 decisions), then apply them.
2. `CLAUDE.md` rewritten short for the new site; old Fade/editor notes moved to `docs/HISTORY-FADE.md`.
3. Playwright smoke tests for the site (desktop 1440 and phones 360/390/412).
4. Lazy-load three.js (`js/chair-3d.js`, `js/product-3d.js`) and measure the first screen on a phone profile.
5. Fake cabinet: 2 variants (hide it, or show "tez kunda"), owner picks; wipe the stored plaintext accounts.

## Out of scope
Any server, database or API (stage 1). New features. Visual redesign. Pushing/deploying without the owner's "ha".

## Read first
- `CLAUDE.md` (project rules; its old Fade parts are what you will move), `HISOBOT.md` (last 4 sections),
  `promptlar/JAXABARBER-ISHGA-TUSHIRISH-REJA.md` (§1, §4 stage 0), `promptlar/JAXABARBER-BOSQICHLAR.md`.
- `web/obsidian-ice-design/DESIGN_HANDOFF.md`, `index.html`, `js/app.js` (`boot()`, `loadUsers()`, `saveUsers()`,
  `loadSession()`, `saveSession()`, `renderAccountModal()`, `openAccountModal()`, keys `STORAGE_USERS_KEY =
  'jaxa_barber_users_v1'`, `STORAGE_SESSION_KEY = 'jaxa_barber_session_v1'`), `js/chair-3d.js` (`initHeroChair3D`,
  static `import * as THREE from '../vendor/three.module.min.js'`), `js/product-3d.js` (`createProduct3DViewer`),
  `js/macro-clipper.js`, `vercel.json`.
- Dead Python side: `build.py`, `content.py`, `auth.py`, `sayt_app.py`, `preview.py`, `alifbo.py`, `tools/`, `ustalar/`,
  `i18n/`, `tests/test_build.py`, `tests/test_editor.py`, `tests/test_alifbo.py`, `requirements.txt`, `README.md`.

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`sayt-dizayn` + `design-taste-frontend` (cabinet variants), `audit-suite:audit-as-perf-eng` (lazy 3D),
`superpowers:systematic-debugging` if anything breaks.

## Tasks

### Task 1: Owner decisions (ask first, one message, buttons)
Ask in plain Uzbek, with your recommendation first:
- **Git:** (A, recommended) keep working on `v2-dizayn` (Vercel deploys it), merge to `master` only at launch (stage 9);
  (B) merge `v2-dizayn` into `master` now and switch Vercel's production branch (a Vercel setting: needs his "ha").
- **Old Python files** (`build.py`, `content.py`, `auth.py`, `sayt_app.py`, `preview.py`, `tools/parol.py`, `ustalar/`,
  `i18n/`, `tests/test_build.py`, `tests/test_editor.py`): (A, recommended) move to `arxiv/eski-python/` with a
  one-line README; (B) delete (git history keeps them). Keep `alifbo.py` + `tests/test_alifbo.py` in place either way:
  stage 8 reuses the Uzbek 2026-alphabet converter.
Record both answers in `CLAUDE.md`.

### Task 2: Apply the file decision
- `git mv` (or `git rm`) exactly the listed files. Remove `Jinja2`, `imageio-ffmpeg` from `requirements.txt` only if nothing
  left imports them (grep first). Keep `pillow` and `pytest`.
- `.venv/Scripts/python -m pytest -q` must still pass (only the kept tests run).

### Task 3: Short `CLAUDE.md` + `docs/HISTORY-FADE.md`
- Move everything about the Fade site, the hidden editor, clipper frames and Higgsfield into `docs/HISTORY-FADE.md`
  (verbatim, no rewording). `CLAUDE.md` keeps: what the project is, live URL + "push to `v2-dizayn` = deploy",
  owner rules, the Obsidian Ice rules from `DESIGN_HANDOFF.md`, the commands, a "Current state" block (≤ 8 lines),
  and a pointer to `promptlar/JAXABARBER-BOSQICHLAR.md`. Target ≤ 80 lines.
- Update `README.md` (Uzbek, owner-facing) so it no longer describes `build.py`/`dist/`.

### Task 4: Playwright smoke tests
- Add `pytest-playwright` to `requirements-dev.txt` (new file; keep runtime `requirements.txt` small). Install Chromium
  with `.venv/Scripts/python -m playwright install chromium` (a ~150 MB download: tell the owner in one line first).
- `tests/site/conftest.py`: fixture `site_url` that serves `web/obsidian-ice-design` with `http.server` on a free port in a
  thread; fixture `page_at(width)` for 360/390/412/1440.
- `tests/site/test_smoke.py`, each test collects `console` errors and `pageerror`s:
  - `test_page_loads_without_errors[360|390|412|1440]`: `#hero` visible, errors == [].
  - `test_no_horizontal_overflow[360|390|412]`: `document.documentElement.scrollWidth <= window.innerWidth`.
  - `test_language_switch`: switch qq → uz → ru → en via `[data-lang-btn]`; `html[lang]` equals `HTML_LANG[lang]`
    from `data/i18n.js`; a known hero string changes.
  - `test_cart_add_and_qty`: add the first product, badge `[data-cart-count]` shows 1, `+` makes it 2, `−` twice empties it.
  - `test_tap_targets_min_44px[390]`: every visible `button, a` inside header, cart drawer and modals has a box ≥ 44×44
    (allow-list inline text links in paragraphs; list each exception in the test with a reason).
  - `test_master_modal_and_lightbox_open_close`: open a master card, Esc closes; open a work, `←`/`→`/Esc work.
- Mark the module `@pytest.mark.site` and register the marker in `pytest.ini`.

### Task 5: Lazy-load three.js (no visible change)
- `app.js` must not import `chair-3d.js` / `product-3d.js` statically. Load the chair with `import()` after the first
  paint (`requestIdleCallback` with a 1500 ms timeout fallback, or when `#hero` chair stage is visible) and the product
  viewer on the first `openProductModal()` call. Keep `initHeroChair3D(el)` and `createProduct3DViewer()` signatures.
- While loading, the chair area keeps its current size (no layout shift); if the import fails, the hero stays usable.
- Measure before/after with Playwright on a 390 px phone profile with 4× CPU throttling + "Fast 3G" (CDP
  `Emulation.setCPUThrottlingRate`, `Network.emulateNetworkConditions`): first contentful paint, transferred JS bytes
  before the first interaction. Write both numbers into `HISOBOT.md`.
- Test `test_three_not_loaded_before_idle`: on page load, no request for `three.module.min.js` happens before the
  `load` event.

### Task 6: Fake cabinet (variants first)
- Build 2 variants, screenshot both at 390 px (qq) and show the owner:
  (A) header "Kabinet" button and account modal hidden until stage 6; (B) button stays, modal shows a short
  "Tez kunda: Telegram orqali kirish" message (4 languages, through `data/i18n.js`, qq via `CAPS()` where capitals are needed).
- After his pick, remove the register/login forms and every read/write of plaintext passwords. On boot, run once:
  `localStorage.removeItem('jaxa_barber_users_v1'); localStorage.removeItem('jaxa_barber_session_v1')`.
- `handleTelegramCheckout()` must no longer add the `Klient: name (login)` line (there is no login now).
- Test `test_no_password_storage`: after interacting with the cabinet button, `localStorage` has no key containing
  `users` or any value containing `password`/`parol`.

## Security rules for this stage
No secrets involved. Do not add any third-party script. Keep `escapeHtml()` usage; do not add new `innerHTML` with data.

## Standing rules (every task of this stage)
- **Owner:** non-technical; Windows, no Docker; runs server commands himself (give copy-ready PowerShell). Talk to him in
  short, plain Uzbek (Latin); end messages that need him with "Siz nima qilasiz:" and 1–3 steps. Unclear → one short question.
- **Needs his explicit "ha" first, each time:** any deploy (a `git push` to `v2-dizayn` deploys
  https://jaxabarber.vercel.app by itself), creating any account/project/database/bucket/key, anything that costs money,
  installing a skill, changing Vercel/Supabase/Livops/BotFather settings, deleting data.
- **Visual changes:** show 2–3 variants first (390 px screenshots, plus 360 px if layout differs), wait for his pick.
  Never remove or rename content he has seen without asking; sample data stays, tagged ÚLGI / NAMUNA.
- **Facts:** no invented phone numbers, addresses, prices, ratings, reviews or company details.
- **Secrets:** names only in chat/docs; he types the values into `.env` (git-ignored) / Vercel / Livops himself.
- **Security:** server-side prices; `safeUrl()` for every data URL; escape every data text; CSP on every response;
  no personal data in logs; money = integer so'm; UTC in storage, `Asia/Tashkent` for display.
- **Site look:** Obsidian Ice only; no `backdrop-filter`; no CSS `text-transform: uppercase` (use `CAPS()`); qq default;
  4 languages; Uzbek shown in the 2026 alphabet; taps ≥ 44 px; contrast ≥ 4.5:1.
- **One session per folder;** bot work only in the bot repo's own session.
- **Git:** local branch `bosqich/00-tayyorgarlik` from `v2-dizayn`; at the end fast-forward `v2-dizayn` locally; no push
  without his "ha".
- **Version:** this stage releases site version **0.2.0** (`MAJOR.MINOR.PATCH`; current one in `VERSION`). At the end: write `0.2.0` to `VERSION`, put it in the `HISOBOT.md` heading (`## YYYY-MM-DD — 0.2.0 — ...`), and tag the final commit `git tag -a v0.2.0 -m "..."`. A later small fix to this stage is `0.2.1`, `0.2.2`... Tags stay local; push only after the owner's "ha".

## Phone checks
At 360, 390 and 412 px (Playwright + built-in browser pane): no horizontal overflow, 0 console errors, taps ≥ 44 px,
hero + masters + shop + cart screenshot-checked in qq and uz. Attach the 390 px screenshots to the owner message.

## What the owner must provide
The two decisions of Task 1; the cabinet variant pick (Task 6); "ha" to download Chromium for tests (one line);
"ha" to push if he wants the cabinet change live now.

## Definition of done
`VERSION` = `0.2.0` and tag `v0.2.0` on the final commit; - Old files handled as he chose; `CLAUDE.md` ≤ 80 lines; `docs/HISTORY-FADE.md` holds the moved notes.
- `pytest -q` green including `tests/site/` (list the test count in the report).
- three.js is not requested before the page `load` event; the before/after numbers are in `HISOBOT.md`.
- No plaintext passwords anywhere in code or `localStorage`; cabinet shows the chosen variant.
- Phone checks passed; commit(s) made; `HISOBOT.md` section `## 2026-MM-DD — 0-bosqich: tayyorgarlik`; `CLAUDE.md`
  "Current state" updated; stage 0 marked ✅ in `promptlar/JAXABARBER-BOSQICHLAR.md`.

## Final message to the owner (fill the numbers)
```
0-bosqich tayyor ✅
- Eski fayllar: <arxivga olindi / o'chirildi>. CLAUDE.md qisqardi.
- Saytga <N> ta avtomatik test qo'shildi (telefon 360/390/412 va kompyuter) — hammasi yashil.
- 3D kreslo endi birinchi ekrandan keyin yuklanadi: telefonda birinchi ekran <X> s → <Y> s.
- Soxta kabinet: siz tanlagan <A/B> varianti, parollar telefonda saqlanmaydi.
Hali saytga chiqarilmadi.

Siz nima qilasiz:
1. Skrinshotlarni ko'ring.
2. Saytga chiqaraymi? ("ha" yoki "yo'q")
3. Keyingi bosqich — 1 (server asosi). Boshlaymizmi?
```
