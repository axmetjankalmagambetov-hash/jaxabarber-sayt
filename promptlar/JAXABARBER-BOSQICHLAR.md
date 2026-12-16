# Jaxa Barber: ishga tushirishgacha bosqichlar (2026-12-14)

Mijoz loyihani **tasdiqladi**. Bu fayl hozirdan Livops'da (Toshkent) o'z domenida ishga tushishgacha bo'lgan ish tartibini
beradi. Asos: `JAXABARBER-ISHGA-TUSHIRISH-REJA.md` (qarorlar, arxitektura, narxlar). AI yordamchi alohida loyiha
(`JAXABARBER-AI-YORDAMCHI.md`) va bu bosqichlarga kirmaydi: bu yerda faqat `/api/health` va o'qish huquqli baza foydalanuvchisi
qilinadi (1-bosqich).

**Qanday ishlatiladi:** har bosqich uchun yangi Claude Code sessiyasi ochiladi va unga `promptlar/bosqichlar/` dagi
tegishli fayl beriladi ("shu faylni o'qib, bajar"). Bir vaqtda bitta bosqich. Har bosqich sizning "ha"ingiz bilan boshlanadi.
Bosqich oxirida: testlar yashil, commit, `HISOBOT.md` da o'zbekcha bo'lim, `CLAUDE.md` da qisqa holat, sizga qisqa xabar.
Push (saytga chiqarish), xarid va akkaunt ochish faqat sizning aniq "ha"ingiz bilan.

## Rejadan nima o'zgardi (va nega)

| O'zgarish | Sababi |
|---|---|
| Rejaning 1-bosqichi ikkiga bo'lindi: **1** (baza + API, ko'zga o'zgarish yo'q) va **2** (sayt API'dan o'qiydi + xavfsizlik) | Birinchi marta Vercel'ga server qo'shish xavfli. Avval server alohida ishlasin, keyin sayt unga ulanadi |
| **Admin panel 2-bosqichdan 7-bosqichga ko'chdi** | Xodimlar bot orqali kiradi. Bot ko'prigi (5) va kirish (6) tayyor bo'lmasa, admin uchun vaqtinchalik parol qilish kerak bo'lardi: keyin tashlanadigan ish va qo'shimcha xavf |
| Sharh **qoldirish** 6-bosqichda, sharhni **boshqarish** (javob, yashirish) 7-bosqichda (admin bilan) | Sharhni faqat kirgan mijoz qoldiradi (6); boshqarish admin panelda (7) |
| Rejaning 7-bosqichi (statistika) 7-bosqichning B qismi bo'ldi | Statistika — admin panelning bir sahifasi |
| Saytdagi "Yozilish" tugmalarini bot havolalariga ulash 6-bosqichda | Bot tomoni (4) tayyor bo'lgach, saytdagi tugmalar kirish bilan bir sessiyada ulanadi |
| Buyurtma xabarlari 3-bosqichda **navbatga** yoziladi, 5-bosqichda sotuv boti orqali **yuboriladi** | Sotuv boti 5-bosqichda paydo bo'ladi; buyurtmalar undan oldin ham bazaga yoziladi |
| **2026-12-15:** sotuv boti sayt serverida (5); kirish ham shu bot orqali (6); navbat botiga faqat tashrif tekshiruvi (6b) | Egasining qarori: menejer barcha sotuvni bitta botda ko'radi; navbat botiga katta ko'prik kerak emas, ish qisqaradi, qo'shimcha server yo'q |
| Click/Payme uchun tayyorgarlik (`payments` jadvali, `payment_status`, tovarlarda `mxik_code`) 1-bosqichda | To'lov tizimlari keyin qo'shilganda bazani buzmaslik uchun |
| Livops'ga faqat katalog ko'chadi, sinov mijozlari ko'chmaydi (9) | Shaxsiy ma'lumotlar qonuni: haqiqiy mijoz ma'lumoti faqat Toshkentda |

Bosqich raqamlari: 4 va 6b bot loyihasida, 9 — Livops, 10 — Click/Payme (keyin). Rejadagi 4-bo'limning raqamlari bilan
mos kelmagani faqat 1/2 va admin (endi 7) uchun.

## Versiyalar (1.0.1 kabi raqamlar)

Saytning har nusxasi uch raqamli versiya oladi: **katta o'zgarish . yangi imkoniyat . kichik tuzatish**.
- 0.x.x = loyiha hali qurilmoqda. Hozirgi jonli sayt (statik, namuna ma'lumot, 3D kreslo) = **0.1.0** (git belgisi `v0.1.0`, commit `6bc60fd`).
- Har sayt bosqichi o'rtadagi raqamni oshiradi (jadvaldagi "Versiya" ustuni). Bot bosqichlari (4, 6b) sayt versiyasini o'zgartirmaydi.
- Livops'da o'z domenida haqiqiy mijozlar uchun ochilish = **1.0.0** (egasining tanlovi, 2026-12-14).
- Bosqichlar orasidagi mayda tuzatish oxirgi raqamni oshiradi: 0.5.0 → 0.5.1.
- Joriy versiya `VERSION` faylida. Bosqich oxirida: `VERSION` yangilanadi, `HISOBOT.md` sarlavhasiga versiya yoziladi,
  commit'ga `git tag -a vX.Y.Z` qo'yiladi. Belgi faqat kompyuterda; GitHub'ga push faqat egasining "ha"si bilan.

## Bosqichlar jadvali

| # | Versiya | Bosqich | Maqsad | Qaysi bosqichdan keyin | Sizdan kerak | Tayyorlik belgisi | Prompt | Holat |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.2.0 | Tayyorgarlik va tozalash | Git va eski fayllar tartibi, sayt uchun avtomatik testlar, 3D kechiktirib yuklanadi, soxta kabinet yashiriladi | — | Git tarmog'i va eski Python fayllari bo'yicha qaror; kabinet varianti tanlash | Testlar yashil, sayt avvalgidek, telefonda birinchi ekran tezroq | `bosqichlar/00-tayyorgarlik.md` | ✅ |
| 1 | 0.3.0 | Server asosi | Supabase Postgres, Python API (FastAPI), barcha jadvallar (to'lovga tayyor), `catalog.js` ma'lumoti bazaga, `/api/health`, o'qish huquqli foydalanuvchi | 0 | Supabase loyihasiga "ha"; kalitlarni `.env`ga o'zingiz yozasiz; DB testlari qayerda ishlashini tanlash | `/api/catalog` bazadan to'liq katalog beradi, sayt o'zgarmagan, testlar yashil | `bosqichlar/01-server-asosi.md` | ✅ (baza Livops'da) |
| 2 | 0.4.0 | Sayt API'ga ulanadi + xavfsizlik | Sayt ma'lumotni API'dan oladi (server o'chsa — oxirgi nusxa), CSP va himoya sarlavhalari, havolalar tekshiruvi, so'rov chegarasi | 1 | Saytga chiqarishga "ha" | Sayt ko'zga o'zgarmagan, bazadagi narx o'zgarsa saytda o'zgaradi, server o'chsa sayt bo'sh qolmaydi | `bosqichlar/02-sayt-apiga-ulanadi.md` | ✅ (Livops'da, 0.6.0 bilan) |
| 3 | 0.5.0 | Do'kon va buyurtmalar | Savat saqlanadi, buyurtma formasi, narx serverda, qoldiq, "Rahmat" sahifasi, kurs arizasi, oferta va maxfiylik sahifalari | 2 | Forma va "Rahmat" ko'rinishini tanlash; oferta/maxfiylik matnini tasdiqlash | Sinov buyurtmasi bazaga tushadi, narxni soxtalab bo'lmaydi (test bilan) | `bosqichlar/03-dokon-buyurtmalar.md` | ✅ (lokal, push qilinmagan) |
| 4 | — (bot) | (Bot) Yozilish havolalari | Botda Jaxa va haqiqiy ustalar ulanadi, sayt uchun havolalar (`s_<slug>_w`, `s_<slug>_v<id>_w`) tekshiriladi, ularni chiqaradigan skript | 0 (1–3 bilan parallel bo'lishi mumkin, boshqa papka) | Jaxa va ustalar botda "✂️ Ustaman, ulanaman" qiladi, siz `/panel`da tasdiqlaysiz; botga push uchun "ha" | Havola botda kerakli ustani va xizmatni darhol ochadi | `bosqichlar/04-bot-yozilish-havolalari.md` | ⏳ |
| 5 | 0.6.0 | Sotuv boti (sayt serverida) | Buyurtma va kurs arizalari Telegram'ga (sizga va menejerga), holat tugmalari (Qabul / Tayyor / Topshirildi / Bekor — bekor bo'lsa tovar omborga qaytadi), `/buyurtmalar`, `/arizalar`, menejerni taklif qilish, mijozga holat xabari | 3 + 2-bosqich serveri Livops'da | BotFather'da bot ochish va tokenni Livops'ga yozish; xabar ko'rinishini tanlash | Sinov buyurtmasi 10 soniyada Telegram'ga keladi; begona odam tugmani bosa olmaydi (test bilan) | `bosqichlar/05-sotuv-boti.md` | ✅ (2026-12-16, Livops) |
| 5b | 0.7.0 | Kartaga o'tkazma + chek | Buyurtmada "Kartaga o'tkazma": karta raqami, chek rasmi (majburiy), chek xodimlarga Telegram'da, "Pul keldi / Pul kelmadi" tugmalari, mijozga xabar; naqd to'lov ham qoladi | 5 | Karta raqami va egasini Livops'ga yozish; to'lov oynasi ko'rinishini tanlash (C) | Chek Telegram'ga keladi; "Pul kelmadi" tovarni omborga qaytaradi (test bilan) | `bosqichlar/05b-karta-tolov.md` | 🔧 (kod tayyor, chiqarilmagan) |
| 6b | — (bot) | (Bot) Tashrif tekshiruvi | Navbat boti saytga faqat "bu mijoz shu ustaga kelganmi" deb javob beradi (imzo bilan) — ustaga sharhni faqat haqiqiy mijoz qoldiradi | 4 | Maxfiy kalitni Livops'ga yozish; botga push uchun "ha" | Imzosiz so'rov rad etiladi (test bilan) | `bosqichlar/06b-bot-tashrif-tekshiruvi.md` | ⏳ |
| 6 | 0.8.0 | Kirish, kabinet, yozilish, sharhlar | Sotuv boti orqali kirish (+ 6 xonali kod), haqiqiy kabinet, "Yozilish" tugmalari navbat botiga, sharh qoldirish | 4, 5 (ustaga sharh uchun 6b) | Kirish oynasi va kabinet ko'rinishini tanlash | Telefonda ham, kompyuterda ham kirish ishlaydi; begona buyurtma ko'rinmaydi (test bilan) | `bosqichlar/06-kirish-kabinet-sharhlar.md` | ⏳ |
| 7 | 0.9.0 | Admin panel va statistika | `/admin`: egasi, menejer, usta rollari; tovar, usta, kurs, sozlama, buyurtma, ariza, sharh; rasm yuklash; tovarning 360° ko'rinishi qisqa videodan; tarix; statistika | 6 | Admin ko'rinishini tanlash; menejer va ustalar bir marta botdan kiradi | Telefondan tovar qo'shiladi va saytda chiqadi; usta boshqa ustani o'zgartira olmaydi (test bilan) | `bosqichlar/07-admin-panel-statistika.md` | ⏳ |
| 8 | 0.10.0 | Sifat, haqiqiy ma'lumot, mijozga ko'rsatish | Jaxaning haqiqiy ma'lumoti, matnlar Tilmoch orqali, SEO, to'liq tekshiruv (telefon, tezlik, xavfsizlik), Jaxaga ko'rsatish | 7 | Jaxadan ma'lumot va rasmlar; qoraqalpoqcha matnni ko'radigan odam | Jaxa loyihani tasdiqlaydi | `bosqichlar/08-sifat-malumot-namoyish.md` | ⏳ |
| 9 | **1.0.0** | Livops'ga ko'chish va ishga tushirish | Livops (Toshkent): server, baza, rasm ombori, domen, HTTPS, katalogni ko'chirish, bot manzili, zaxira nusxa | 8 + Jaxaning "ha"si | Har pullik narsaga "ha"; domen tanlash va xarid; DNS yozuvi; kalitlarni o'zingiz yozasiz | Sayt o'z domenida, haqiqiy buyurtma Livops bazasiga tushadi, Telegram'ga xabar keladi | `bosqichlar/09-livops-domen-ishga-tushirish.md` | ⏳ |
| 10 | 1.1.0 | Click va Payme (keyin) | Onlayn to'lov: Payme Merchant API, Click SHOP API, cheklar (MXIK) | 9 + Jaxaning shartnomalari | Jaxaning YaTT/MChJ, bank hisobi, Click va Payme shartnomasi, har tovar uchun MXIK kodi | Sandbox testlari o'tadi, bir to'lov ikki marta hisoblanmaydi | `bosqichlar/10-click-payme-keyin.md` | ⏸ keyin |

## Har bosqichda ishlatiladigan skillar (qisqa)

| Bosqich | Skillar |
|---|---|
| Hammasi | `superpowers:writing-plans` (bosqich ichidagi reja), `superpowers:test-driven-development`, `superpowers:verification-before-completion` |
| 0 | `sayt-dizayn` + `design-taste-frontend` (kabinet variantlari), `audit-suite:audit-as-perf-eng` |
| 1 | `supabase-postgres-best-practices`, `api-and-interface-design`, `security-review` |
| 2 | `api-and-interface-design`, `security-review` / `claude-security`, `audit-suite:audit-as-frontend-eng` |
| 3 | `supabase-postgres-best-practices`, `api-and-interface-design`, `sayt-dizayn` + `design-taste-frontend`, `design:ux-copy`, `security-review` |
| 4 | `api-and-interface-design` (bot loyihasida) |
| 5 | `api-and-interface-design`, `supabase-postgres-best-practices`, `security-review`, `design:ux-copy` |
| 6b | `api-and-interface-design`, `security-review`, botning `xavfsizlik-auditor` agenti (bot loyihasida) |
| 6 | `supabase-postgres-best-practices`, `api-and-interface-design`, `sayt-dizayn` + `design-taste-frontend`, `security-review` / `claude-security` |
| 7 | `sayt-dizayn` + `design-taste-frontend`, `supabase-postgres-best-practices`, `api-and-interface-design`, `security-review` / `claude-security`, `audit-suite`, `dataviz` |
| 8 | `audit-suite:full-audit`, `jury`, `searchfit-seo`, `security-review` / `claude-security`, `sayt-dizayn-auditor` agenti, Tilmoch konnektori |
| 9 | LivOps konnektori, `supabase-postgres-best-practices` (ko'chirish), `oddiy-tushuntir` (DNS ni tushuntirish), `security-review` |
| 10 | `api-and-interface-design`, `supabase-postgres-best-practices`, `security-review` / `claude-security`; faqat Click va Payme rasmiy hujjatlari |

Prompt yozish uchun skill qidiruvi (2026-12-14, `npx skills find`): 1K+ o'rnatishli ikkitasi topildi
(`github/awesome-copilot@arize-prompt-optimization`, `davila7/claude-code-templates@senior-prompt-engineer`), lekin ular
`superpowers:writing-plans` dan ortiq narsa bermaydi. Hech narsa o'rnatilmadi.

## 2026-12-14: baza Livops'da (1-bosqichdagi qaror)
Egasi Supabase'siz, bazani darhol Livops'da (Toshkent) ochishni tanladi: `jaxabarber` to'plami, Postgres 16, 1 GB.
Shuning uchun 2-bosqichda API Vercel funksiyasi emas, Livops `python` serveri bo'ladi; sayt `/api` ga qanday ulanishi
(Vercel orqali yo'naltirish yoki butun sayt Livops'ga) 2-bosqich boshida tanlanadi. 9-bosqichda baza ko'chirilmaydi.

## Ochiq savollar (tegishli bosqichda so'raladi)
- 0: `v2-dizayn` ni `master` ga birlashtiramizmi; eski Python fayllari o'chirilsinmi yoki `arxiv/` ga olinsinmi.
- 1: DB testlari qayerda ishlaydi: GitHub Actions (botdagidek) yoki kompyuterga Postgres o'rnatish.
- 6: namuna ustalarning (Dawlet, Azamat) "Yozilish" tugmasi nima qiladi; bosh sahifadagi umumiy "Yozilish" qaysi ustani ochadi.
- 8: ingliz tili qoladimi (har til admin panelda ham to'ldiriladi).
- 9: domen nomi va registrator; `jaxabarber.vercel.app` yo'naltiruvchi bo'ladimi yoki namuna bo'lib qoladimi.
