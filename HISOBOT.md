# Navbat sayt — hisobot

Saytga oid har bir o'zgarishdan keyin shu faylga yoziladi: nima o'zgardi va qanday ko'rish.

Bot hisoboti alohida: `../barbershop_nawbet_bot/navbat-bot/HISOBOT.md`.

> Quyidagi bo'limlar 2026-11-13 gacha bot hisobotida turgan edi. Ulardagi fayl yo'llari ESKI (bot papkasi,
> `scripts/export_demo_site.py`, `jaxabarber-sayt/`). Yangi yo'llar: "Bot va sayt alohida loyiha bo'ldi" bo'limida
> va `README.md` da.

---

## Yangi sayt: "harakatli" sahifa (JaxaBarber namunasi)

- **Ko'rinishi:** to'q grafit fon, och krem kartochkalar, bitta mis rang (siz tanlagan A variant). Milliy naqshlar yo'q.
- **Asosiy effekt:** sahifani pastga surganda soch olish mashinkasi aylanadi, qismlarga sochiladi va yana yig'iladi.
  Mashinka **butun sahifa bo'ylab orqa fonda** turadi (siz so'ragandek) va oxirigacha harakatlanib boradi.
- **Bosh qismda 4 ta sarlavha almashadi:** usta nomi va reytingi → "Har bir detal — joyida." → "Usta qo'li. Aniq chiziq." →
  "Keyingi obrazingiz shu yerdan boshlanadi." + "Yozilish" tugmasi.
- **Pastda:** xizmatlar va narxlar (har birida "Yozilish"), ish rasmlari, mijozlar fikri va usta javoblari, ish vaqti, manzil.
  Telefonda "Yozilish" tugmasi doim pastda turadi.
- **Ma'lumotlar botdan olinadi**, shuning uchun boshqa ustaga ham shu sahifa tayyor: faqat video almashtiriladi.
- **Mashinka hozircha qoralama** — uni kod bilan chizdim (sodda shakllar). Higgsfield'da haqiqiy ko'rinishga keltirilsa,
  faqat rasmlar almashtiriladi, sahifaga tegilmaydi.
- **Ko'rish:** kompyuterda http://localhost:8010/jaxabarber (namuna ma'lumotlar bilan) va http://localhost:8010/bosh (bo'sh profil).
- **Higgsfield:** sinov yoqilmagan (bepul tarif). MotionSites: 3 ta bepul ochishdan 2 tasi qoldi.
- **Testlar:** yashil. Haqiqiy telefonda hali sinalmagan.

### Sayt: sizning 3 ta tuzatishingiz

- Kartochkalar endi **o'rtada va rangsiz** (shaffof) — orqadagi mashinka matn ortidan ko'rinib turadi.
- Mashinka bosh qismdan keyin ekran **o'rtasiga** o'tadi.
- Orqa fonda mashinka endi **bir xil aylanmaydi**: uch tomonga og'ib aylanadi va ikki xil usulda sochiladi
  (bir marta yon tomonlarga, bir marta uzunasiga). Buning uchun alohida 180 kadrlik harakat chizildi.
- Mashinka **qizil** qilindi (Jaxaning mashinkasi qizil). Higgsfield uchun manba video tayyor:
  `higgsfield/mashinka-manba.mp4` (5 soniya, 1080×1080).

### Sayt: haqiqiy mashinka videosi (Higgsfield)

- Siz Higgsfield'da bepul urinish bilan yasagan video saytga qo'yildi: qizil korpusli, tilla detalli haqiqiy mashinka
  aylanadi, sochiladi va yig'iladi. Video: `higgsfield/mashinka-higgsfield.mp4`.
- Video 120 ta kadrga bo'lindi (telefon uchun 0,8 MB, kompyuter uchun 1,4 MB).
- Pastda, orqa fonda shu kadrlar oldinga-orqaga aylanadi, rasm esa sekin burilib, kattalashib-kichrayib turadi.
- Tilla taxtachada o'qib bo'lmaydigan bo'rtma belgilar bor (brend nomi emas).
- Kod bilan chizilgan qoralama saqlab qo'yildi: `scripts/render_clipper_frames.py` bilan qaytarish mumkin.

### Sayt: to'liq tuzilma (12 bo'lim) va uch til

- **Yangi bo'limlar:** raqamlar (tajriba, kelgan mijozlar, o'rtacha baho, eng arzon narx — mashinkaning ikki yonida),
  "Usta haqida", "Qanday yozilaman?" (3 qadam), "Qoidalar" (savol-javob: bekor qilish, ko'chirish, oldindan to'lov,
  eslatma, kechikish), xarita, pastda telefon va Instagram.
- **Tepa panel:** bo'limlarga havolalar va til tugmasi **QQ · UZ · RU**.
- **Uch til:** qoraqalpoqcha, o'zbekcha, ruscha. Bot ikki tilda qoldi (o'zbek, rus); qoraqalpoqcha faqat saytda.
  Qoraqalpoqcha matnlar `web/i18n_qq.py` faylida — **tekshirib, xatosini ayting** (men ona tili egasi emasman).
- **Raqamlar va qoidalar faqat haqiqiy ma'lumotdan** chiqadi: ma'lumot bo'lmasa, bo'lim ko'rsatilmaydi.
- **Harakat:** sarlavha so'zlari birin-ketin ko'tariladi, raqamlar sanalib chiqadi, qadamlar navbat bilan yonadi,
  matnli kartochka ekran o'rtasiga kelganda mashinka xiralashadi, kartochkalar orasida yana yorishadi.
- Ish rasmlari bosilganda kattalashadi (surib o'tkazish, klaviatura, yopish tugmasi).
- Logotip qilinmadi — siz uni keyin alohida qildirasiz.
- Keyingi sayqal: kompyuterda sharhlar jurnal uslubida (chapda ism, o'ngda katta matn); bosh ekran oxirida mis halqa
  kengayib, keyingi bo'limga yo'l ochadi; matnning o'qilishi eng yorqin kadrda o'lchandi (me'yordan yuqori) va testga
  qo'yildi; planshet (768) va katta ekran (1920) da ko'rib chiqildi.
- MotionSites'ning qolgan 2 ta bepul ochishi ishlatildi ("Cordex", "Digital Experiences"; endi 0 ta qoldi). Olinganlar:
  tepadagi havolalar uchun suzuvchi shisha panel, kartochkalarda "suyuq shisha" hoshiya, sarlavhalarning xiradan
  tiniqlashib chiqishi, raqamlar yonida mis chiziqcha, burchakda yuklanish foizi.

## Sayt internetda: https://jaxabarber.vercel.app (namuna)

- Jaxaga ko'rsatish uchun Vercel'ga chiqarildi (sizning Vercel hisobingiz, bepul). Tillar: `/` o'zbekcha, `/qq/`, `/ru/`.
- **Bu namuna:** pastda (telefonda tepada) "Namuna sahifa: narxlar hozircha misol uchun" yozuvi turadi. Google'da
  chiqmaydi (noindex).
- **Faqat Jaxaning o'zi e'lon qilgan narsalar:** ism, Nukus, Instagram, "10+ yil tajriba". O'ylab topilgan sharhlar,
  reyting, telefon, manzil va ish vaqti **olib tashlandi**. Xizmatlar va narxlar — misol.
- **"Jazılıw / Yozilish" tugmasi** hozircha botni oddiy ochadi (Jaxa botda yo'q). Jaxa ulangach, havolalar uning
  sahifasiga bog'lanadi va saytni qayta chiqaraman.
- Saytga necha kishi kirgani hisoblanmaydi (Vercel'dagi sayt bazaga ulanmaydi).
- Qayta chiqarish: `python scripts/export_demo_site.py ../../jaxabarber-sayt`, keyin o'sha papkada `npx vercel deploy --prod`.
- **Tuzatish (sizning so'zingiz bilan):** olib tashlangan bo'limlar qaytarildi — sharhlar (har birida "namuna" belgisi),
  reyting, "1240 mijoz", ish vaqti, "Nukus shahri" va xarita, qoidalar. Pastdagi yozuv: "Namuna sahifa: narxlar, sharhlar
  va raqamlar misol uchun". Telefon raqami qo'yilmadi (o'ylab topilgan raqam begona odamniki bo'lib chiqishi mumkin).
  "Bugun" belgisi endi telefonning o'z kuni bo'yicha chiqadi; "hozir ochiq" yozuvi namunadan olib tashlandi.

## Sayt: sifat va sizning 7 ta talabingiz (2026-11-14)

- **Mashinka tiniqroq:** videodan kadrlar qaytadan olindi: shovqin tozalanadi, sifatli kattalashtiriladi va qirralar
  o'tkirlashtiriladi. Uch o'lcham: 480 px (darhol ochiladi), 1080 px (telefon), 1440 px (kompyuter). Format AVIF
  (eski brauzerlarda WebP). Telefon jami ~2,5 MB, kompyuter ~3,4 MB. Brauzer kadrni endi deyarli cho'zmaydi.
- **Silliq harakat:** kadrlar orasida aralashtirib o'tiladi (sakrash yo'q); surish to'xtaganda mashinka prujinadek
  ozgina o'tib, qaytadi; tinch turganda o'zi oldinga-orqaga tebranadi; kompyuterda sichqonchaga qarab og'adi.
- **Bosh qism qisqardi:** telefonda 3 ekran, kompyuterda 3,6 ekran (avval 4,4).
- **Birinchi ekranda "Telegram orqali yozilish" tugmasi** va ishonch gapi ("Bepul bekor qilish · 2 soat oldingacha").
- **Ava:** tepada dumaloq rasm (rasm bo'lmasa bosh harf) va ism.
- **Ranglar:** qora + mashinkaning qizili, oq matn. Qo'ng'ir yo'q, xira parda yo'q, yengil "plyonka donasi".
- **Raqamlar:** bitta toza qator: tajriba · reyting · mijozlar. Narx "Xizmatlar" sarlavhasiga ko'chdi.
- **"Usta haqida" plitkalari:** katta rasm (rasm bo'lmasa qizil plitkada bosh harf), ulkan ism, belgilari, o'z so'zi, Instagram.
- **Sichqoncha:** magnit tugmalar, og'adigan kartochkalar, kursor ortidan qizil nur, menyuda suzuvchi belgi, o'z kursori
  ("Yozilish" tugmasi ustida halqa kattalashib so'zni ko'rsatadi).
- **Pastdagi namuna yozuvi olib tashlandi** (sharhlardagi kichik "namuna" belgisi qoldi).
- Vercel'dagi sayt hali ESKI holatda: chiqarish sizning ruxsatingiz bilan.

## Bot va sayt alohida loyiha bo'ldi (2026-11-13)

- **Yangi papka `navbat-sayt`** — ustalarning saytlari. O'z git'i va o'z Python muhiti bor. Ichida:
  `ustalar/jaxabarber/` (Jaxaning ma'lumoti `data.json`, mashinka kadrlari, asl videolar), `templates/` (sahifa),
  `static/` (dizayn va animatsiya), `i18n/` (uz / qq / ru matnlar), `tools/` (videodan kadr qirqish),
  `promptlar/` (JaxaBarber topshiriqlari), `dist/jaxabarber/` (tayyor sayt, Vercel shu yerdan). Qo'llanma: `README.md`.
- **Bot papkasidan sayt fayllari olib tashlandi:** sayt shabloni, animatsiya, kadrlar, qoraqalpoqcha sayt matnlari va
  sayt skriptlari. Botning eski oddiy sahifalari (`salon_pro`, `salon`) joyida qoldi.
- **Ikkalasini bitta narsa bog'laydi:** botdagi `scripts/export_site_data.py` — usta botga ulangach, uning ma'lumotini
  (xizmatlar, narxlar, ish vaqti, sharhlar) saytning `data.json` fayliga yozadi. Sayt bazaga umuman ulanmaydi.
- **Asosiy papka tozalandi:** `higgsfield/`, `jaxabarber-sayt/` va `JAXABARBER-*.md` fayllar `navbat-sayt` ichiga
  ko'chdi. Asosiy papkada faqat bot, sayt, hisobot va reja qoldi.
- **Tekshirildi:** yangi loyihada yig'ilgan sayt Verceldagi jonli sayt bilan uchala tilda bir xil (farq yo'q).
  Testlar: bot 499 ta (bazasi bilan), sayt 14 ta — hammasi o'tdi. Vercel'ga qayta chiqarilmadi (kerak emas).
- Saytni ko'rish: `navbat-sayt` papkasida `.venv/Scripts/python preview.py` → http://localhost:8010/

## Hisobot sayt loyihasiga ko'chdi (2026-11-13)

- Saytga oid bo'limlar bot hisobotidan shu faylga ko'chirildi. Bundan keyin sayt o'zgarishlari shu yerga yoziladi.

## Eski ma'lumotlar tozalandi (2026-11-13)

- **`CLAUDE.md`** 10 KB dan 5,5 KB ga qisqardi: bot davridagi uzun tarix qisqa xulosaga aylandi.
- **O'chirildi:** `promptlar/` dagi ikkita eski topshiriq (`JAXABARBER-SAYT-PROMPT.md`, `-V3.md`); ularning o'rnini
  `JAXABARBER-FINAL-PROMPT.md` bosgan. Ikkalasi git tarixida qoladi. Testlar: 14 ta o'tdi.

## Papkalar nomi o'zgardi (2026-11-13)

- Bu loyiha endi **`D:\Proyektler\Barbershop\JaxaBarber_sayt`** (avval `D:\Proyektler\Salon_ochret\navbat-sayt`).
  Bot: `D:\Proyektler\Barbershop\barbershop_nawbet_bot\navbat-bot`.
- Hujjatlardagi yo'llar yangilandi; yuqoridagi eski bo'limlarda eski nomlar qolgan (tarix).
- Tekshirildi: 14 ta test o'tdi, sayt yangi papkadan ochildi: http://localhost:8010/ (uz, /qq/, /ru/).

## Sayt: telefon, mashinka qotishi, harflar va yashirin tahrirlash (2026-11-14)

Topshiriq: `promptlar/JAXABARBER-TUZATISH-PROMPT.md`. Hammasi `tuzatishlar` branchida, Vercel'ga **chiqarilmadi**.

- **Mashinka qotmaydi:** endi uni alohida oqim (Worker) chizadi. Kadrlar oldindan ochib qo'yiladi. Sarlavhalardagi
  xiralash filtri va tepadagi "shisha" xiralash olib tashlandi. Hech narsa qilinmayotganda mashinka tinch turadi.
  Telefonda tebranish yarim tezlikda ishlaydi va 20 soniyadan keyin to'xtaydi.
- **Kvadrat va qizil dumaloq yo'q:** kadrlar qaytadan qirqildi. Fon sahifa qorasi bilan bir xil (#0a0a0b), chetlari
  yumshoq. Qizil nur endi mashinka atrofida tekis tarqaladi. Kadrlar avvalgidan yengil: telefon to'plami 2,7 MB
  o'rniga 1,8 MB.
- **Kompyuterda sudraluvchi dumaloq kursor olib tashlandi.** Magnit tugmalar va og'adigan kartochkalar joyida qoldi.
- **Olib tashlandi:** "Bepul bekor qilish…" yozuvi (3 joyda) va "↓ pastga suring". Bu ma'lumot "Qoidalar" bo'limida bor.
- **Pastdagi "Jaxa Barber" yozuvi** endi har qanday ism uzunligida ekranga sig'adi va o'rtada turadi.
- **Tepadagi panel:** telefoningizda ustida ko'ringan bo'shliq endi panel rangiga bo'yaladi. **O'z telefoningizda
  tekshiring.** Kompyuterdagi telefon rejimida bu bo'shliq chiqmadi, shuning uchun sababini to'liq aniqlab
  bo'lmadi. Til tugmalarini barmoq bilan bosish osonlashdi (44 px).
- **Telefonda harakat:** bosganda barmoq ostidan qizil to'lqin chiqadi. "Yozilish" bosilganda telefon qisqa
  titraydi (Android). Mashinka barmoqqa va telefon qiyaligiga qarab og'adi (Android). Kartochkalar kirib kelganda
  yengil buriladi. Pastdagi "Yozilish" tugmasi "nafas oladi".
- **Shaffoflik:** matnli kartochkalar 90%, raqamlar bandi va Instagram plitkasi 80%. Mashinka kadrlarida haqiqatan
  oq yaltiroq joylar bor, shuning uchun matn o'qilishi shu eng yorqin nuqtaga qarab testda o'lchanadi.
- **Harflar:**
  - Qoraqalpoqcha 2016-yilgi alifbo bo'yicha: bosh harflarda ı → Í ("USTA HAQQÍNDA").
  - Onest shriftida yo'q Ǵ ǵ harflari unga juda o'xshash Golos Text'dan olinadi.
  - O'zbekcha **yangi alifboda** (Ş Ç Ö Ğ): "Qönğiroq", "Çorşanba", "Yoziliş". Qonun **2027-yil 22-apreldan**
    kuchga kiradi, batafsil imlo qoidalari hali e'lon qilinmagan. Eski yozuvga qaytarish uchun `UZ_ALIFBO=1995`.
  - **Diqqat:** qoidalardagi bot tugmalari nomi ("Vaqtni köçiriş") botning o'zida hali eski alifboda.
- **Har tilga alohida ma'lumot:** usta haqida matn, xizmat nomlari va manzil QQ / UZ / RU da alohida yoziladi.
  Botdan oddiy o'zbekcha matn kelsa ham ishlaydi.

### Yashirin tahrirlash (Jaxa saytni o'zi o'zgartiradi)

- **Kirish:** chap tepadagi dumaloq logotipni 1 soniya ichida 3 marta bosing (yoki manzil oxiriga `#tahrir` yozing),
  keyin login va parolni kiriting.
- **O'zgartirish:** o'zgartirsa bo'ladigan joylar qizil punktir va ✎ bilan belgilanadi. Bosilgan joy uchun pastdan
  oyna chiqadi, matnni uch tilda yozish mumkin. "Hammasi" tugmasi ekranda ko'rinmaydigan qismlarni ham ochadi:
  ish vaqti, qoidalar, Google uchun tavsif. Xizmatlarni qo'shish, o'chirish va tartibini o'zgartirish mumkin.
  Xaritadagi joy "📍 Mening joylashuvim" tugmasi yoki Yandex havolasi orqali belgilanadi.
- **Saqlash va chiqarish:** "Saqlash" faqat Jaxaga ko'rinadigan qoralamani saqlaydi. "Chiqarish" bosilgandan keyin
  o'zgarish 1 daqiqa ichida hammaga ko'rinadi. Oxirgi 20 versiya saqlanadi va "⋯" → "Versiyalar" orqali
  qaytarish mumkin. Parolni almashtirish ham shu menyuda.
- **O'zgartirib bo'lmaydi:** reyting, baholar soni, "mijoz keldi" soni va mijozlar sharhlari. Namuna sharhlarni
  faqat yashirish mumkin. Jaxa botga ulangach, narx, ish vaqti va qoidalar faqat botda o'zgaradi.
- **Himoya:** parol serverda tekshiriladi va sahifa kodida bo'lmaydi. 5 marta xato kiritilsa, kirish 15 daqiqaga
  yopiladi. Oddiy mijoz tahrirlash kodini umuman yuklamaydi.
- **Kompyuterda sinash:** `.venv/Scripts/python preview.py`. Lokal login `.env.local` faylida turadi; o'zingiznikini
  qilish uchun: `.venv/Scripts/python tools/parol.py --local`.

### Sizdan kerak

1. **Variantlarni tanlang** (`variantlar/` papkasida skrinshotlar bor; lokal saytda manzil oxiriga yozib ko'rasiz):
   - **Bo'limlar menyusi:**
     - `?nav=a` — panel ostida tugmachalar;
     - `?nav=b` — ☰ tugmasi bosilganda pastdan ro'yxat chiqadi;
     - `?nav=c` — a kabi, lekin pastga surganda yashirinadi, yuqoriga surganda chiqadi.
   - **Dumaloq ava:**
     - `?ava=a` — ism ustida katta dumaloq;
     - `?ava=b` — ism plitkasi ichida kichik dumaloq.
2. **Qoraqalpoqcha so'zlarni tekshiring** (men ona tili egasi emasman):
   - "Eslatpe" (eslatma). Balki "Eskertpe" bo'lishi kerakdir?
   - "tastıyıqlaǵannan".
   - "Bólimler" (bo'limlar).
   - Jaxa haqida: "10 jıldan artıq tájiriybe. Jaxa Barber salonınıń iyesi. Hár bir klientke ayrıqsha itibar."
   - Xizmatlar: "Shash alıw", "Saqal alıw", "Shash + saqal", "Balalar shashın alıw".
   - Manzil: "Nókis qalası".
   - Ruscha xizmat nomi "Борода" ham tekshirib ko'ring.
3. **Tahrirlashni internetga chiqarish uchun ruxsatingiz kerak:**
   - Vercel hisobingizda bepul Upstash Redis ombori ochiladi.
   - Login va parol `tools/parol.py` bilan tayyorlanadi. Parolni o'zingiz kiritasiz.
   - Vercel sozlamalariga quyidagilar yoziladi: `EDITOR_LOGIN`, `EDITOR_PASSWORD_HASH`, `SESSION_SECRET` (va
     xohlasangiz `OWNER_LOGIN`, `OWNER_PASSWORD_HASH`).
   - Keyin sayt `build.py jaxabarber --editor` bilan yig'iladi va chiqariladi.
   - Vercel'ning bepul tarifi shartlarga ko'ra tijoriy bo'lmagan ish uchun. Ustalarga sotishni boshlaganda pullik
     tarif yoki o'z serveringiz kerak bo'ladi.
- **Testlar:** 36 ta, hammasi o'tdi.
- **Haqiqiy telefonda hali sinalmagan:** qotish, tepadagi panel, qiyalikka qarab og'ish. Kompyuterdagi telefon
  rejimida tekshirildi.

## Sizning tanlovingiz va internetga tayyorlash (2026-11-14)

- **Qoldi:** panel ostidagi bo'limlar tugmachalari va katta dumaloq ava (A variantlar). B va C olib tashlandi.
- Telefonda "Jaxa", "Barber" va "10 yil tajriba" endi dumaloq ostida, o'rtada turadi.
- Qoraqalpoqcha: "Eslatpe" o'rniga **"Eskertpe"** (3 joyda), siz tasdiqlagandek.
- Bot uchun eslatmalar botning `CLAUDE.md` fayliga yozildi (bot repoda commit qilinmadi). Bot papkasi endi
  `barbershop_nawbet_bot/nawbet_bot`, sayt hujjatlaridagi yo'llar yangilandi.
- **Tahrirlashni internetga chiqarish:**
  - Server funksiyasi Vercel'ning sinov manzilida ishladi.
  - Upstash ombori Frankfurtda ochiladi, tarifi bepul. Pullik tarifga avtomatik o'tish **o'chirilgan**.
  - Login va parolni `tools/parol.py --vercel` to'g'ridan-to'g'ri Vercel'ga yozadi, parol ekranda ko'rinmaydi.
- **Internetga chiqdi (2026-11-14):** https://jaxabarber.vercel.app endi tahrirlash bilan ishlaydi.
  - Upstash ombori ochilib, loyihaga ulandi (siz shartlarni qabul qildingiz, tarif bepul).
  - Login va parolni siz `tools/parol.py --vercel` bilan yozdingiz.
  - Tekshirildi: 3 tilda sahifalar ochiladi va keshdan tez beriladi. Kirishsiz tahrirlash ishlamaydi, noto'g'ri
    login rad etiladi, begona saytdan kelgan so'rov bloklanadi.
  - Haqiqiy login bilan kirishni siz telefonda sinab ko'rishingiz kerak.

## Oxirgi bo'lim: profil belgilari (2026-11-14)

- **"Jaxa Barber · Navbat arqalı"** yozuvi olib tashlandi (3 tilda).
- Oxirgi bo'limda "Instagram" so'zi o'rniga **dumaloq belgilar** turibdi: Instagram, YouTube, Telegram va telefon.
  Bosilganda ustaning sahifasi ochiladi. Faqat usta kiritgan havolalar chiqadi. Kompyuterda belgilar sichqonchaga
  tortiladi, telefonda bosilganda qizil bo'ladi.
- **Havolalar Jaxaning Instagram'idan olindi:** YouTube — `youtube.com/@jaxangirabdimuratov`. Instagram bio'sining
  ochiq qismida Telegram havolasi yo'q. Shuning uchun Telegram belgisi hozircha chiqmaydi: Jaxa uni tahrirlashda
  qo'shadi ("Hammasi" → "Telegram (shaxsiy sahifa)"). Havola qanday yozilsa ham to'g'ri ko'rinishga keltiriladi.
- Bu havolalar Google uchun ham qo'shildi (haqiqiy sahifada, `sameAs`).
- Testlar: 38 ta, hammasi o'tdi. Vercel'ga hali **chiqarilmadi**, sizning ruxsatingiz kerak.

## Mashinka telefonda surganda silliq (2026-11-14)

Topshiriq: `promptlar/JAXABARBER-MASHINKA-SILLIQ-PROMPT.md`.

- **Barmoq endi mashinkani tortmaydi.** Surish paytida mashinka siljimaydi va burilmaydi. Telefon qiyaligi faqat
  sahifa tinch turganda, juda yumshoq ishlaydi; qo'lning mayda titrashi hisobga olinmaydi.
- **Prujina o'rniga silliq "yetib olish":** mashinka orqaga qaytmaydi. Tez surganda ham kadrlar bir tekis
  almashadi (soniyasiga ko'pi bilan ~90 kadr). Kompyuterda harakat avvalgidek qoldi.
- **Xira kadr yo'q:** telefon uchun alohida 560 px kadrlar to'plami qilindi (jami 1,1 MB). U to'liq oldindan
  tayyorlab qo'yiladi; xotirasi kam telefonda 48 tasi tayyorlanadi. Tiniq kadr hali tayyor bo'lmasa, xira nusxa
  o'rniga eng yaqin tiniq kadr ko'rsatiladi. Sinovda 1 soniyalik surishda xira kadr 0%.
- **O'lchash:** saytni manzil oxiriga `?fps=1` qo'shib oching, ekranning chap tomonida raqamlar chiqadi:
  - kadr/s — soniyasiga kadrlar;
  - tushgan — tushib qolgan kadrlar;
  - xira % — xira kadrlar ulushi;
  - tiniq — nechta tiniq kadr tayyor;
  - xotira — qancha xotira ishlatilyapti.
- **Solishtirish:** manzil oxiriga `?harakat=eski` qo'shilsa, eski harakat chiqadi. Ikkalasini birga ham
  qo'shsa bo'ladi: `?harakat=eski&fps=1`. Siz tanlagandan keyin eskisi olib tashlanadi.
- Brauzer paneli yashirin bo'lgani uchun haqiqiy kadr tezligini kompyuterda o'lchab bo'lmadi. Asosiy natijani
  sizning telefoningizdagi raqamlar ko'rsatadi.
- Testlar: 41 ta, hammasi o'tdi. Saytga hali **chiqarilmadi**.

## Dizayn tekshiruvi va tuzatishlar (2026-11-14)

Saytni yangi `sayt-dizayn-auditor` agenti tekshirdi. Topilgan hamma narsa tuzatildi:

- **Telefon yonboshga qo'yilganda:** endi u ham telefon deb hisoblanadi: yangi silliq harakat va telefon kadrlari
  ishlaydi. Sarlavha panel va bo'limlar ostidan boshlanadi, ism kichrayadi (844×390 da o'lchandi).
- **Tahrirlash sahifasi keshda qolmaydi:** endi uni kim ochsa ham, Jaxa saqlash bosgandan keyin tahrirlash paneli
  yo'qolmaydi.
- **Oxirgi sarlavha** ("Keyingi obrazingiz…") bosh qism tugashi bilan yo'qoladi va mashinka ustidan o'tmaydi.
- **Qizil halqa** endi har kadrda xiralashtirilmaydi, uning o'rniga yengil keng chiziq chiziladi. Telefonda yengilroq.
- **Bo'lim tugmachalari va logotip** endi 44 px, barmoq bilan bosish oson.
- **"30 000 sömdan" va "★ 4.9" yozuvlari** endi to'q fonda, mashinka ustida ham aniq o'qiladi.
- **Mayda sayqallar:**
  - qiyalik endi tebranishni to'xtovsiz ushlab turmaydi (batareya tejaladi);
  - iPhone'da 48 ta kadr tayyorlanadi, hammasi emas (xotira tejaladi);
  - kadrlar qayta yasalsa, telefonlarda darhol yangisi ko'rinadi;
  - kompyuterda surish yengillashdi;
  - eski kod va izohlar tozalandi.
- **Sizning qaroringiz kutilmoqda:** sharhlardagi "namuna" belgisi hali eski tilla rangda.
- Testlar: 43 ta, hammasi o'tdi. Saytga hali **chiqarilmadi**.

## Jaxa o'z rasmini qo'ya oladi (2026-11-14)

- **Tahrirlashda yangi bo'lim:** "Ustaning rasmi (dumaloq)". Katta dumaloqni (yoki "Hammasi" ichidagi shu bo'limni)
  bosing, keyin "📷 Rasm tanlash" ni bosib telefondan rasm tanlang. Rasmning o'rtasi dumaloq qilib kesiladi, 800 px
  gacha kichraytiriladi, joylashuv (GPS) ma'lumoti o'chiriladi. Keyin "Saqlash", so'ng "Chiqarish".
- Rasm ikkala joyda chiqadi: tepadagi kichik dumaloqda va "Usta haqida"dagi katta dumaloqda.
- Rasm alohida xizmatda emas, mavjud bepul omborda saqlanadi (bitta rasm taxminan 50–150 KB). Shuning uchun yangi
  hisob yoki ruxsat kerak bo'lmadi.
- Faqat haqiqiy rasm qabul qilinadi (WebP yoki JPEG, 600 KB gacha). Rasmni faqat tizimga kirgan usta yuklay oladi.
- Ishlar galereyasi keyinroq shu yo'l bilan qo'shiladi.
- Kompyuterdagi telefon rejimida sinaldi: rasm tanlash → yuklash → saqlash → ikkala dumaloqda chiqdi. Testlar: 44 ta,
  hammasi o'tdi. Saytga hali **chiqarilmadi**.

## Yangi dizayn: "Fade" (2026-12-10 .. 11)

- `/awwwards` skill bilan sayt qaytadan qurilmoqda. 3 konsepsiyadan siz **A. Fade** ni tanladingiz: sayt bitta fade
  soch turmagi kabi. Scroll qilinganda qizil "tig'" chizig'i nom ustidan o'tadi va orqasida nomni pastga qarab
  ingichkalashib boruvchi chiziqlarga kesib qoldiradi. Har bo'lim toza qizil kesim chizig'i bilan boshlanadi.
- Palitra o'sha (qora, qizil, oq), mashinka kadrlari o'sha. Kartalar va shaffof fonlar olib tashlandi: bo'limlar
  qora fonda, mashinka hero'da va oxirgi chaqiriqda ko'rinadi.
- Qo'shildi: sayt uslubidagi 404 sahifa, favicon, share rasmi (og.png), robots.txt, har til uchun alohida sarlavha,
  "asosiy qismga o'tish" havolasi, til almashganda yumshoq o'tish, xarita yuklanmasa manzil yozuvi.
- Sharhlar tarjima qilinmaydi (mijozning o'z so'zi): rus/qoraqalpoq sahifada "o'zbekcha" belgisi chiqadi.
- Matnlardagi uzun tire (—) olib tashlandi.
- 2026-12-11 tuzatishlar (mustaqil "hakam" tekshiruvidan keyin):
  - "Usta haqida"da rasm bo'lmasa ham rasm joyi turadi (katta "J" harfi + qizil kesim): yashirin editorda shu joyni
    bosib rasm qo'yasiz.
  - Yuqori panel endi to'liq qora: orqasidan matn ko'rinmaydi. Telefondagi bo'limlar qatori ham to'liq qora.
  - Telefondagi pastki "Yoziliş" tugmasi sahifadagi boshqa "Yoziliş" tugmasi ustiga tushsa, chetga chiqadi; sahifa
    oxiri tugma ostida qolmaydi.
  - Nom (h1) ekran o'qigichda endi 1 marta o'qiladi (oldin 9 marta).
  - Menyu havolalari ostidagi qizil chiziq, logoga sichqoncha borganda oq halqa.
- Tekshiruv (lokal, production build): 0 FAIL, axe xatolari 0, telefonda LCP ~1.1 s, CLS 0.001, 60 FPS.
- Hakam bahosi: 6.9 / 10 (Dizayn 7, Qulaylik 7, G'oya 7, Kontent 6). Bahoni eng ko'p tushirayotgan narsalar
  kod emas, kontent: namuna sharhlar, ish rasmlari va usta rasmi yo'q.
- Testlar: 45 ta, hammasi o'tdi.
- 2026-12-11: saytga chiqarildi (siz o'z kompyuteringizdan, editor bilan): https://jaxabarber.vercel.app, Vercel holati READY.
- 2026-12-11: sizga yoqmadi, sayt **eski versiyaga qaytarildi** (Vercel rollback, 2026-11-14 dagi deploy). Fade kodi
  branch'da qoldi; eski kod git'da `00a3f0c` commitida.
