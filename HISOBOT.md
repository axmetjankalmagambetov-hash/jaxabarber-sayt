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
