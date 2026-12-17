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
- Testlar: 45 ta, hammasi o'tdi. Saytga **chiqarilmadi**, chiqarish uchun sizning ruxsatingiz kerak.

## 2.0-versiya, 0-bosqich: PlatoBooks uslubidagi 3 ta egiluvchan dizayn + 3D mashinka (2026-12-12)

- **Nima qayta qurildi:** Egasi bergan namuna (`https://platobooks.vercel.app/?fps=1`) asosida `v2-dizayn` branchida (`web/design-variants/`) **3 ta egiluvchan, jonli va rang kayfiyati bilan ajralib turuvchi dizayn varianti** yaratildi (eski V1 fayllariga tegilmadi):
  1. **Variant 1 — Mint & Pine Gallery:** yorug' mint-shisha fon (`#E4EFE9` + pastel nurli mesh), chuqur qarag'ay matn (`#0E2A20`), zumrad (`#0C7D53`), yorqin yashil belgi (`#2CE59B`) va havorang (`#7BC5F8`) — PlatoBooks uslubidagi kunduzgi toza galereya.
  2. **Variant 2 — Obsidian Glass & Ice:** tungi qora-grafit fon (`#090C12`), tutunli shisha kartalar (`#121824`), muzdek ko'k (`#67C6F8`) va bosiq shampan (`#DEC08F`) — tungi premium 3D studiya uslubi.
  3. **Variant 3 — Warm Sand & Espresso:** iliq qum-oq fon (`#F2ECE2`), shisha-oq kartalar (`#FFFDF9`), chuqur espresso matn (`#1B1613`), terakota (`#A8422C`) va zaytun-yashil (`#245944`) — quyoshli parfyumeriya va barbershop butik uslubi.
- **Orqa fondagi 3D mashinka (swipe / scroll bilan sochilib yig'iladi):** Three.js WebGL yordamida (lokal oflayn `web/design-variants/vendor/three.module.js`) Jaxa'ning qizil-tilla mashinkasi asosida **13 ta alohida mexanik qism** (tilla tishli pichoq, titan pichoq, vintlar, mis statorli motor, batareya, tilla tugma va korpus) qurildi. Sahifani pastga surganingiz sayin mashinka orqa fonda silliq aylanib **13 qismga sochiladi** (`0% -> 100%`) va sahifa oxirida yana **yig'ilib joyiga qaytadi** (`100% -> 0%`). `?fps=1` orqali jonli FPS va 3D holat ko'rsatkichi ishlaydi.
- **Egiluvchan katalog va tugmalar:** suzuvchi shisha pill-header, 4 til (`QQ` asosiy + `USTA HAQQÍNDA`, `UZ` 2026, `RU`, `EN`), `☰` chap menyu, telefon pastki barmoq paneli, ustalar kartasida xizmat tanlaganda jonli vaqt va narx yangilanishi, do'konda **3 qatlamli filtr** (izlash, saralash, `Tor / Qator` ko'rinishi, `Hit / Chegirma / Yangi` kolleksiyalari, `Faqat sotuvda borlari` o'tkazgichi, rangli sonli kategoriya tugmalari), sevimlilar yurakchasi, **2 ustunli 3D ko'rish oynasi** (`Oldi | Yoni | 360°` + 4 ta xususiyat katakchasi) va sirpanuvchi savat paneli.
- **Tekshiruv:** `node web/design-variants/verify.mjs` (**313 ta tekshiruv o'tdi**: 3 palitrada 45 ta WCAG AA kontrast juftligi >= 4.5:1, 28 ta maxsus harf canvas tekshiruvi, 13 qismli 3D mashinka `0% -> 100% -> 0%` sikli, mobil `390×844` va kompyuter `1440×900` skrinshotlari `variantlar/phase0/` da) va `.venv/Scripts/python.exe -m pytest -q` (**45 passed**).
- **Jonli ko'rish:** `http://127.0.0.1:8020/?fps=1` (variantlar `?v=1`, `?v=2`, `?v=3`). Supabase bepul tarifi uchun ruxsat olingan (egasi 3 variantdan birini tanlagach, 1-bosqichda ochiladi).
### 0-bosqich yakuni: Obsidian Ice tanlandi va alohida saqlandi (2026-12-12)

- **Tanlangan dizayn:** **Variant 2 — Obsidian Ice** (`#090C12` + tutunli shisha + `#67C6F8` muzdek ko'k + `#DEC08F` bosiq shampan).
- **Egasi ko'rsatgan 2 ta tuzatish bajarildi:**
  1. Bosh sarlavhadagi PlatoBooks'dan o'tgan qiya stiker-to'rtburchak (`bir jerde` fon bloki) olib tashlandi — o'rniga Jaxa Barber'ning o'ziga xos tekis ikki qatorli shampan-oq shrift kompozitsiyasi va yupqa gradient chiziq qo'yildi, 3D mashinka ham sarlavhadan toza pastga tushirildi.
  2. Ustalar kartochkalarida kvadrat monogrammalar o'rniga **dumaloq rasmli avalar (`96×96 px`, `border-radius: 50%`)** va markazlashtirilgan portret kartochkalar (`web/obsidian-ice-design/assets/masters/*.webp`) joriy qilindi.
- **Alohida saqlandi:** Toza, mustaqil Obsidian Ice dizayni **`web/obsidian-ice-design/`** papkasiga saqlandi (`DESIGN_HANDOFF.md` yo'riqnomasi bilan). Keyingi sessiyada skillar bilan ishlash uchun tayyor.


## Tozalangan 20 qatlamli mashinka videosi va 60 FPS scroll-background (`web/portlash/`, 2026-12-12)

- **Topilgan va o'rnatilgan skill (`/find-skills`):** `greensock/gsap-skills@gsap-scrolltrigger` (108.8K o'rnatish, rasmiy GSAP ScrollTrigger skilli global o'rnatildi: `C:\Users\AXMET\.agents\skills\gsap-scrolltrigger\SKILL.md`).
- **Eski videodagi 5 ta kamchilik bartaraf etildi:**
  1. 11.5–13.5-soniyada o'ngdan kirib kelgan **odam qo'li** olib tashlandi;
  2. 3.5–10-soniyada AI ikkita qilib chizib yuborgan **ustki qizil old korpus** bitta haqiqiy korpusga keltirildi;
  3. 13.5-soniyadagi **sakrash (jump-cut)** va detallarning erib o'zgarishi o'rniga teskari tartibda (ichki detallar oldin, tashqi qobiq keyin) silliq yig'ilish fizikasi qurildi;
  4. **Oq fon va pol soyasi** toza qora-obsidian fonga o'tkazildi, 20 ta detal alohida shaffof WebP qatlamga (`web/portlash/qatlamlar/1x` — jami ~319 KB, telefonlar uchun `05x`) kesib olindi (`tools/clipper_layers.py`);
  5. MP4 videoni `currentTime` bilan surishda yuzaga keladigan **qotish** oldindan GPU xotirasiga ochilgan `ImageBitmap` + `GSAP ScrollTrigger` (`scrub: 0.48`, scroll paytida 0 ta DOM layout o'qish, `backdrop-filter` siz) bilan hal qilindi.
- **Qayta yaratilgan videolar (`tools/render_portlash_video.py`, v3 — 90° tik boshlanish, ixcham masofa, yuqori tiniqlik va tartibli siljib-aylanish):**
  - `web/portlash/video/portlash-1080p.mp4` (`1920×1080`, 60 FPS, CRF 15, kompyuter 16:9);
  - `web/portlash/video/portlash-telefon.mp4` (`1080×1920`, 60 FPS, CRF 15, telefon 9:16);
  - Asosiy sahifada mashinka o'ng tomonda **90° tik holatda** va ixchamroq masofada (`s = 0.375..0.41`) turadi (matnga xalaqit bermaydi);
  - **v7 — 360° teskari bo'lmaydigan, sahifa bilan uyg'un 3 ta jonli 3D harakat usuli:** Yuqori panelga bir bosishda almashadigan 3 ta usul qo'shildi (mashinka hech qachon `180°` oyoq osmondan teskari bo'lib ketmaydi, `BaBylissPRO` yorlig'i doim o'ng holatda o'qiladi, kartochkalar chap-o'ng navbatlashib mashinkaga yo'l bo'shatadi, scroll tezligiga mos 3D inersiya va pichoq harakati ishlaydi):
    1. **`1 · S-Yo'lak Parallaks` (`usul1-syolak-1080p.mp4`)** — Kartochkalarga qarama-qarshi bo'sh yo'lakka S-shaklda suzib o'tish va `±34°` mayatnikli 3D parallaks;
    2. **`2 · Macro Kamera Fokus` (`usul2-macro-1080p.mp4`)** — 3D kinokamera yaqinlashuvi (`Tig' va prujina` -> `Mis motor va plata` -> `Batareya va CNC g'ilza` -> `To'liq yig'ilish`);
    3. **`3 · Vertikal Kaskad` (`usul3-vertikal-1080p.mp4`)** — Scroll yo'nalishi bilan `1:1` vertikal lift kabi pastga cho'zilib ochilish va pastda ketma-ket taxlanib yig'ilish;
  - Tiniqlik oshirildi: JPEG fon shovqini tozalandi, WebP `quality=97` + UnsharpMask, brauzerda har doim to'liq `1x` to'plam + `1.75x+` supersampling va `imageSmoothingQuality = "high"` yoqildi.
- **6 ta sahifaga belgilangan kadrlar va 3 ta variant (`web/portlash/index.html`):**
  - Sahifalar bo'yicha kadrlar: `01 yigilgan` (Hero) -> `02 ochilish` (Faktlar) -> `03 texnik` (Ustalar) -> `04 sochilgan + orbita` (Onlayn do'kon) -> `05 yigilish` (Qanday ishlaydi) -> `06 yakun` (Footer).
  - Yuqori panelda 3 ta ko'rinish varianti: **1 · Obsidian Ice**, **2 · Qora-Qizil Fade**, **3 · Toza Fon (UI siz)** + ichki **1080p / Telefon video pleyeri** va jonli **FPS** o'lchagich.
- **Tayyor promptlar:** `promptlar/CLIPPER-SCROLL-VIDEO-PROMPT.md` (tayanch kadrlar, AI video First-to-Last Frame + Negative Prompt va GSAP ScrollTrigger texnik prompti).
- **Mavjud V1 sayt butun:** V1 fayllariga tegilmadi, `.venv/Scripts/python.exe -m pytest -q` -> **45 passed**.


## Vertikal 360° ketma-ket ajraluvchi mashinka videosi va 60 FPS scroll-background (`web/portlash/`, 2026-12-13)

- **Yuklangan video (`gemini_generated_video.mp4`) tahrirlandi va qayta yig'ildi:**
  - **Faqat 2 ta bolt:** ustki qismdagi 4 ta boltdan 2 tasi butunlay olib tashlandi — faqat 1 ta chap va 1 ta o'ng oltin bolt qoldirildi (`tools/extract_vertikal_360_parts.py`).
  - **Ketma-ket chap/o'ng ochilish (`Stagger`):** markazda vertikal turgan mashinkaning avval ustki qizil korpusi chapga, keyin ostki qizil korpusi o'ngga, so'ng 2 ta ustki bolt, pastki oltin qopqoq va ichki detallar (ko'k batareya, metall kronshteyn, prujina) ketma-ketlikda ajraladi.
  - **To'liq 360° aylanish:** Nano Banana yordamida mos 180° orqa ko'rinish yaratildi va 8 ta burchak (`0°, 30°, 60°, 90°, 180°, 270°, 300°, 330°`) bo'yicha 3D chuqurlik (`Z-sorting` + perspektiva) bilan to'liq **360°** aylanish, so'ng teskari ketma-ketlikda qayta yig'ilish qo'shildi.
  - **O'rtacha masofa va qotmaslik (60 FPS):** `web/portlash/vertikal360/qatlamlar/` (73 ta shaffof WebP, jami ~708 KB / mobil ~260 KB) `createImageBitmap()` bilan GPU xotirasiga ochiladi va `GSAP ScrollTrigger` (`ease: "none"`, `scrub: 0.36` / mobil `0.22`, scroll vaqtida 0 ta DOM o'lchash) orqali ekran markazida o'rtacha masofada (`57%` desktop / `47%` telefon balandligi) qotmasdan ishlaydi.
- **Yaratilgan 60 FPS videolar (`tools/render_vertikal_360_video.py`):**
  - `web/portlash/video/vertikal-360-1080p.mp4` (`1920×1080`, 60 FPS, CRF 16);
  - `web/portlash/video/vertikal-360-telefon.mp4` (`1080×1920`, 60 FPS, CRF 16).
- **Promptlar saqlandi:** `promptlar/VERTIKAL-360-VIDEO-PROMPT.md`.
- **Tekshiruv:** `node --check web/portlash/portlash.js` OK, 73 ta `1x`/`05x` qatlam (qat'iy 2 ta bolt) tekshirildi, `.venv/Scripts/python -m pytest -q` -> **45 passed**. Saytga hali **chiqarilmadi**.


## Haqiqiy 3D (Three.js PBR) Vertikal 360° mashinka va 60 FPS videolar (`web/portlash/`, 2026-12-13)

- **2D qatlamlar o'rniga haqiqiy 3D WebGL PBR (`web/portlash/vertikal3d.js`):**
  - Egasi so'rovi bo'yicha 360° aylanish 2D kadr almashishidan **haqiqiy 3D geometriyaga (Three.js `MeshPhysicalMaterial` + PMREM studiya yoritilishi)** o'tkazildi.
  - Har bir detal haqiqiy 3D qattiq jism: olmos nakatkali ichi bo'sh qizil ustki va ostki yarim-korpuslar (ichki qovurg'alar va vint uyalari bilan), **qat'iy 2 ta 3D oltin bolt** (rezbali), 25 tishli oltin fade tig'i + orqa 2 ta kumush vinti, yon oltin richag, mis o'ramli motor, 3D SMD chipli yashil elektron plata, `18650` ko'k Li-ion batareya, `TubeGeometry` haqiqiy spiral prujina, metall kronshteyn va pastki oltin qopqoq.
  - `web/portlash/index.html` va `portlash.js` da `Vertikal 360°` rejimi haqiqiy 3D WebGL `<canvas id="clipper-canvas-3d">` orqali `GSAP ScrollTrigger` (`ease: "none"`, `scrub`) bilan 60 FPS silliq ishlaydi, masofa kompyuter va telefonda o'rtacha ushlanadi.
- **Yangi haqiqiy 3D 60 FPS videolar (`tools/render_vertikal_3d_video.py`, 12 s, 720 kadr, CRF 16):**
  - `web/portlash/video/vertikal-360-1080p.mp4` (`1920×1080`, 60 FPS, 3.44 MB);
  - `web/portlash/video/vertikal-360-telefon.mp4` (`1080×1920`, 60 FPS).
- **Tekshiruv:** `node --check vertikal3d.js & portlash.js` OK, 0°/90°/180°/270° 3D nazorat kadrlari va tayyor 1080p video kadrlar bo'yicha vizual tekshirildi, `.venv/Scripts/python -m pytest -q` -> **45 passed**. Saytga hali **chiqarilmadi**.


## Vertikal 360° Pro: Haqiqiy fotorealistik mashinka + Macro va Kaskad birlashmasi (`web/portlash/`, 2026-12-13)

- **Sintetik 3D maket olib tashlandi — 100% haqiqiy fotorealistik qatlamlar qaytarildi (`web/portlash/portlash.js`, `index.html`, `tools/render_vertikal_360_video.py`):**
  - Egasi talabi bo'yicha bugungi haqiqiy fotorealistik vertikal mashinka (faqat **2 ta ustki bolt**, ketma-ket chap/o'ng ochilish, to'liq **360°** oldi/orqa aylanish va teskari yig'ilish) ustiga kechagi **Macro** hamda **Kaskad** animatsiyasining eng kuchli jihatlari biriktirildi:
    1. **Macro fokus va tiniqlik:** `1.75x–2.25x` supersampled HD `1x` WebP (`imageSmoothingQuality = "high"`) + `catmull` egri chizig'i bo'ylab `+14%` yumshoq Macro fokus yaqinlashishi va kamera pan harakati (o'rtacha masofa saqlangan).
    2. **Kaskad chiziqlari va gologramma:** 2 ta 3D gologramma halqa (muzdek ko'k `#67C6F8` va qizil `#E5243B` — orqa/oldi chuqurlik bo'linishi bilan), vertikal markaziy lazer o'qi, 3 ta oquvchi qizil quvvat impulsi hamda har bir ajralgan detalni shassi uyasiga bog'lovchi shtrixli CAD chiziqlari va qizil anker nuqtalari.
    3. **Fleksibillik (egiluvchan 3D inersiya):** scroll tezligiga mos 3D aerodinamik og'ish (`velBankY`, `velBankZ`), elastik kaskad cho'zilishi (`velStretch`) va detallarning jonli `breathZ` nafas olishi.
- **Yangilangan 60 FPS Pro videolar (12 s, 720 kadr, CRF 15):**
  - `web/portlash/video/vertikal-360-1080p.mp4` (`1920×1080`, 60 FPS);
  - `web/portlash/video/vertikal-360-telefon.mp4` (`1080×1920`, 60 FPS).
- **Birlashtirilgan Master Prompt saqlandi:** `promptlar/VERTIKAL-360-MACRO-KASKAD-PROMPT.md`.
- **Tekshiruv:** `node --check web/portlash/portlash.js` OK, `.venv/Scripts/python -m pytest -q` -> **45 passed**. Saytga hali **chiqarilmadi**.


## Macro (Vertikal — yon tarafga sochilish) yangilandi (`web/portlash/`, 2026-12-13)

- **Faqat `Macro` rejimi ustida ishlandi (`web/portlash/holatlar.json`, `portlash.js`, `index.html`, `tools/render_portlash_video.py`):**
  - Mashinka endi **qat'iy 90° vertikal holatda** ekran markazida turadi (`rz = 90°`, yonboshga qiyshaymaydi).
  - Barcha **20 ta haqiqiy fotorealistik detal** 5 bosqichli ketma-ket tartibda faqat **chap va o'ng yon taraflarga** (ustma-ust tushmasdan, kadr chetidan chiqmasdan) sochiladi, so'ng teskari tartibda (avval ichki detallar, keyin qobiqlar, oxirida tig', richag va vintlar) qayta yig'iladi.
  - Macro kamera fokus-yaqinlashishi (`s: 0.43 -> 0.50 -> 0.48 -> 0.43`), 3D gologramma halqalari, vertikal lazer o'qi, qizil quvvat impulslari, shtrixli CAD bog'lovchi chiziqlari va scroll tezligiga mos 3D inersiya to'liq saqlandi va `Macro (Vertikal)` asosiy rejim etib belgilandi.
- **Yangilangan 60 FPS Macro videolar (`1920×1080` va `1080×1920`, CRF 15):**
  - `web/portlash/video/usul2-macro-1080p.mp4`
  - `web/portlash/video/usul2-macro-telefon.mp4`
- **Tekshiruv:** 6 ta nazorat kadri (`macro_01..06`) vizual tekshirildi, `node --check` OK, `.venv/Scripts/python -m pytest -q` -> **45 passed**. Saytga hali **chiqarilmadi**.

- **Yig'ilish ko'rinishi tuzatildi (`v12`, 2026-12-13):** `macro` rejimida ichki detallar (`motor`, `plata`, `batareya`, `shassi`, `pichoq`, `karetka`, `prujina`) yig'ilish paytida bo'sh joyda yo'qolib ketmasdan, markazda to'liq ko'rinib yig'iladigan va ustidan qizil `korpus` + `gilza` yopilgandagina ichkarida qoladigan qilindi; vintlar va shaybalar ham o'z joyiga to'liq qotgunicha ko'rinib turadi. `usul2-macro-1080p.mp4` va `usul2-macro-telefon.mp4` qayta render qilindi.

- **Loyiha papkasiga saqlandi (2026-12-13):** egasi tasdiqlagan **Macro (Vertikal — yon tarafga sochilish, v12)** animatsiyasining to'liq paketi (1080p + telefon 60 FPS videolari, 20 ta `1x`/`05x` WebP qatlam, `holatlar.json`, `portlash.js`, `portlash.css`, `gsap`/`ScrollTrigger` va `README.md`) `ustalar/jaxabarber/macro-vertikal/` papkasiga saqlandi. Asosiy saytga egasi ruxsat bergandan keyin joylashtiriladi.


## Obsidian Ice 2.0 + 2-bo'limdan boshlanuvchi Macro (Vertikal) + Yangi bo'limlar va Tier-1 CRO (2026-12-13)

- **1. Eski Fade dizayni o'chirildi (Option A):** `DESIGN.md`, `templates/`, `static/`, `dist/jaxabarber/`, `ustalar/jaxabarber/kadrlar/`, eski Higgsfield video va qoralama PNGlar, `tools/video_to_frames.py`, `tools/render_clipper_frames.py`, `tests/test_motion.py` batamom o'chirildi. `web/obsidian-ice-design/`, `ustalar/jaxabarber/macro-vertikal/`, `ustalar/jaxabarber/data.json`, `alifbo.py` va Python backend fayllari saqlab qolindi.
- **2. Obsidian Ice + 2-bo'limdan boshlanuvchi Macro (Vertikal, v12) 60 FPS animatsiyasi:**
  - Eski sintetik Three.js 3D mashinka (`js/clipper3d.js`, `vendor/three.*`, `assets/clipper/`) olib tashlandi.
  - O'rniga 20 qatlamli fotorealistik **Macro (Vertikal, v12)** (`js/macro-clipper.js` + `assets/macro-clipper/` + lokal GSAP ScrollTrigger) ulandi.
  - **Hero (`#hero`) toza qoldi:** 1-ekranda (`scrollY = 0`) mashinka kanvasi `opacity: 0` va 0% chizish sarfi bilan mutlaqo yashirin; 2-bo'lim (`#why-us`) boshlanishidan silliq chiqib, chap/o'ngga ketma-ket sochiladi va yig'ilishi to'liq ko'ringan holda yakunlanadi.
- **3. Tier-1 E-Commerce CRO modullari (faqat tasdiqlangan 6 ta modul):**
  - Tayyor parvarish toplamlari (`-15%`, 1 bosishda savatga qo'shish);
  - Savat ichida `200 000 so'm` bepul yetkazib berish progress bari + **Salondan olish / Nukus yetkazib berish** tanlovi;
  - **Shoppable galereya** (har bir ish kartasida va Lightbox'da ishlatilgan kosmetikani 1 bosishda savatga qo'shish);
  - **Smart Telegram checkout** (buyurtma matnini buferga nusxalab `@salon_jaziliw_bot`ni ochadi);
  - 1 qatorli **Tez soch/soqol tanlash** filtri (`Qalin / Yupqa / Quruq / Soqol`);
  - Kartochkada inline `− / +` soni boshqaruvi va jonli **Toast** xabarnomasi.
- **4. Yangi bo'limlar va Interaktiv Usta Profili:**
  - **«Nima uchun biz?» (`#why-us`, 2-bo'lim):** 6 ta aniq afzallik kartochkasi (resepshn ichimliklarisiz) + 4 ta ko'rsatkich.
  - **«Bizning ishlar» (`#works`, 4-bo'lim):** 6 ta Obsidian studiya namuna surati (`640×800 WebP`, `ÚLGI` belgisi bilan), uslub va usta bo'yicha filtrlar hamda **Lightbox** (`Esc / ← / →`).
  - **Usta Profili Modali (`#master-modal`):** har bir ustani bosganda katta portret, tajriba, reyting, ish grafigi, mutaxassisliklar, interaktiv narxlar, **ustaning o'z ishlari suratlari** (bosilganda Lightbox ochiladi) va Telegram yozilish tugmasi chiqadi.
- **5. Saytni tartibga keltirish va Skillar:**
  - Global o'rnatilgan skillar: `copywriting`, `cro` (avval o'rnatilgan `gsap-scrolltrigger`, `ui-ux-pro-max`, `web-design-guidelines` bilan birga).
  - Eski Mint / Warm Sand qoldiqlari (`data/tokens.js`), barcha 15 ta `backdrop-filter: blur()` qoidasi va `"Faza 0/2"` yozuvlari olib tashlandi; favikon Obsidian Ice SVG'ga almashtirildi; 4 til (`QQ`, `UZ 2026`, `RU`, `EN`) imlosi tuzatildi (`USTA HAQQÍNDA`).
  - Master Promptlar `promptlar/OBSIDIAN-ICE-MASTER-PROMPTS.md` ga saqlandi.
- **Tekshiruv:** Playwright E2E + vizual tekshiruv (Desktop `1440×900` va Mobile `390×844`): 0 ta gorizontal toshish, 0 ta singan rasm, 0 ta JS xato, Hero'da `canvasOpacity === 0`, 2-bo'limdan `opacity === 1`, barcha modallar, filtrlar, savat va 4 til 100% ishladi. `tests/test_alifbo.py` 7/7 o'tdi (eski `test_editor.py` Option A da o'chirilgan V1 `templates/usta.html`ga bog'langani sababli kutilganidek o'tmadi). Vercel'ga hali **chiqarilmadi**.


## Obsidian Ice 2.1 — 15 ta vizual vazifa, 3D Kreslo, 3D Mahsulotlar (oldi-orqasi), Kabinet va Mobile UX (2026-12-13)

- **1-rasm (Hero + 3D Barber Kreslo):** Asosiy sahifa 2 ustunga ajratildi (chapda yozuv, izlash va tugmalar; o'ngda **Three.js PBR 3D kreslo** — o'zi sekin aylanib turadi, sichqoncha va barmoq bilan 360° aylantirib ko'rish mumkin, `js/chair-3d.js`).
- **2-rasm (Ixcham Menyu):** Chap menyu ixchamlashtirildi (`286px`), har bir bo'limga aniq SVG ikonlar, Kabinet havolasi, ixcham til tugmalari, `Áste animaciya` o'tkazgichi va pastda salon manzili/vaqti tartibga keltirildi.
- **3-rasm (Header: Til dropdown + Kabinet):** 4 ta uzun til tugmasi o'rniga bosilganda pastga ochilib-yig'iladigan **Til dropdown** qo'yildi; o'ng tarafga **Kabinet (Kirish / Registratsiya / Profil)** modali va `localStorage` sessiya qo'shildi.
- **4-rasm («Nima uchun biz?»):** Katta kartochkalar ixcham gorizontal katalog ko'rinishiga keltirildi, ko'rsatkichlar bitta ixcham qatorga yig'ildi.
- **5-rasm (Ustalar kartochkalari):** Ortiqcha matn va narxlar olib tashlandi — faqat **kattaroq dumaloq rasm (`120–136px`)**, ism, reyting va **«Profil · Tanısıw» + «Jazılıw»** tugmalari qoldirildi.
- **6-rasm (Usta Profili modali):** Yuqori profil qismi, aniq **Ish vaqti (`Hár kúni · 09:00–21:00`)**, interaktiv xizmatlar katalogi, ishlar galereyasi va pastki tanlangan xizmat + Telegram tugmasi tartibli joylashtirildi.
- **7–8-rasm («Bizning ishlar»):** Telefonga mos kichikroq rasmlar (`2–3 ustun` mobile, `6 ustun` desktop), pastki izoh bloki butunlay olib tashlandi — faqat rasm yuqorisida **ustaning ismi** qoldi (bosilganda Lightbox ochiladi).
- **9-rasm (Tayın toplamlar):** Katalogda ixcham ko'rinish (mini rasmlar, nomi, `-15%`, narx); bosilganda **Toplam modali** (`#bundle-modal`) ochilib to'liq tarkibi, **Savatga qo'shish** va **Buyurtma berish** tugmalari chiqadi.
- **10–11-rasm (Do'kon filtri):** `Tez tańlaw` qatori butunlay olib tashlandi; telefonga qulay qidiruv + 1 qatorli kategoriya chiplari + yig'ilib-ochiladigan **«Filtr»** paneli yaratildi.
- **12–13-rasm (Mahsulot kartochkalari va Haqiqiy 3D Oldi-Orqasi):** Katalog kartochkasida faqat rasm, `3D` belgisi, **nomi va narxi** qoldirildi. Bosilganda **Three.js 3D ko'rish modali (`js/product-3d.js`)** ochilib, har bir mahsulotning (shampun, parfyum, pomada, soqol eliksiri) **oldi (`Aldı`), orqasi (`Arqası` — tarkib, foydalanish va shtrix-kod) va `360°`** tomonlarini aylantirib ko'rish mumkin.
- **14–15-rasm (Yetkazib berish va Footer):** Yozuvlar kichraytirildi, harakatlanuvchi nurli chiziqli kreativ 3-bosqichli timeline qilindi; Footer sayt qoidasi bo'yicha 4 ustunli tuzilmaga o'tkazilib, katta `JaxaBarber` yozuvi ixchamlashtirildi.
- **3 rangli palitra va animatsiyalar:** Butun sayt qat'iy 3 ta uyg'un rangga (Obsidian `#080B10` / `#101621`, Muzdek ko'k `#67C6F8`, Shampan `#DEC08F`) keltirildi; kartochka va tugmalarga hover animatsiyasi hamda sichqoncha harakatiga ergashuvchi yengil nurli effekt (`#cursor-glow` + `.glow-card`) qo'shildi.
- **Tekshiruv:** Playwright Desktop (`1440×900`) va Mobile (`390×844`): 0 ta gorizontal toshish (`OVERFLOW=False`), 0 ta JS xato, 3D kreslo va 3D mahsulot oldi-orqasi vizual tasdiqlandi. Vercel'ga hali **chiqarilmadi**.

## Obsidian Ice 2.2 — Fotorealistik Muallaq 3D Kreslo, Kreativ Hero, Keng «Nima uchun biz?» va Vercel Production Deploy (2026-12-13)

- **1-rasm («Nima uchun biz?»):** Matnlar qisqartirildi, zich 3 ustunli qatorlar o'rniga desktopda qizil mashinkani markazda ochiq qoldiradigan **2 yon qanotli keng joylashuv** (`why-grid`) va pastda tiniq o'qiluvchi ko'rsatkichlar paneli (`highlights-bar`) qilindi.
- **2-rasm (Menyu):** `Áste animaciya` o'tkazgichi chap menyudan butunlay olib tashlandi.
- **3-rasm (Savat matni):** `@salon_jaziliw_bot` yozuvi barcha 4 til va havolalardan olib tashlandi (toza Telegram xabari qoldirildi).
- **4-rasm (Fotorealistik Muallaq 3D Kreslo, `js/chair-3d.js`):** Ramka/quti va `"360° · Aylantırıp kóriń"` yozuvi olib tashlandi — kreslo ochiq fazoda muallaq turadi. Haqiqiy 3D vertex-displaced Chesterfield zumrad-yashil charm, yuqori kontrastli studio PMREM oyna-xrom akslari va cho'tkalangan tilla gidravlik asos yaratildi.
- **5-rasm (Kreativ Hero):** Barber chiziqli `NÓKIS · BARBER ATELIER` belgisi, ixcham kuchli sarlavha (`Qayshı. Anıqlıq. Taza stil.` / `Qayçi. Aniqlik. Toza uslub.`), va pastda `★ 4.9 · 10+ jıl · 09:00–21:00` qatori qo'yildi.
- **Kichik detal ranglari & Mishka effekti:** Kichik ikonlar, chegirma (`-15%`, `-12%`) va holat belgilariga zumrad-yashil (`#2DD47E`), barber-qizil (`#E84855`) va iliq amber (`#F5A642`) urg'ulari berildi; mishka siljigandagi nurli harakat animatsiyasi (`#cursor-glow`, `initPointerGlow`) butunlay olib tashlandi.
- **Vercel Production Deploy (egasi ruxsati bilan):** `web/obsidian-ice-design/` loyihasi **`jaxabarber`** Vercel proyektiga production sifatida chiqarildi (`dpl_BCgioMu1qkdhAhqBHcDYZvGEcg8f`, status: `READY`).

## 2026-12-14 — Obsidian Ice saytga chiqdi (Claude Code)
- `web/obsidian-ice-design/` qayta deploy qilindi va **jaxabarber.vercel.app** shu versiyaga o'tkazildi (`vercel promote`, `dpl_9a7qNk2z56zN1cRi4zpJw7nPRLMd`). Oldingi deploy tayyor bo'lgan, lekin asosiy manzil hali 14-noyabrdagi eski saytni ko'rsatayotgan edi.
- Tekshirildi: sahifa, CSS, JS, rasmlar va macro-clipper fayllari 200 bilan ochilyapti.
- Eslatma: yangi sayt statik — eski yashirin muharrir (tahrir) endi jonli saytda yo'q.
- Tekshiruv (2026-12-14): kompyuterda xato yo'q, barcha 70 fayl ochiladi. Telefonda (360-400 px) tepadagi panel ekrandan chiqib, "Kabinet" tugmasi qirqilardi -> kichik ekranda "JaxaBarber" so'zi yashirildi (logo qoladi). Egasi A variantni tanladi; GitHub orqali saytga chiqdi (`dpl_C7ZKHUHMmfBcdLdbjD8QFnV2U7NT`), 360 px da tekshirildi.
- Vercel'da sayt papkasi (Root Directory) allaqachon `web/obsidian-ice-design` ekan: endi `v2-dizayn` ga push qilinsa sayt o'zi yangilanadi va asosiy manzil o'zi o'tadi.

## 2026-12-14 — 3D kreslo: realistikroq + aylanish (A variant)
- Yorug'lik: haqiqiy 3D studiya (qorong'i xona + yorqin softbokslar) aks sifatida; xrom endi haqiqiy oyna kabi aks ettiradi.
- Haqiqiy yumshoq soya: kreslo o'ziga va polga soya tushiradi. Teri: 512 px, mayin donador tekstura, rang dog'lari; plastik yaltiroqlik kamaytirildi. Rang ACES o'rniga Neutral (yashil sarg'aymaydi).
- Aylanish: doim sekin aylanadi, barmoq bilan erkin buriladi, qo'yib yuborilganda sekin aylanishga silliq qaytadi; taymer kutmaydi, to'xtab qolmaydi. Telefonda piksel 1.5x (tezlik uchun).
- Egasi so'rovi bilan: pastga/tepaga tortilganda kreslo egiladi va qo'yib yuborilganda joyiga qaytadi. Shuning uchun kreslo ustidan sahifa aylantirilmaydi (touch-action: none) - sahifa kreslodan tashqaridan suriladi.
- Lokal tekshirildi (390 px, 61 fps kompyuterda), egasining "ha"si bilan GitHub orqali saytga chiqarildi.

## 2026-12-14 — Ishga tushirishgacha bosqichlar va promptlar yozildi
- Mijoz loyihani tasdiqladi. Ish tartibi: `promptlar/JAXABARBER-BOSQICHLAR.md` (jadval: bosqich, maqsad, sizdan nima kerak, tayyorlik belgisi).
- Har bosqich uchun tayyor prompt: `promptlar/bosqichlar/00-...` dan `10-...` gacha (11 ta). Har biri alohida sessiyaga beriladi.
- O'zgarishlar: 1-bosqich ikkiga bo'lindi (server / sayt serverga ulanadi); admin panel 7-bosqichga ko'chdi (xodimlar bot orqali kiradi);
  4–5 bot papkasida; 9 — Livops va domen; 10 — Click/Payme (keyin).
- Faqat hujjat. Kod yozilmadi, saytga hech narsa chiqmadi, hech narsa sotib olinmadi.

## 2026-12-14 — Versiya raqamlari (0.1.0)
- Saytga versiya raqamlari kiritildi: **katta o'zgarish . yangi imkoniyat . kichik tuzatish** (masalan 0.5.1).
- 0.x.x = loyiha hali qurilmoqda. Hozirgi jonli sayt = **0.1.0** (`VERSION` fayli, git belgisi `v0.1.0`).
- Har bosqich o'z raqamini oladi: 0 → 0.2.0 … 8 → 0.8.0, Livops'da haqiqiy mijozlar uchun ochilish → **1.0.0**,
  Click/Payme → 1.1.0. Bot bosqichlari (4, 5) sayt versiyasini o'zgartirmaydi. Jadval: `promptlar/JAXABARBER-BOSQICHLAR.md`.
- Bundan keyin har bo'lim sarlavhasida versiya yoziladi. Saytning o'zida hech narsa o'zgarmadi.

## 2026-12-14 — 0.1.1 — Tekshiruv (jury) xatolari tuzatildi
Mustaqil tekshiruv saytga 5.8 ball qo'ydi (`.jury/jaxabarber.vercel.app/scorecard.md`). Tuzatildi:
- Telefonda mashinka animatsiyasi yengillashdi: kamroq piksel chiziladi, tinch turganda kamroq ishlaydi.
- Shriftlar saytning o'zidan (woff2): 1,4 MB o'rniga 288 KB, Google'ga so'rov yo'q.
- Tepa va pastki menyu to'liq to'q; matn menyuga yetmasdan so'nadi.
- Qizil yorliqlar to'qroq (#C42F3C): oq yozuv aniq o'qiladi.
- Sarlavhalar orqasida yumshoq soya — mashinka endi sarlavhani yopmaydi (egasi A variantni tanladi).
- O'z 404 sahifamiz; ulashish kartochkasi (og rasm), Google uchun robots.txt, sitemap, JSON-LD.
- Ranglar: egasi hozirgisini qoldirdi (ko'k + shampan tugmalar).
- Qolgan: namuna ma'lumotlar o'rniga Jaxaning haqiqiy ma'lumotlari (8-bosqich).


## 2026-12-14 — 0.2.0 — 0-bosqich: tayyorgarlik
- Git: `v2-dizayn` qoladi (push = saytga chiqadi); `master`ga faqat ishga tushirishda (9-bosqich) qo'shiladi.
- Eski Python fayllar (eski Fade sayt tahrirlovchisi: `build.py`, `content.py`, `auth.py`, `sayt_app.py`, `preview.py`,
  `tools/parol.py`, `i18n/`, eski `data.json` va `og.png`, ularning testlari) o'chirildi (egasining tanlovi). Git tarixida
  qoladi. `alifbo.py` qoldi (8-bosqichda kerak). Mashinka animatsiyasi arxivi (`ustalar/jaxabarber/macro-vertikal/`,
  `video/`) va render skriptlari qoldi: ular eski tahrirlovchi emas.
- `CLAUDE.md` qisqardi (60 qator); eski Fade yozuvlari `docs/HISTORY-FADE.md` ga ko'chdi. `README.md` yangilandi.
- Saytga 18 ta avtomatik test (telefon 360/390/412 va kompyuter 1440): yuklanish xatosiz, gorizontal siljish yo'q,
  til almashishi, savat, usta oynasi va galereya, 3D kechikib yuklanishi, parol saqlanmasligi. Chromium yuklanmadi:
  testlar kompyuterdagi Edge'da ishlaydi. 17 yashil + 1 "ma'lum kamchilik" (pastda).
- 3D kreslo endi sahifa yuklangandan keyin, tovar 3D ko'rinishi esa birinchi ochilganda yuklanadi. Telefon 390 px,
  sekin protsessor (4×) va "Fast 3G" (3 o'lchov o'rtachasi):
  - birinchi ko'rinish (FCP): **4,18 s → 3,69 s**;
  - sahifa to'liq yuklanishi: **15,5 s → 9,1 s**;
  - yuklanishgacha skriptlar: **1008 KB → 283 KB**.
- Soxta kabinet: egasi **B** variantni tanladi. Kabinet tugmasi qoladi, bosilsa "Jaqında: Telegram arqalı kiriw"
  (4 tilda) va Telegram'ga yozilish tugmasi. Kirish/ro'yxat formalari yo'q, parollar saqlanmaydi; eski saqlangan
  akkauntlar har ochilishda o'chiriladi. Buyurtma matnida "Klient:" qatori yo'q.
- Ma'lum kamchilik: 20 ta tugma 44 px dan kichik (tepadagi ikonkalar, oyna yopish ×, savatdagi − / +, yorliqlar).
  Kattalashtirish ko'rinishni o'zgartiradi, shuning uchun avval variantlar ko'rsatiladi (0.2.1 tuzatish).
- Hali saytga chiqarilmadi (push yo'q).

## 2026-12-14 — 0.2.1 — Narx, "Sebetke qosıldı" xabari va kichik tugmalar
Egasi telefonda topdi va variantlardan tanladi:
- Narx (A): chegirmali tovarda eski (chizilgan) narx endi yangi narx tagida turadi, kartadan chiqib ketmaydi
  (360/390/412 px da 3 ta kartada chiqib ketardi).
- Xabar (B): "Sebetke qosıldı" endi ekran tepasida, menyu tagida chiqadi; savatdagi "Jámi summa" va
  "Telegram arqalı jiberiw" tugmasini yopmaydi.
- Tugmalar (B): ko'rinish o'zgarmadi, lekin barmoq tegadigan joy hamma kichik tugmada kamida 44 px
  (tepadagi ikonkalar, ×, savatdagi − / +, yetkazish tanlovi, 3D yorliqlari).
- Testlar: 22 ta, hammasi yashil (narx kartada qoladi, xabar savat summasini yopmaydi, 44 px — yangi tekshiruvlar).
- Hali saytga chiqarilmadi (push yo'q).

## 2026-12-14 — 0.2.2 — Xabar ochiq savat ustida qolmaydi
- Egasi topdi: tepadagi "Sebetke qosıldı" xabari ochiq savatning ustiga chiqib qolardi.
- Endi savat ochilishi bilan xabar yopiladi (tovar savatda ko'rinib turibdi). Savat yopiq paytda xabar hozirgidek tepada.
- Testlar: 22 ta, hammasi yashil. Hali saytga chiqarilmadi.

## 2026-12-14 — 0.3.0 — 1-bosqich: server asosi (baza + API)
- **Baza Livops'da (Toshkent), Supabase emas** (egasining qarori: "keyin ortiqcha ish bo'lmasin"). Livops'da
  `jaxabarber` to'plami, Postgres 16, 1 GB — **9 000 so'm/oy** (egasining "ha"si). Supabase loyihasi ochilmadi.
- Bazada **23 jadval**: ustalar, xizmatlar, ish rasmlari, tovarlar, to'plamlar, kurslar, arizalar, buyurtmalar,
  to'lovlar, mijozlar, sevimlilar, manzillar, sharhlar, ko'rishlar, sozlamalar, o'zgarishlar tarixi va h.k.
  Click/Payme uchun joy hozirdan bor: `payments` jadvali, buyurtmada to'lov turi va holati, tovarda **MXIK kodi**
  (17 raqam, bazaning o'zi tekshiradi).
- Saytdagi hamma ma'lumot bazaga ko'chdi: **3 usta, 6 ish, 6 tovar, 3 to'plam, 3 kurs**, "namuna" belgilari bilan.
  Livops bazasidagi matnlar saytdagi bilan **harfma-harf bir xil** (7 ta tekshiruv mos keldi). Telefon, xarita, Instagram,
  yetkazish narxi bo'sh qoldi (siz bermagansiz).
- Server (API, `server/` papkasi): `/api/health` (baza ishlayaptimi) va `/api/catalog` (saytdagi `catalog.js` bilan
  bir xil shakldagi katalog, 4 tilda). To'plam narxi bazada saqlanmaydi, har safar hisoblanadi (1 000 so'mga pastga
  yaxlitlanadi: 178 500 → 178 000, saytdagidek).
- **Sayt o'zgarmadi** — hali eski `catalog.js` dan o'qiydi (2-bosqichda API'ga ulanadi). Saytga push qilinmadi.
- Baza testlari GitHub'da ishlaydi (kompyuterda Docker yo'q): `test-01-server` tarmog'i, saytga chiqmaydi.
- Testlar: kompyuterda 32 yashil (+ 11 baza testi faqat GitHub'da), GitHub'da server testlari 21/21 yashil.
- Xavfsizlik tekshiruvi (security-review): jiddiy topilma yo'q. `.env` git'ga tushmaydi.
- **AI yordamchi uchun "faqat o'qiydigan" foydalanuvchi:** kodda tayyor va GitHub'da test bilan isbotlangan (mijozlar
  ismi/telefoni ko'rinmaydi). Livops'da bizning foydalanuvchimiz rol yarata olmaydi, shuning uchun u **AI boshlanganda**
  Livops'ning "read-only login" i orqali ochiladi (egasining tanlovi).
- Hali qilinmagan: API'ni Livops'da ishga tushirish va sayt `/api` ga ulanishi — 2-bosqich (server uchun yana
  ~29 000 so'm/oy, o'shanda alohida so'raladi).

## 2026-12-14 — 0.4.0 (kod qismi, hali chiqarilmadi) — 2-bosqich: sayt serverdan o'qiydi
- **Sayt endi ma'lumotni serverdan oladi** (`/api/catalog`). Server javob bermasa: shu brauzerda oxirgi saqlangan
  nusxa; u ham bo'lmasa — sayt bilan birga keladigan zaxira fayl (`data/catalog.snapshot.json`). Sayt bo'sh qolmaydi.
- **Ko'rinish o'zgarmadi:** 360/390/412 px, qoraqalpoqcha va o'zbekcha, hero/ustalar/ishlar/do'kon/kurslar
  eski sayt bilan piksel-piksel bir xil chiqdi.
- **Himoya:**
  - Bazadan kelgan har bir havola va rasm manzili tekshiriladi: `javascript:`, begona sayt va shunga o'xshash
    xavfli manzillar tashlab yuboriladi. Bu tekshiruv serverda ham, saytda ham bor.
  - Bazadagi matn sahifaga faqat oddiy matn bo'lib tushadi: tovar nomiga yozilgan "skript" ishlamaydi (test bilan).
  - Begona skriptni taqiqlovchi qoidalar (CSP) va boshqa himoya sarlavhalari Vercel'da ham, serverda ham bir xil.
- **Keyingi bosqichlar uchun:** server bitta odamdan keladigan so'rovlar sonini cheklay oladi (buyurtma formasi uchun).
  IP manzil bazaga ochiq holda yozilmaydi.
- **Testlar:** kompyuterda 69 ta yashil (+ 15 ta baza testi faqat GitHub'da ishlaydi). Yangi testlar: havola
  tekshiruvi (24), himoya sarlavhalari, 3 xil manba, buzg'unchi matn, sahifaga tekshiruvsiz ma'lumot tushmasligi.
- **Hali qilinmagan:** API serverini Livops'da ochish (~29 000 so'm/oy). Egasi bilan kelishuv: **16-dekabrda**,
  Pro tarifning 300 krediti tushgandan keyin. Undan keyin: sayt `/api` ga ulanadi (Vercel orqali yoki butun sayt
  Livops'ga — o'shanda tanlanadi), push (sizning "ha"ingiz bilan), jonli saytda tekshiruv. Shundan keyin 0.4.0 belgisi.

## 2026-12-15 — 0.5.0 — 3-bosqich: do'kon va buyurtmalar

- **Server:** buyurtma (`POST /api/orders`), buyurtmani ko'rish (`GET /api/orders/JB-…?t=…`), kursga ariza
  (`POST /api/course-applications`), `GET /api/site-config`. Narxni faqat server hisoblaydi; qoldiq bitta
  amalda kamayadi; ikki marta bosish = bitta buyurtma; 10 daqiqada 5 ta buyurtma / 3 ta ariza chegarasi.
  Bazaga 0004 qo'shildi (`notify_outbox` — botga yuboriladigan xabarlar navbati, ichida ism/telefon yo'q).
- **Sayt:** savat sahifa yangilanganda saqlanadi; "Rasmiylaştiriş" pastdan chiqadigan oynani ochadi (siz
  tanlagan B varianti): ism, telefon, olib ketish / "Yetkazib beriş", manzil, izoh, rozilik; keyin "Rahmat" va
  buyurtma raqami. Kurs oynasidagi tugma endi "Yoziliş" (ism + telefon), kurs savatga tushmaydi.
  Eski "Telegram orqali yuboriş" olib tashlandi (sizning "ha"ingiz bilan).
- **Sizning qarorlaringiz:** sinov yozuvi kerak emas; yetkazish narxi va oferta ma'lumotlari admin panelda
  (7-bosqich) kiritiladi — hozircha "narxi kelişiladi" / `[...]`; buyurtma va arizalar alohida **sotuv botiga**
  boradi (5–6-bosqichlar shunga qayta rejalanadi), navbat boti faqat ustaga yozilish uchun.
- **Bepul yetkaziş — har mijozga bir marta** (sizning qaroringiz): 200 000 dan oshgan birinchi yetkazishli
  buyurtma bepul; shu telefon raqamidan keyingisi pullik (bekor qilingan buyurtma hisobga olinmaydi). Sayt
  oldindan "birinçi buyurtmaga bepul" deydi, aniq narxni server "Rahmat" oynasida ko'rsatadi. Savatdagi yozuv
  ham shunga mos: "Birinçi buyurtmaga bepul yetkaziş!".
- Ko'rish: `web/obsidian-ice-design/screenshots/bosqich-03/B-tayyor-*.png`.
- Testlar: kompyuterda 145 ta yashil; bazali testlar GitHub'da (`test-orders`) yashil. Saytga push qilinmadi.
- **Oferta va maxfiylik:** `oferta.html`, `maxfiylik.html` (4 tilda, LOYIHA matn). Biznes nomi, shakli, STIR,
  manzil, telefon — `[...]` (sariq), admin panelda (7-bosqich) to'ldirilgach o'zi chiqadi. Google'ga ko'rinmaydi
  (`noindex`, sitemap'da yo'q) — siz matnni tasdiqlaguncha. Pastki qatorda (footer) va formadagi rozilik yonida
  havola bor. Ko'rish: `screenshots/bosqich-03/oferta-maxfiylik-390.png`.
- **Telefon tekshiruvi:** 360/390/412 px, balandligi 800 va 500 (klaviatura ochiq), qoraqalpoqcha va o'zbekcha —
  buyurtma oynasi, "Rahmat", kurs arizasi, oferta, maxfiylik. Ekrandan chiqib ketish yo'q, xato yo'q, himoya
  qoidasi (CSP) buzilishi yo'q. Rozilik qatori butunligicha bosiladi (44 px).
- **Xavfsizlik ko'rigi:** jiddiy muammo topilmadi (narxni soxtalab bo'lmaydi, begona buyurtmani ko'rib bo'lmaydi,
  ism/telefon xabarlar navbatiga va loglarga tushmaydi).
- **Qulaylik ko'rigi — takliflar (hali qilinmadi, sizning tanlovingiz):** "Rahmat" oynasi fonga bosilsa yopilib,
  buyurtma raqami yo'qoladi; olib ketishda "qayerga, qachon" yozilmagan; "server hisoblaydi" so'zi mijozga
  tushunarsiz; yetkazish o'chirilganda tugma baribir ko'rinadi; "qoldiq yetmadi" xatosida savatga qaytish tugmasi
  yo'q; kurs oynasida orqaga tugmasining nomi "Savatga qaytiş".
- Testlar: kompyuterda 157 ta yashil; yana 43 ta bazali test GitHub'da yashil. Saytga push qilinmadi.

## 2026-12-15 — 0.5.1 — Buyurtma oynasi: qulaylik tuzatishlari

- "Rahmat" oynasi endi fonga tegilsa yoki Esc bosilsa yopilmaydi — faqat × yoki "Dökonga qaytiş" bilan.
  Buyurtma raqami tasodifan yo'qolmaydi.
- "Rahmat" matni: olib ketishda "Menejer siz bilan boğlanib, buyurtmani tasdiqlaydi. Salondan olib ketasiz, har kuni
  09:00–21:00"; yetkazishda "Menejer yetkaziş vaqtini kelişadi" (4 tilda; qoraqalpoqchani hali hech kim tekshirmagan).
- "Yakuniy summani server hisoblaydi" o'rniga "Yakuniy summa buyurtmadan keyin körsatiladi".
- Tovar qoldig'i yetmasa — xato qutisi ichida "Savatga qaytiş" tugmasi (siz tanlagan 5A).
- Kurs oynasida orqaga tugmasi "Kursga qaytiş" deb ataladi.
- Qoldi (sizning qaroringiz): yetkazish o'chirilganda tugmani yashirish — 7-bosqichda, admin panel bilan birga.
- Testlar: kompyuterda 160 ta yashil. Saytga push qilinmadi.

## 2026-12-15 — 0.6.0 (kod qismi, hali ishga tushmagan) — 5-bosqich: sotuv boti

- **Sotuv boti sayt serverining ichida** (alohida server va pul kerak emas). Bot tokeni yozilmaguncha bot o'chiq,
  buyurtmalar esa odatdagidek qabul qilinaveradi.
- **Yangi buyurtma va kurs arizasi** sizga va menejerga keladi (siz tanlagan 1A: belgilar bilan, bo'limlarga
  ajratilgan). Telegram ishlamay qolsa, bot 1, 5, 30, 120 daqiqadan keyin qayta urinadi; bir odamga ikki marta yubormaydi.
- **Tugmalar:** ✅ Qabul qilindi → 📦 Tayyor → 🤝 Topşirildi. Yetkazishda: 🚚 Yölga çiqdi → ✅ Yetkazildi.
  ❌ Bekor qiliş ikkinchi marta so'raydi; bekor bo'lsa tovar omborga qaytadi. Bir kishi bossa — hamma xodimdagi xabar
  o'zgaradi va kim bosgani yoziladi. Ikki kishi bir vaqtda bossa, bittasi o'tadi.
- **Buyruqlar:** /buyurtmalar (oçiq buyurtmalar), /arizalar (yangi arizalar), /xodim (menejer uçun bir martalik havola,
  24 soat), /xodimlar (xodimlar ro'yxati, öçiriş).
- **Mijoz:** "Rahmat" oynasida asosiy tugma "Telegram'da kuzatiş" (siz tanlagan C). Mijoz botga ulansa, holat
  xabarlarini öz tilida oladi (siz tanlagan 3A). Botga oddiy kirganda — salomlashish va "Dökonni oçiş" (4A).
- **Xavfsizlik:** Telegram'dan kelgan so'rov maxfiy kalit bilan tekshiriladi; begona odam tugmani bosa olmaydi va
  buyurtma ma'lumotini ko'rmaydi; havolalar bazada faqat shifrlangan izi bilan saqlanadi; har bir holat o'zgarişi yoziladi.
- Bazaga 4 ta yangi jadval (migratsiya 0005) — Livops bazasiga hali qo'llanmagan.
- **Testlar:** kompyuterda 252 ta yashil; bazali 79 ta test GitHub'da ham yashil (sinov shoxchasi `test-sotuv-boti`,
  sayt o'zgarmadi).

### Botni ishga tushirish (siz qilasiz, Livops serveri ochilgandan keyin)

1. **Bot oching:** Telegram'da @BotFather → `/newbot` → nom (masalan "Jaxa Barber Dökon") → username (`_bot` bilan
   tugaydi, masalan `jaxabarber_shop_bot`). BotFather bergan tokenni hech kimga ko'rsatmang.
2. **Telegram ID'ingiz:** @userinfobot ga yozing — u raqamingizni aytadi.
3. **Livops'da sayt serveri sozlamalariga** shu nomlar bilan qiymat yozing:
   `SALES_BOT_TOKEN` (token), `SALES_BOT_USERNAME` (username, @ siz), `TG_WEBHOOK_SECRET` (kamida 32 ta tasodifiy
   belgi), `API_PUBLIC_URL` (serverning https manzili), `OWNER_TG_ID` (sizning ID).
4. ~~Bir marta `set_webhook.py`~~ — endi kerak emas (16-dekabrdan): server yonganda Telegram'ga manzilini o'zi aytadi.
5. **Menejer:** botga /xodim yozing → havolani menejerga yuboring → u bosadi va qo'shiladi.

## 2026-12-16 — 0.6.0 — 2- va 5-bosqich ishga tushdi: sayt Livops'da, sotuv boti ishlayapti

- **Sayt va server Livops'da (Toshkent):** https://jaxabarber-v9ec.livops.app (siz tanlagan B: butun sayt Livops'da).
  "jaxabarber" manzili band edi. Narx ~29 000 so'm/oy (Pro kreditidan). Vercel'dagi eski sayt hozircha o'zgarmadi.
- **Baza:** 0003–0005 jadvallar qo'shildi (jami 30). Har yangilanishda jadvallar o'zi yangilanadi.
- **Sotuv boti** (@jaxabarbersatiw_bot) ishlayapti: sinov buyurtmasi Telegram'ga keldi, tugmalar holatni o'zgartirdi,
  telefonda "Telegram'da kuzatiş" → START → mijozga holat xabarlari keldi (siz tekshirdingiz).
- **Tuzatish:** qo'lda yozilgan ikkinchi maxfiy kalit Livops'dagi bilan farq qilgani uchun Telegram xabarlari rad
  etilardi. Endi server yonganda Telegram'ga manzilini o'zi aytadi — `set_webhook.py` ni ishga tushirish shart emas.
- **Bilib qo'ying:** kompyuter brauzerida t.me sahifasi chiqsa, Telegram ilovasi ochilib, pastdagi START bosilishi kerak.
  Telefonda havola Telegram'ni darhol ochadi.
- **Testlar:** kompyuterda 252 ta yashil (+ 79 ta baza testi faqat GitHub'da ishlaydi).
- **Hali qilinmagan:** Vercel'dagi eski saytni yangi manzilga yo'naltirish yoki yopish (sizning "ha"ingiz bilan);
  o'z domeningiz (9-bosqich); menejerni /xodim bilan qo'shish; bir odamga so'rov chegarasi Livops'da to'g'ri IP
  bo'yicha ishlashini mobil internetdan tekshirish.

## 2026-12-16 — 0.6.1 — Eski Vercel sayti yangi manzilga yo'naltirildi
- https://jaxabarber.vercel.app endi https://jaxabarber-v9ec.livops.app ga olib boradi (bosh sahifa ham, ichki sahifalar ham;
  sizning "ha"ingiz bilan). Yo'naltirish **vaqtinchalik** turda: o'z domeningizga o'tganda brauzerlar eski manzilni
  yodlab qolmaydi.
- Kod GitHub'ning `v2-dizayn` shoxchasiga yuborildi (Vercel undan o'zi yangilandi). Testlar yashil.

## 2026-12-16 — 0.7.0 (kod qismi, hali chiqarilmadi) — 5b: kartaga o'tkazma va chek

- **Mijoz uchun (siz tanlagan C variant):** buyurtma formasida "Tólewge ótiw" tugmasi. Keyingi oynada: to'lanadigan
  summa, karta raqami va "Nusqalaw" tugmasi, 3 ta qadam, "Chek súwretin qosıń". Chek qo'shilmasa buyurtma ketmaydi.
  Naqd to'lamoqchi bo'lsa, pastdagi "Naq aqsha menen" bosiladi.
- **Sizga va menejerga Telegram'da:** buyurtma xabari, uning ostida chek rasmi. Xabarda "💳 Kartaga ötkazma — çek
  tekşirilmoqda" va ikki tugma: "✅ Pul keldi" va "❌ Pul kelmadi". "Pul kelmadi" avval so'raydi, keyin buyurtma bekor
  bo'ladi va tovar omborga qaytadi. Pul kelgach, odatdagi tugmalar (Qabul / Tayyor / Topshirildi) chiqadi.
- **Mijozga** (botga ulangan bo'lsa): "to'lov tasdiqlandi" yoki "to'lov topilmadi, buyurtma bekor qilindi" xabari.
- **Karta yoqilmaguncha** saytda hech narsa o'zgarmaydi: faqat naqd to'lov (bir qadam).
- **Xavfsizlik:** chek rasmi qayta saqlanadi (telefon modeli, joy, vaqt kabi ma'lumotlar o'chadi), 8 MB dan katta yoki
  rasm bo'lmagan fayl qabul qilinmaydi. Rasm Telegram'ga yetgach bazadan o'chiriladi.
- **Kerak bo'ladi:** Livops'da `PAY_CARD_NUMBER` va `PAY_CARD_HOLDER` (qiymatini o'zingiz yozasiz), keyin qayta ishga tushirish.
- **Testlar:** kompyuterda yashil (296 ta). Baza testlari GitHub'da yuradi (yuborilgach).
- **Ishga tushdi (2026-12-16):** Livops'da yoqildi, karta Livops'ga yozildi. Telefondan sinov buyurtmasi JB-00006:
  chek Telegram'ga keldi, "Pul keldi" va odatdagi tugmalar ishladi (siz tekshirdingiz). Yetkazib berish narxi hozircha
  "kelishiladi" (sizning qaroringiz), keyin admin paneldan qo'yiladi.

## 2026-12-16 — 0.8.0 — 6A: Telegram orqali kirish, kabinet, mahsulot sharhlari

- **Kirish (siz tanlagan A):** "Kabinet" → "Telegram arqalı kiriw" → botda Start. Birinchi marta bot telefon raqamini
  so'raydi (faqat o'z raqami qabul qilinadi). Kompyuterda: botga `/kod` yozib, 6 xonali kod bilan kirish (5 daqiqa,
  5 marta xato bo'lsa 15 daqiqa kutiladi). Parol yo'q. Bir havola faqat uni so'ragan brauzerni kiritadi.
- **Kabinet (siz tanlagan C):** ism va yashirilgan raqam, "Buyırtpalarım", "Saylanǵanlar", "Mánzillerim" (5 tagacha),
  "Til", "Shıǵıw". Kirgan mijozning buyurtmasi kabinetiga yoziladi, formaga ismi, telefoni, manzili o'zi tushadi.
- **Sharhlar (siz tanlagan C):** mahsulot oynasida "Maǵlıwmat | Pikirler". Sharhni faqat shu mahsulotni olgan
  (topshirilgan buyurtmasi bor) mijoz qoldiradi, bir mahsulotga bitta. Boshida sharh yo'q (namuna sharh qo'yilmadi).
- **Hisob:** sahifa ochilishi va "Jazılıw" bosilishi sanaladi (kim ekani yozilmaydi): 7-bosqichdagi admin uchun.
- **Keyinga (6B):** "Jazılıw" tugmasi ustaga to'g'ri olib borishi va ustaga sharh. Navbat botida ish kerak.
- **Testlar:** kompyuterda yashil, baza testlari GitHub'da yashil (`test-kirish` = `4c134a3`).
- **Ishga tushdi (2026-12-16):** Livops'da, baza 0007 da. Siz telefondan kirib ko'rdingiz: kabinet ishlayapti.

## 2026-12-16 — 0.8.1 — 6B boshlandi: Azamatning "Jazılıw" tugmasi botdagi Master Azamatga olib boradi

- **Nima:** saytdagi Azamat kartasi (ismi, rasmi, NAMUNA belgisi o'zgarmadi) endi navbat botidagi haqiqiy
  "Master Azamat"ni ochadi: `https://t.me/salon_nawbet_bot?start=s_master-azamat_w`. Jaxa va Dawlet tugmalari hozircha
  salonning umumiy havolasida. Qolgan ustalar botga ulanganda xuddi shunday qo'shiladi.
- **Bilib qo'ying:** saytdagi Azamatning xizmat va narxlari hali namuna; botda uning bitta xizmati bor ("Soch olish",
  30 daqiqa, 50 000 so'm).
- **Keyinga:** ustaga sharh (navbat botida 6b: "bu mijoz shu ustaga kelganmi" tekshiruvi).
- **Testlar:** kompyuterda va GitHub'da yashil (`0e3c96d`). Havolani siz telefonda ochib ko'rdingiz.
- **Ishga tushdi (2026-12-16):** Livops'da, baza 0008 da.

## 2026-12-16 — 0.8.2 — 6B: shaxsiy havola olib tashlandi, ustaga sharh

- **Shaxsiy akkaunt olib tashlandi:** t.me/jaxa_barber saytda endi hech qayerda yo'q (sizning talabingiz).
  Ustaga yozilish (bosh ekran, pastki menyu, ish rasmi, 404 sahifa) — salon boti @salon_nawbet_bot.
  Mahsulot, to'plam, kurs va "Baylanıs" — sotuv boti @jaxabarbersatiw_bot.
- **Ustalar:** Azamat tugmasi Navbat botida to'g'ridan-to'g'ri uni ochadi. Jaxa va Dawlet botga ulanmagan:
  tugmada "Jaqında", bosilmaydi (siz tanladingiz). Ular botda ro'yxatdan o'tgach ulanadi.
  Azamatning xizmatlari hozircha alohida bog'lanmadi: har qanday xizmat botda ustani ochadi (siz tanladingiz).
- **Ustaga sharh (siz tanlagan A):** usta oynasida "Profil | Pikirler". Sharhni faqat Navbat boti "shu ustaga
  botdan yozilib kelgan" deb tasdiqlagan mijoz yozadi, bir ustaga bitta. Bot javob bermasa — "keyinroq urinib ko'ring".
- **Bot tomoni** (alohida papkada, oldin qilingan): 4-bosqich — ustalar havolasi va `/sayt_links`; 6b — maxfiy kalit bilan
  "mijoz shu ustaga kelganmi" savoli. Ikkalasi botda ishlayapti.
- **Kerak bo'ladi (Livops, sayt serveri):** `BOT_API_URL` (Navbat bot manzili) va `BOT_SHARED_SECRET`
  (botdagi `SITE_SHARED_SECRET` bilan bir xil). Bazaga 0009 o'zgarishi (salon havolalari) chiqarishda o'zi qo'llanadi.
- **Testlar:** kompyuterda yashil (257 server + 76 sayt), baza testlari GitHub'da yashil (`test-6b` = `7acf263`).
- **Ishga tushdi (2026-12-16):** Livops'da (sizning "ha"ingiz bilan), baza 0009 da. Tekshirildi: saytda t.me/jaxa_barber
  yo'q, Jaxa/Dawlet — "Jaqında", Azamat — botga. Maxfiy kalit botda yoqildi (siz yozdingiz).
  Qoldi: telefonda usta sharhini sinash (avval botdan yozilib, usta "keldi" deb belgilashi kerak).

## 2026-12-17 — 0.9.0 — 7: admin panel va statistika

- **Admin panel:** saytda `/admin/`, kirish Telegram bot orqali (saytdagi kirish bilan bir xil). Rollar: egasi (siz va Jaxa),
  menejer, usta. Har bir o'zgarish jurnalga yoziladi: kim, qachon, nimani o'zgartirgani.
- **Buyurtmalar (siz tanlagan C + qidiruv va bir nechtasini birga belgilash):** ro'yxat, qidiruv, holatni o'zgartirish,
  buyurtma oynasi.
- **Katalog:** tovarlar, to'plamlar, kurslar, bo'limlar. **Ustalar:** ustalar, xizmatlar, ish rasmlari.
- **Sozlamalar:** salon ma'lumotlari, yetkazib berish (o'chirilsa saytda tugma kulrang bo'ladi va faqat olib ketish
  qoladi, siz tanlagan 4B), karta raqami (endi Livops o'zgaruvchisi emas, admin'dan o'zgaradi), xodimlar,
  "tovar kam qoldi" chegarasi, oferta/maxfiylik matnlari.
- **Statistika (siz tanlagan B; egasi va menejer ko'radi):** kun/hafta/oy bo'yicha tushum, buyurtmalar, o'rtacha chek,
  eng ko'p sotilgan tovarlar, kam qolgan tovarlar, saytga kirishlar, ustaga yozilish bosilishi, kursga arizalar.
  "Sayt ashıldı" = sahifa necha marta ochilgani (odamlar soni emas).
- **Rasmlar:** Livops'da bepul 1 GB rasm ombori `jaxabarber-files` ochildi (sizning "ha"ingiz bilan). Rasm telefonda
  kichraytiriladi, serverda tozalanadi (joylashuv va boshqa yashirin ma'lumotlar o'chiriladi). Rasm maydoni = siz tanlagan B.
- **Tovarga qo'shimcha 4 ta rasm va 360° aylanish:** admin'da telefon videosidan yasaladi. Tizim bir to'liq aylanishni
  o'zi topadi, kerak bo'lsa surgich bilan to'g'rilanadi. Video telefondan chiqmaydi, faqat 36 ta kadr saqlanadi.
  Saytda tovar oynasida "360° | Súwretler" tugmalari (siz tanlagan A). 360° va rasm qo'yilmagan tovarlarda eski 3D qoladi.
- **Bazaga o'zgarishlar:** 0010 (admin), 0011 (statistika tezligi). Chiqarishda o'zi qo'llanadi.
- **Testlar:** kompyuterda yashil; GitHub'da hammasi yashil (496 ta, `test-admin` = `9e24e28`, 2026-12-17).
- **Hali yo'q:** admin'da kursga arizalar va sharhlar ekrani; "Kóbirek" bo'limida hozircha faqat til va chiqish.
- **Ishga tushdi (2026-12-17):** Livops'da (sizning "ha"ingiz bilan), baza 0011 da. Qoldi: telefonda admin'ga kirish,
  bitta tovarga rasm va 360° qo'yib ko'rish.

## 2026-12-17 — 0.9.1 — kategoriya nomlari va bitta tilda yozish

- **Admin, Kategoriyalar:** ro'yxatda texnik so'z o'rniga haqiqiy nom (Skin Fade, Shampun, Klassik...). `all`
  ("Hámmesi" tugmasi) ro'yxatdan va tovar formasidagi tanlovdan yashirildi.
- **Admin'da yozilgan kategoriya nomi** endi saytda chiqadi.
- **Bitta tilda yozish:** admin'da faqat qq (yoki uz) yozilsa, sayt boshqa tillarda ham shu matnni ko'rsatadi, bo'sh
  joy chiqmaydi. Avtomatik tarjima yo'q (AI kerak bo'ladi, keyin qaror qilinadi).
- **Testlar:** 277 server + 82 sayt, yashil. Bazaga o'zgarish yo'q.
