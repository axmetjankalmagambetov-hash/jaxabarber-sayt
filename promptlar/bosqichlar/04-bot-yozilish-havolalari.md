# Stage 4 (BOT REPO): Booking links for the Jaxa Barber site

> **Run this session in `D:\Proyektler\Barbershop\barbershop_nawbet_bot\nawbet_bot`** (own git, own rules in its
> `CLAUDE.md`). Never edit the site repo from here. Overview of all stages (site repo):
> `D:\Proyektler\Barbershop\JaxaBarber_sayt\promptlar\JAXABARBER-BOSQICHLAR.md`.
> Can run any time after site stage 0 (in parallel with site stages 1–3: different folder).
> Start only after the owner's "ha". First load `superpowers:writing-plans`, write the task plan to the bot repo's
> `docs/superpowers/plans/2026-MM-DD-sayt-04.md`, then execute it.

## Goal
Every "Yozilish" button on the Jaxa Barber site will open the right master (and service) in the Navbat bot. The deep links
already exist (`app/services/deeplinks.py`: `s_<slug>_w`, `s_<slug>_m<id>_w`, `s_<slug>_v<id>_w`). This stage proves they
work for Jaxa's real setup, gives the site a safe way to get each master's slug and service ids, and gets Jaxa and his
real masters connected in the bot.

**Key product rule (bot `docs/08-V2-PRODUCT.md` §24):** every master is a separate business with its own slug; nobody adds
masters to someone else's salon. So on the site each real master maps to **his own bot slug**: master button →
`s_<master-slug>_w`, service button → `s_<master-slug>_v<service-id>_w`. `_m<id>` is only for old multi-master salons.
Sample masters on the site (Dawlet, Azamat) have no bot business; the site decides their buttons in stage 6.

## In scope
Tests for the `_w` / `_v<id>_w` flows on a one-master business; a read-only way to export site links; helping the owner
connect Jaxa and the real masters; bot deploy after the owner's "ha".

## Out of scope
Site login and notifications (site stage 5: the site's own sales bot). Any site change (site stage 6). Changing the deep-link format (printed QR codes
use `s_<slug>`; it must keep working). New migrations (none expected).

## Read first (bot repo)
`CLAUDE.md` (+ keep `CLAUDE.uz.md` in sync), `docs/08-V2-PRODUCT.md` §2, §5, §14, §24, `app/services/deeplinks.py`
(`parse_start_param`, `salon_start`, `bot_link`, `StartParam.from_site`), `app/bot/handlers/start.py` (the `direct = …`
branch), `app/bot/flow.py`, `scripts/export_site_data.py` (`site_data()`), `web/main.py` (`SalonPage`, `db_loader`),
`app/bot/handlers/superadmin.py` (how superadmin-only screens re-check `SUPERADMIN_IDS`), `tests/` for deeplinks/start.

## Skills to load
`superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:verification-before-completion`,
`api-and-interface-design` (the link export is a contract the site relies on). Before deploy: the repo's
`.claude/agents/xavfsizlik-auditor.md` agent.

## Contract the site will rely on (write it into the bot repo as `docs/11-SITE-BRIDGE.md` §1)
Export JSON for one business slug:
```json
{ "slug": "jaxa-barber", "botUsername": "<bot username>", "approved": true,
  "links": { "booking": "https://t.me/<bot>?start=s_jaxa-barber_w" },
  "services": [ { "id": 12, "name": {"uz": "...", "qq": "...", "ru": "..."}, "minutes": 45, "price": 60000,
                  "link": "https://t.me/<bot>?start=s_jaxa-barber_v12_w" } ] }
```
Only active services; names as stored (Uzbek in current orthography — the site converts); no phones, no client data.
Links built only with `deeplinks.salon_start(..., from_site=True)` + `bot_link()`. Max length 64 is already enforced.

## Tasks
1. **Tests first** (`tests/test_site_links.py`, unit, no DB):
   - `test_site_booking_link_format`: `salon_start("jaxa-barber", from_site=True) == "s_jaxa-barber_w"`.
   - `test_site_service_link_format`: `salon_start("jaxa-barber", service_id=12, from_site=True) == "s_jaxa-barber_v12_w"`.
   - `test_parse_service_from_site`: parse gives `kind="s", service_id=12, from_site=True`.
   - `test_upper_case_slug_still_parses` and `test_plain_s_slug_still_works` (QR codes).
   - Handler-level tests (existing test style for `start.py`/`flow.py`): a one-master business opened with
     `s_<slug>_w` skips the intro cards and shows the service list; with `s_<slug>_v<id>_w` goes straight to dates for that
     service; an unknown or inactive service id falls back to the service list (no crash, no other salon shown); a
     not-yet-approved business shows the normal "not available" answer.
2. **Export.** Ask the owner which one (recommend B):
   (A) `scripts/export_site_data.py <slug> --links` prints the JSON above (needs a READ-ONLY DB URL in his local `.env`;
   Livops can give a read-only user); (B) a hidden superadmin command `/sayt_links <slug>` that replies with that JSON as a
   file (re-checks `SUPERADMIN_IDS` on every call, texts in `ADMIN_LANG`=qq, no data of other salons in errors).
   Pure function `site_links(page, bot_username) -> dict` in `app/services/site_links.py`, unit-tested with a fake page:
   `test_site_links_only_active_services`, `test_site_links_have_no_personal_fields`.
3. **Connecting real masters (owner + masters, guided by you):** Jaxa does "✂️ Ustaman, ulanaman" (or `/ulash`) with his
   real name, specialty, district, phone, services and prices; the owner approves the business in `/panel`. Each REAL
   master does the same on his own phone. Give the owner a short Uzbek checklist; do not create businesses for them.
   Record each slug in the bot's `docs/11-SITE-BRIDGE.md` §1 table (slug only; no phones).
4. **Manual check** (owner, on his phone): open each exported link from a browser → the bot opens the right master/service.
5. Deploy: run the full unit suite; the auditor agent; ask the owner for "ha"; push to `master` (= Livops deploy);
   check the deploy and logs; GitHub Actions DB tests green.

## Security rules
Superadmin re-check on every press/command; never trust the slug alone for anything but public data; export has no
personal data; no logging of names/phones; secrets only in Livops env (the owner types them). Callback data ≤ 64 bytes.

## Tests to run
`.venv/Scripts/python -m pytest -q` (all unit tests, report the count; was 671) + GitHub Actions DB tests on the pushed commit.

## Phone checks
No site pages here. The owner checks on his phone: each exported link opens the right screen in Telegram; the bot
screens show correctly in qq and uz. (The site buttons are checked at 360/390/412 px in site stage 6.)

## Owner rules (bot repo)
Short, plain Uzbek with emojis; he tests on a real phone. Any new or changed bot text: uz, qq, ru via `t(lang, key)`, and
2–3 wording variants first if the client will see it. Never remove content he has seen without asking. No invented phone
numbers. A push to `master` deploys: only after his explicit "ha". Secrets: he sets them in Livops himself.

## End of stage (bot repo's definition of done)
Code + tests, pytest green, texts in uz/qq/ru, no unrelated refactors, `docs/11-SITE-BRIDGE.md` §1 written, `CLAUDE.md` and
`CLAUDE.uz.md` updated the same way (short state line), a local commit, a short Uzbek section appended to
`docs/CHANGELOG.uz.md` (heredoc, do not read the whole file). Site-repo records (`HISOBOT.md`, overview table) are updated
by the site stage-6 session — mention that in your report.

## What the owner must provide
Jaxa and each real master connecting themselves in the bot; his approval in `/panel`; the export choice (A/B); "ha" to push.

## Definition of done
Site `VERSION` unchanged (bot-repo work; the bot keeps its own history); Link tests green; export works for Jaxa's slug and returns only active services; every real master has an approved business
and a recorded slug; the owner opened each link on his phone and it went to the right place; deployed with his "ha".

## Final message to the owner
```
4-bosqich (bot) tayyor ✅
- Saytdagi "Yozilish" tugmalari uchun bot havolalari tekshirildi: usta havolasi o'sha ustani, xizmat havolasi o'sha xizmatni darhol ochadi.
- Botda ulangan ustalar: <Jaxa (slug), ...>.
- Havolalarni olish: <"/sayt_links <slug>" buyrug'i / skript>.
- Testlar: <N> ta, yashil. <Botga chiqdi / Hali chiqmadi>.

Siz nima qilasiz:
1. Har bir ustaning havolasini telefoningizda ochib ko'ring.
2. Keyingi bosqich — 5 (bot: saytga kirish va xabarlar, shu bot papkasida). Boshlaymizmi?
```
