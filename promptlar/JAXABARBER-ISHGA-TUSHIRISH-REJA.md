# Jaxa Barber 2.0 — ishga tushirishgacha reja (2026-12-14)

Asos: Antigravity'ning 12-dekabrdagi rejasi (`C:\Users\AXMET\.gemini\antigravity\brain\24839a2c-...\jaxabarber_v2_reja.md`),
saytning hozirgi kodi to'liq tahlili va egasining 2026-12-14 dagi javoblari. Bu fayl — faqat reja. Har bosqich egasining
"ha"sidan keyin boshlanadi, oxirida skrinshot + `HISOBOT.md` + commit.

---

## 1. Hozirgi holat (2026-12-14)

| Eski rejadagi bosqich | Holat |
|---|---|
| 0. Dizayn | ✅ Obsidian Ice tanlangan |
| 1. Asosiy sayt + 3D | ✅ Ko'rinishi tayyor (`web/obsidian-ice-design/`, jaxabarber.vercel.app). Ma'lumot namuna |
| 2. Admin panel | ❌ |
| 3. Do'kon | 🟡 Faqat ko'rinishi. Buyurtma hech qayerda saqlanmaydi |
| 4. Kirish, profil, sharhlar | ❌ "Kabinet" soxta |
| 5. Statistika, tekshiruv, chiqarish | ❌ |

**Kod tahlilida topilganlar (muhim):**
- Sayt to'liq brauzerda ishlaydi, serveri yo'q. Barcha "Yozilish", "Buyurtma", "Kursga yozilish" tugmalari `t.me/jaxa_barber` ni
  ochadi (index.html'da 8 joyda, app.js'da 5 joyda). Buyurtma matnini mijoz o'zi nusxalab, o'zi yuboradi va uni o'zgartirishi mumkin.
- Savatda ism, telefon, manzil maydonlari yo'q. Yetkazish narxi hisoblanmaydi. Savat va sevimlilar sahifa yangilanganda yo'qoladi.
- "Kabinet": login va parollar shu telefonning xotirasida **ochiq holda** saqlanadi. Hech qayerga ketmaydi. Haqiqiy kirish emas.
- Ma'lumotlar `data/catalog.js` da qo'lda yozilgan: 3 usta (Dawlet, Azamat — namuna), 6 ish rasmi, 6 tovar, 3 to'plam,
  3 kurs (2 tasi namuna). Hammasi 4 tilda (qq, uz, ru, en). Manzilda faqat "Nukus" bor: ko'cha, telefon, xarita, Instagram yo'q.
- Narx, qoldiq, reyting, "1240+ mijoz" kabi raqamlar, ish vaqti, manzil, 200 000 chegarasi kodda qotib yozilgan
  (ish vaqti va manzil til fayllarida ham takrorlangan).
- three.js (687 KB) sahifa ochilishi bilan yuklanadi. Telefonda birinchi ekranni sekinlashtiradi.
- Xavfsizlik sarlavhalari (CSP va h.k.) yo'q. Rasm va havola manzillari tozalanmasdan HTML'ga qo'yiladi. Hozir xavf yo'q,
  lekin admin ma'lumot kirita boshlagach xavf paydo bo'ladi (XSS: begona skript qo'yish).

---

## 2. Qabul qilingan qarorlar

| Mavzu | Qaror | Kim, qachon |
|---|---|---|
| Dizayn | Hozirgi Obsidian Ice sayti saqlanadi, Next.js'ga qayta yozilmaydi. Unga server qo'shiladi | Claude taklifi, egasi tasdig'i kerak |
| Yozilish | **Navbat botiga.** Har ustaning tugmasi botda o'sha ustani ochadi, navbat botda saqlanadi | Egasi, 2026-12-14 |
| Kurslar | **Ariza qoldirish:** ism + telefon → admin panel + Telegram xabar | Egasi, 2026-12-14 |
| Mijoz kirishi | **Navbat boti orqali** (pastdagi 6-bosqich). Mijoz bir vaqtda botga ham qo'shiladi | Egasi, 2026-12-14 |
| Admin rollari | **Egasi + menejer + ustalar** | Egasi, 2026-12-14 |
| To'lov | Hozir joyida (naqd yoki karta). Click / Payme keyin, baza hozirdan tayyorlanadi | Eski reja |
| Yetkazish | Salondan olib ketish + Nukus bo'ylab. Narx va bepul chegarasini admin belgilaydi | Eski reja |
| Sharhlar | Faqat haqiqiy mijozdan. Admin javob beradi yoki yashiradi, matnni o'zgartira olmaydi. Namuna sharh yo'q | Eski reja |
| Server | Hozir Vercel + bepul baza (faqat sinov). Asosiy server — **Livops (Toshkent)**: mijoz tasdiqlagach ko'chiriladi | Egasi, 2026-12-14 |
| Domen | Olinadi (9-bosqich, xarid egasining "ha"si bilan) | Egasi, 2026-12-14 |
| Matnlar | **Tilmoch** orqali tekshiriladi va tarjima qilinadi: avval bepul tarif, yetmasa pullik | Egasi, 2026-12-14 |
| AI yordamchi | Ixtiyoriy, mijoz xohlasa: 10-bo'lim (oylik xarajat bilan) | Egasi, 2026-12-14 |

---

## 3. Arxitektura: Livops'ga oson ko'chadigan qilib

Asosiy qoida: **hech narsa bitta xizmatga bog'lanib qolmasin.** Keyin ko'chish = bazani nusxalash + manzillarni almashtirish.

```
Mijoz telefoni ──► Sayt (hozirgi HTML/JS, statik)
                     │  /api/*
                     ▼
                 API (Python: FastAPI) ──► PostgreSQL (buyurtmalar, tovarlar, ustalar...)
                     │                └──► S3 ombor (rasmlar)
                     ▼
                 Navbat boti (Livops'da)  ◄── kirish kodi, buyurtma xabarlari (maxfiy kalit bilan)
```

- **API — Python (FastAPI + SQLAlchemy + Alembic + boto3).** Bot ham shu kutubxonalarda yozilgan, shuning uchun bir xil uslub.
  Vercel'da Python funksiya bo'lib ishlaydi, Livops'da `python` preset bilan oddiy server bo'lib ishlaydi. Kod bir xil qoladi.
- **Baza — oddiy PostgreSQL.** Hozir Supabase'da, lekin faqat "Postgres" sifatida ishlatiladi. Supabase'ning o'z kirish tizimi
  va RLS (baza ichidagi ruxsat qoidalari) ishlatilmaydi: ruxsatlarni API tekshiradi. Shunda Livops Postgres'ga
  `pg_dump` → `pg_restore` bilan ko'chadi.
  Vercel funksiyalari Supabase'ga ulanish havzasi (pooler) orqali ulanadi (asyncpg'da `statement_cache_size=0`).
- **Rasmlar — S3 ombor.** Supabase Storage'ning S3 interfeysi orqali ishlatiladi. Livops bucket ham S3, faqat manzil va kalitlar almashadi.
- **Barcha manzil va kalitlar — `.env` / Vercel env**da: `DATABASE_URL`, `S3_*`, `BOT_API_URL`, `BOT_SHARED_SECRET`,
  `SESSION_SECRET`, `SITE_URL`. Kodda hech qayerda qotib yozilmaydi.
- **Sayt ma'lumotni API'dan oladi** (ustalar, tovarlar, narxlar). Server ishlamay qolsa, oxirgi saqlangan nusxa ko'rsatiladi
  (sayt bo'sh qolmaydi).

### Ishga tushirishdan oldin bilish kerak bo'lgan cheklovlar
1. **Vercel Hobby (bepul) tarifi faqat notijorat foydalanish uchun.** Haqiqiy do'kon tijorat hisoblanadi. Demak haqiqiy
   ishga tushirishda yo Vercel Pro (pullik), yo Livops kerak. Bu Livops'ga ko'chishning yana bir sababi.
2. **Supabase bepul loyihasi 7 kun hech kim kirmasa "uxlab qoladi".** Sinov paytida bu muammo emas, real ishda emas.
3. **Shaxsiy ma'lumotlar qonuni:** O'zbekiston fuqarolarining shaxsiy ma'lumotlari (ism, telefon, manzil) O'zbekistondagi serverlarda
   saqlanishi talab qilinadi. **Livops serveri Toshkentda** (egasi, 2026-12-14) — talabga mos. Shuning uchun Vercel/Supabase'da
   faqat namuna va sinov ma'lumoti bo'ladi; haqiqiy mijoz buyurtmalari faqat Livops'da qabul qilinadi.

Xulosa: **Vercel + Supabase = faqat sinov va mijozga ko'rsatish uchun.** Real buyurtmalar Livops'da boshlanadi (9-bosqich).

---

## 4. Bosqichlar

Har bosqich: **nima qilinadi → sizdan nima kerak → tayyorlik belgisi.** Bir vaqtda bitta bosqich.

### 0-bosqich. Tayyorgarlik va tozalash
- Git: `v2-dizayn` tarmog'ini `master`'ga birlashtirish (siz tanlaysiz), eski Python fayllarining taqdiri
  (`build.py`, `content.py`, `auth.py`, `sayt_app.py`, `templates`siz endi ishlamaydi) — o'chirish yoki `arxiv/`ga olish. **Sizdan so'raladi.**
- `CLAUDE.md`ni yangi holatga qisqartirish (eski "Fade" ma'lumotlari `docs/`ga).
- Sayt uchun avtomatik testlar (Playwright, telefon 390 px): sahifa ochiladi, til almashadi, savat ishlaydi, xato yo'q.
- three.js'ni kechiktirib yuklash (kreslo birinchi ekran chiqqandan keyin), telefonda tezlik o'lchash.
- **Soxta kabinet:** haqiqiy kirish (6-bosqich) tayyor bo'lguncha yashirish yoki "tez kunda" deb qo'yish — **2 variant ko'rsatiladi.**
- **Sizdan:** git va eski fayllar bo'yicha qaror.
- **Tayyor:** testlar yashil, sayt avvalgidek ishlaydi.

### 1-bosqich. Server asosi (baza + API)
- Supabase'da yangi bepul loyiha (**ruxsatingiz bilan**), Vercel'da API.
- Baza jadvallari (Alembic migratsiyalari bilan):
  `staff` (xodim: rol owner/manager/master, telegram_id), `customers` (mijoz: telegram_id, ism, telefon, til),
  `masters`, `master_services`, `master_works`, `categories`, `products` (+ **`mxik_code`** — keyingi to'lov uchun kerak, pastga qarang),
  `product_media`, `bundles`, `courses`, `course_applications`, `orders`, `order_items`, `payments`, `favorites`, `addresses`,
  `reviews`, `events` (ko'rishlar va bosishlar), `settings` (manzil, telefon, ish vaqti, xarita, Instagram, yetkazish narxi va chegarasi),
  `audit_log` (kim nimani o'zgartirdi).
  4 tilli matnlar bitta `jsonb` maydonda (`{qq,uz,ru,en}`). Bo'sh bo'lsa: qq → uz.
- Hozirgi `catalog.js` dagi ma'lumot bazaga ko'chiriladi, `sample` belgisi saqlanadi.
- Sayt ma'lumotni API'dan oladigan bo'ladi. Ko'rinish o'zgarmaydi.
- Xavfsizlik: CSP va boshqa sarlavhalar, rasm/havola manzillarini tekshirish, so'rovlar sonini cheklash (rate-limit).
- **Sizdan:** Supabase loyihasini ochishga "ha". Kalitlarni `.env`ga o'zingiz yozasiz (men faqat nomlarini aytaman).
- **Tayyor:** sayt bazadan ishlaydi, hech narsa ko'zga o'zgarmagan, testlar yashil.

### 2-bosqich. Admin panel (`/admin`)
- Dizayn: saytning o'zi (Obsidian Ice), telefonda qulay: katta tugmalar, pastki menyu. **Avval 2-3 ko'rinish varianti.**
- Xodim kirishi ham Navbat boti orqali (6-bosqichdagi usul bilan). Telegram ID'si ro'yxatda bo'lgan xodim kiradi.
  Egasi xodimni qo'shadi va rol beradi. Parol yo'q.
- Rollar:
  - **Egasi:** hammasi, xodimlar, sozlamalar, statistika.
  - **Menejer:** buyurtmalar, kurs arizalari, tovarlar va qoldiq.
  - **Usta:** faqat o'z profili, xizmatlari, narxlari va ish rasmlari.
- Bo'limlar: ustalar, xizmatlar, ishlar galereyasi, tovarlar va kategoriyalar, to'plamlar (narx avtomatik hisoblanadi),
  kurslar, sozlamalar (manzil, telefon, ish vaqti, xarita, yetkazish), saytdagi raqamlar ("10+ yil" va h.k.).
- Rasm yuklash: serverda WebP'ga o'giriladi, 2 o'lchamda (480 va 1600 px), EXIF (joylashuv ma'lumoti) o'chiriladi.
- Har o'zgarish `audit_log`ga yoziladi.
- **Sizdan:** Jaxa, menejer va ustalarning Telegram akkauntlari (ID'ni bot o'zi oladi).
- **Tayyor:** egasi telefondan yangi tovar qo'shadi va u saytda chiqadi. Usta boshqa ustani o'zgartira olmaydi (test bilan).

### 3-bosqich. Do'kon va buyurtmalar
- Savat saqlanadi (sahifa yangilanganda yo'qolmaydi).
- Buyurtma formasi: ism, telefon (+998, to'g'ri format), olib ketish yoki yetkazish (manzil), izoh. Kirish majburiy emas.
- **Narx serverda qayta hisoblanadi.** Mijoz yuborgan narxga ishonilmaydi. Qoldiq tekshiriladi, yetkazish narxi va chegarasi
  sozlamalardan olinadi.
- Buyurtma raqami, "Rahmat" sahifasi, holatlar: yangi → tayyorlanmoqda → tayyor → yetkazildi / bekor.
- Xabar: yangi buyurtma **Navbat boti orqali** egasi va menejerga keladi (bot uchun alohida token kerak emas).
- `payments` jadvali hozirdan bor: `method = cash`. Keyin Click/Payme shu yerga qo'shiladi.
- Kurs arizasi: ism + telefon → admin + Telegram xabar.
- Ommaviy shartnoma (oferta) va maxfiylik siyosati sahifalari (matnni siz tasdiqlaysiz).
- **Tayyor:** sinov buyurtmasi bazaga tushadi, Telegram'ga xabar keladi, admin holatni o'zgartiradi.

### 4-bosqich. Navbat boti bilan bog'lash: yozilish
- Botda Jaxa va ustalarni ro'yxatdan o'tkazish (har biri alohida "yakka usta", bot qoidasi).
- Saytdagi tugmalar bot havolasiga o'tadi:
  - umumiy: `?start=s_<slug>_w`;
  - usta: `s_<slug>_m<id>_w`;
  - xizmat: `s_<slug>_v<id>_w`.

  Bu havolalar bot hujjatida (`docs/08-V2-PRODUCT.md`) bor.
- Ish **bot loyihasida** ham bo'ladi (alohida git, alohida sessiya).
- **Sizdan:** botda Jaxa va ustalarni qo'shish (yoki menga ruxsat), har birining slug'i.
- **Tayyor:** saytdagi "Jazılıw" botda kerakli ustaning bo'sh vaqtlarini ochadi.

### 5-bosqich. (Bot tomoni) Sayt uchun xizmatlar
- Botga ikkita yangi narsa qo'shiladi:
  1. **"Saytga kirish"** — bot `login_<kod>` bilan kelgan odamni tasdiqlaydi va saytga xabar beradi.
  2. **"Saytdan xabar"** — sayt yuborgan buyurtma va ariza xabarlarini egasi va menejerga yetkazadi.
- Bot va sayt bir-biri bilan maxfiy kalit (`BOT_SHARED_SECRET`) va imzo bilan gaplashadi. Begona odam soxta xabar yubora olmaydi.

### 6-bosqich. Mijoz kirishi, kabinet, sharhlar
**Kirish (sizning g'oyangiz, biroz soddalashtirilgan):**
1. Saytda "Kirish" bosiladi → Navbat boti ochiladi (`?start=login_<bir martalik kod>`).
2. Mijoz botda **Start** bosadi (birinchi marta bo'lsa, telefon raqamini ulashadi).
3. Bot "Saytga kirdingiz ✅" deb javob beradi, sayt **o'zi** kirgan holatga o'tadi. Kod terish shart emas.

Natija siz xohlagandek: mijoz botga ham qo'shiladi. Agar mijoz boshqa qurilmada bo'lsa (masalan, kompyuterda sayt,
telefonda Telegram), ikkinchi yo'l ham bo'ladi: bot 6 xonali kod yuboradi, mijoz uni saytga yozadi. Kod 5 daqiqa ishlaydi,
5 marta xato kiritilsa bloklanadi.

**Kabinet:** buyurtmalar tarixi va holati, sevimlilar, manzillar, til. Eski soxta kabinet butunlay o'chiriladi.

**Sharhlar:** faqat buyurtma bergan yoki botda yozilib kelgan mijoz qoldira oladi. Admin javob beradi yoki yashiradi.

**Tayyor:** telefonda ham, kompyuterda ham kirish ishlaydi. Begona odam boshqa mijozning buyurtmasini ko'ra olmaydi (test bilan).

### 7-bosqich. Statistika paneli (egasi uchun)
- Tushum va buyurtmalar (kun, hafta, oy), eng ko'p sotilganlar, kam qolgan tovarlar, buyurtma holatlari.
- Saytga kirishlar va har ustaning "Yozilish" bosilishlari. Shaxsiy ma'lumotsiz, o'z `events` jadvalimizda, tashqi analitikasiz.

### 8-bosqich. Sifat, haqiqiy ma'lumot va mijozga ko'rsatish
- **Haqiqiy ma'lumot (Jaxadan):** ustalar (rasm, xizmat, narx), ish rasmlari, tovarlar (rasm, narx, qoldiq), kurslar,
  to'liq manzil, telefon, xarita nuqtasi, Instagram, ish vaqti. Namunalar o'chiriladi yoki "namuna" bo'lib qoladi.
- **Matnlar Tilmoch orqali:** o'zbekcha va ruscha matnlar imlo tekshiruvidan (proofread) o'tadi, yetishmagan tarjimalar to'ldiriladi.
  Bepul tarif (2026-12-14 holati): kuniga 20 000 belgi tarjima va 3 000 so'z tekshiruv. Saytdagi matnlar 1-3 kunda bepul sig'adi;
  yetmasa pullik tarif — egasining ruxsati bilan. Qoraqalpoqchani Tilmoch qo'llashi avval kichik matnda sinaladi; baribir
  ona tili egasi oxirgi marta ko'rib chiqadi.
- Keyin (ixtiyoriy): admin panelda "Tarjima qilish" tugmasi (Tilmoch API orqali), admin bitta tilda yozsa, qolganlari taklif qilinadi.
- SEO: `og:` teglar (ulashganda rasmli kartochka), JSON-LD (Google uchun), sitemap, robots. Namuna bor ekan — `noindex`.
- Tekshiruv: 360 / 390 / 412 px telefonlar, Telegram va Instagram ichidagi brauzer, Samsung'da 60 fps, Lighthouse, kirish qulayligi,
  xavfsizlik tekshiruvi (claude-security), barcha rollar testi.
- Mijozga sinov manzilida (Vercel) ko'rsatish.
- **Tayyor:** mijoz (Jaxa) loyihani tasdiqlaydi.

### 9-bosqich. Livops'ga ko'chirish va ishga tushirish (mijoz tasdiqlagach)
1. Livops'da loyiha (`python` preset — API + statik sayt), Postgres (1 GB, ~9 000 so'm/oy), S3 bucket.
   **Har biri pullik: faqat sizning "ha"ingiz bilan.**
2. Env o'zgaruvchilar (`DATABASE_URL`, `S3_*`, `BOT_*`, `SESSION_SECRET`, `SITE_URL`).
3. Bazani ko'chirish: `pg_dump` (Supabase) → `pg_restore` (Livops). Rasmlarni bucket'dan bucket'ga nusxalash.
4. Domen olinadi (masalan `jaxabarber.uz`; nom va xarid egasi bilan kelishiladi), Livops'ga ulanadi (`add_domain` → DNS yozuvi
   → `verify_domain`), HTTPS avtomatik. Kirish bot orqali bo'lgani uchun BotFather'da domen sozlash shart emas.
5. Botda sayt manzilini yangilash (`SITE_URL`), BotFather sozlamalari.
6. To'liq tekshiruv (buyurtma, kirish, xabar, admin), keyin Vercel o'chiriladi yoki yo'naltiruvchiga aylanadi.
7. Kunlik zaxira nusxa (backup) va xatolar haqida xabar (monitoring).

---

## 5. Kelajak: Click va Payme (hozir faqat tayyorgarlik)

Hozirdan qilinadi (1-3-bosqichlarda): `payments` jadvali, buyurtmaning `payment_status` maydoni, tovarlarda **MXIK (IKPU) kodi**
maydoni. To'lov tizimlari har bir tovar uchun MXIK kodi va fiskal chek ma'lumotini so'raydi.

Keyin qo'shish uchun kerak:
- **Jaxa tomonidan:** YaTT yoki MChJ, bank hisob raqami, Click va Payme bilan merchant shartnoma, har tovar uchun MXIK kodi.
- **Texnik:**
  - **Payme Merchant API** (JSON-RPC): CheckPerformTransaction, CreateTransaction, PerformTransaction, CancelTransaction,
    CheckTransaction, GetStatement.
  - **Click SHOP API:** Prepare va Complete, `sign_string` (MD5) tekshiruvi.
  - Ikkalasi faqat HTTPS'da ishlaydi va sandbox (sinov rejimi) testlaridan o'tishi kerak.
- **Qoidalar:** summa faqat serverdan olinadi; bir to'lov ikki marta hisoblanmaydi; bekor qilish va qaytarish to'g'ri ishlaydi.
- Bu **9-bosqichdan keyin** (Livops'da, o'z domenida) qilinadi, chunki to'lov tizimlari doimiy manzil so'raydi.

---

## 6. Ishlatiladigan skillar (`/find-skills` natijasi bilan)

| Bosqich | Skill | Holat |
|---|---|---|
| Hammasi | `superpowers:writing-plans`, `executing-plans`, `test-driven-development`, `verification-before-completion` | o'rnatilgan |
| 1, 3, 6 | `supabase-postgres-best-practices` (baza, indekslar, migratsiyalar) | o'rnatilgan |
| 1 | `supabase/agent-skills@supabase` — Supabase'ning rasmiy skilli (390K o'rnatish) | **o'rnatish tavsiya** (ruxsatingiz bilan) |
| 1, 5 | `api-and-interface-design` (API tuzilishi, bot ↔ sayt) | o'rnatilgan |
| 2, 6 | `sayt-dizayn`, `design-taste-frontend`, `frontend-design` (admin va kabinet ko'rinishi) | o'rnatilgan |
| 3 | `ecommerce-checkout-optimization` (nexscope-ai, 1.8K) — ixtiyoriy | o'rnatilmagan |
| 6, 8 | `security-review`, `claude-security` (kirish, rollar, XSS) | o'rnatilgan |
| 8 | `audit-suite` (perf, ux, a11y), `jury`, `searchfit-seo` (SEO, JSON-LD) | o'rnatilgan |
| 9 | LivOps konnektori (loyiha, baza, bucket, domen) | ulangan |
| Click/Payme | Topilgan skill (5 o'rnatish) ishonchsiz — **o'rnatilmaydi**, rasmiy hujjatlar bilan ishlanadi | — |

---

## 7. Sizdan kerak bo'ladigan narsalar (umumiy ro'yxat)
- 0: git tarmog'i va eski Python fayllari bo'yicha qaror; soxta kabinet varianti.
- 1: Supabase loyihasiga ruxsat; kalitlarni `.env`ga o'zingiz yozasiz.
- 2: xodimlarning Telegram akkauntlari va rollari.
- 4: botda Jaxa va ustalarni qo'shish.
- 8: Jaxadan haqiqiy ma'lumot va rasmlar; qoraqalpoqcha matnni tekshiradigan odam; oferta matni.
- 9: Livops xarajatlari va domen xaridiga ruxsat; Livops serverlari qayerda joylashganini aniqlash.
- Keyin: Click/Payme uchun Jaxaning YaTT/MChJ hujjatlari va shartnomalar.

## 8. Oylik xarajat (Livops, taxminiy — Livops narx ro'yxati bo'yicha, 2026-12-14)
| Narsa | so'm/oy |
|---|---|
| Sayt + API (Python server, 256 MB) | ~29 000 (yoki konteyner ~39 000 — ishga tushirishda aniqlanadi) |
| Postgres baza 1 GB | ~9 000 |
| Rasmlar ombori 5 GB | ~15 000 |
| Navbat boti | allaqachon Livops'da ishlayapti, qo'shimcha yo'q |
| **Jami (AI'siz)** | **~53 000 – 63 000** + domen (yiliga, registratorga qarab) |
Livops Hobby tarifi (49 000/oy) egasining umumiy jamoa tarifi — bu loyihaga alohida hisoblanmaydi. Aniq narx ishga tushirishda Livops'dan qayta olinadi.

## 9. Ochiq savollar
- Haqiqiy ishga tushirishdan oldin Vercel Hobby tarifining notijorat cheklovi: sinovdan keyin darhol Livops'ga o'tamizmi?
- Ingliz tili kerakmi (hozir 4 til)? Har til admin panelda ham to'ldirilishi kerak bo'ladi.

---

## 10. Ixtiyoriy: avtonom AI yordamchi (mijoz xohlasa)

**Vazifasi:** egasi (va menejer) Telegram'da savol beradi: "bugun nechta buyurtma?", "qaysi tovar tugayapti?", "o'tgan hafta
qaysi usta ko'p bosildi?"; har kuni ertalab qisqa hisobot (savdo, xatolar, shubhali kirishlar); haftada bir marta chuqurroq
xavfsizlik tahlili (muvaffaqiyatsiz kirishlar, so'rovlar chegarasi oshishi, admin o'zgarishlari, server xatolari).
**Faqat o'qiydi va xabar beradi.** O'zi hech narsani o'zgartirmaydi: o'zgartirish kerak bo'lsa taklif qiladi, odam tasdiqlaydi.

**Qayerda ishlaydi:** sayt API'sining ichida (alohida server kerak emas), javoblar Navbat boti orqali. Qo'shimcha hosting: 0 so'm.

**Qurish qoidalari (`agent-quramiz` skilli):** arzon model asosiy (Claude Haiku 5.5), kuchli model (Sonnet 5.5) faqat uzun murakkab
savolga; asboblar avval qisqa natija (son, xulosa) beradi; savolga ko'pi bilan 5 asbob chaqiruvi, 1 500 token javob; har savol
narxi logga yoziladi va oylik chegaradan oshsa egasiga xabar boradi; salomlashish va mavzudan tashqari savolga asbobsiz bir qatorda javob.

**Narxlar (OpenRouter, 2026-12-14, 1 mln token uchun):** Haiku 5.5 — kirish $0.10, chiqish $0.50; Sonnet 5.5 — kirish $2, chiqish $10.
Bir savol ≈ 21 000 kirish + 800 chiqish token (3 ta chaqiruv) → **Haiku ≈ $0.003, Sonnet ≈ $0.05.**
Kunlik hisobot ≈ $0.002 (Haiku). Haftalik xavfsizlik tahlili ≈ $0.13 (Sonnet).

| Variant | Savollar | Model | Oyiga ($) | Oyiga (so'm, 1$ ≈ 12 500 deb) |
|---|---|---|---|---|
| Kichik | kuniga 3 ta + kunlik hisobot | Haiku | ~$0.4 + haftalik tahlil $0.55 ≈ **$1** | ~12 000 |
| O'rta | kuniga 10 ta (20% Sonnet) + hisobot + haftalik tahlil | aralash | ≈ **$4.5** | ~56 000 |
| Katta | kuniga 30 ta (50% Sonnet) + kunlik Sonnet hisobot | aralash | ≈ **$26** | ~325 000 |

Taqqoslash: Navbat botidagi shunga o'xshash "Qo'riqchi" yordamchi (kuniga 1-2 savol) real o'lchovda oyiga ~6 000 so'm.
Bu jadval — reja uchun taxmin. Qurilgach 5-10 ta haqiqiy savol bilan o'lchanadi va mijozga haqiqiy raqam ko'rsatiladi.
Mijozga beriladigan narx = shu xarajat + sizning xizmat haqingiz (siz belgilaysiz). Oylik chegara (masalan $10) qo'yiladi, oshsa yordamchi
to'xtaydi va egasiga xabar boradi.

**Qachon:** 7-bosqichdan keyin (statistika va loglar tayyor bo'lgach), Livops'da. Mijoz "ha" desa.

**Ixtiyoriy kengaytma:** saytda mijozlar uchun chat-yordamchi ("qaysi shampun quruq sochga?", "ish vaqti?"). Bu boshqa hajm:
kuniga 50 suhbat × ~$0.004 (Haiku) ≈ **$6/oy (~75 000 so'm)**. Alohida kelishiladi.
