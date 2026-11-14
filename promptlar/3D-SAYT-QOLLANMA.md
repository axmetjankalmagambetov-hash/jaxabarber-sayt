# 3D animatsion sayt: qoidalar va 0 dan ketma-ketlik (2026-11-14)

Videolardagidek silliq 3D saytlar (mahsulot aylanadi, sochiladi, yig'iladi) qanday qilinadi. Bizning ustalar
saytlari uchun yozilgan; kod qismlari shu loyihaga ishora qiladi.

## Qoidalar

### 1. Usulni to'g'ri tanlash

| Usul | Qanday ishlaydi | Qachon yaxshi |
|---|---|---|
| **Kadrlar ketma-ketligi** (bizda shu) | Oldindan tayyorlangan 3D video rasmlarga bo'linadi, surishga qarab almashadi | Mahsulot aylanadi, sochiladi, yig'iladi; har qanday telefonda bir xil ko'rinadi |
| **Video bilan surish** | Bitta video, surishga qarab vaqti suriladi | Kadr ko'p bo'lsa (10+ soniya), fayl yengil |
| **Haqiqiy 3D (WebGL, Three.js)** | Brauzer 3D modelni o'zi chizadi | Istalgan tomonga aylantirish, yorug'lik reaksiyasi; model kerak, kuchsiz telefonda og'irroq |

Mashhur saytlarning ko'pchiligi 1-usulda: "haqiqiy 3D" emas, juda yaxshi tayyorlangan kadrlar.

### 2. Sifatning 80 foizi manba materialdan

- **Sifatli render:** video 3D dasturda (Blender, Cinema 4D, KeyShot) modeldan chiqariladi, kamida 1440–2160 px.
  Sun'iy intellekt videosi (bizdagi Higgsfield, 940 px, 5 soniya) chegaralangan: detali yumshoq, harakati o'zboshimcha.
- **Kadr ko'p:** silliq ko'rinish uchun 150–300 kadr. Bizda hozir butun hikoyaga 120 kadr.
- **Kamera va yorug'lik bir tekis:** sakrash, miltillash, fon rangining o'zgarishi bo'lmasin. Fon sahifa rangida
  (#0a0a0b) yoki shaffof.
- **Harakat dizayni:** har bir sahna sekin boshlanib, sekin tugaydi; bitta sahnada bitta g'oya
  (aylanish → sochilish → yig'ilish → yaqin plan).

### 3. Tezlik qoidalari (silliqlik shu yerda yo'qoladi)

- **Maqsad: soniyasiga 60 kadr.** Har kadrga 16 ms vaqt bor.
- **Rasm chizishdan oldin ochib qo'yiladi.** Ko'rsatilayotgan paytda ochilsa, qotadi. Bizda bu alohida oqimda
  (`static/clipper.js`, Worker).
- **Faqat `transform` va `opacity` animatsiya qilinadi.** Blur, soya o'zgarishi va "shisha" effekti har kadrda
  qayta chiziladi va sekinlashtiradi.
- **Har kadrda sahifa o'lchamlari o'qilmaydi** (o'lchab, keyin yozib turish qotishga olib keladi).
- **Har qurilmaga mos o'lcham:** telefonga kichikroq kadrlar va xotira chegarasi (bizda `p` to'plami, 560 px).
- **Yumshatilgan, lekin barmoqqa bog'langan harakat:** nishondan o'tib ketmaydi, tezligi chegaralangan.
  Telefonda barmoq faqat surish uchun, mashinkani tortmaydi.

### 4. Matn va mahsulot bir-biriga xalal bermaydi

- Matn hech qachon harakatlanayotgan yorqin joy ustida turmaydi: yo matn, yo mahsulot joy beradi.
- Sayt bo'limlari mahsulotning "sahnalari" bilan uyg'un: sarlavha chiqqanda mahsulot unga joy beradi.

### 5. Videodagidek ko'rinish uchun yana

- Namuna videolar ko'pincha kuchli kompyuterda, harakat xiralashuvi (motion blur) bilan yozib olinadi. Shuning uchun
  haqiqiy telefonda bir xil ko'rinish uchun tezlik qoidalari majburiy.
- Chuqurlik qatlamlari: old va orqa qismlar, uchib chiqayotgan detallar, fondagi nur har xil tezlikda (parallaks).
- Har doim kuchsiz telefonda sinash: qimmat telefonda silliq narsa arzon Android'da qotadi.

## 0 dan ketma-ketlik

### 1-bosqich. G'oya va ssenariy (1–2 kun)
1. **Nima ko'rsatamiz:** masalan, Jaxaning qizil-tilla mashinkasi aylanadi, qismlarga ajraladi, yig'iladi,
   yaqindan pichoq ko'rinadi.
2. **Sahnalar ro'yxati (storyboard):** har sahna sayt bo'limiga to'g'ri keladi.
   - 1-sahna: mashinka to'liq ko'rinadi (bosh qism, ism).
   - 2-sahna: aylanadi ("Har bir detal joyida").
   - 3-sahna: qismlarga ajraladi ("Usta qo'li").
   - 4-sahna: yig'iladi, "Yozilish" tugmasi chiqadi.
3. **Kamera yo'li:** qayerdan boshlanadi, qayerga yaqinlashadi, qachon to'xtaydi.
4. **Namunalar:** yoqqan 3–5 ta sayt yoki video.

### 2-bosqich. 3D model (3–10 kun) — eng muhim bosqich
5. **Mahsulotni o'lchash va suratga olish:** har tomondan, o'lchamlar, logotip va naqshlar yaqindan.
6. **Modelni yasash** (uch yo'l):
   - Blender'da o'zingiz yoki 3D dizayner yasaydi (eng sifatlisi);
   - fotogrammetriya: 100–200 suratdan avtomatik model (tez, lekin yaltiroq metallda yomon);
   - tayyor modelni sotib olib, ranglarini moslashtirish.
7. **Qismlarga bo'lish:** korpus, pichoq, qopqoq, vintlar alohida (aks holda "sochilish" bo'lmaydi).
8. **Materiallar:** qizil lak, tilla metall, qora plastmassa; haqiqiydek yaltirashi uchun PBR materiallar.

### 3-bosqich. Animatsiya va render (2–5 kun)
9. **Sahna:** bir xil fon (sahifa qorasi #0a0a0b), studiya yorug'ligi, yengil qizil nur.
10. **Animatsiya:** ssenariy bo'yicha aylanish, ochilish, yig'ilish; har harakat sekin boshlanib, sekin tugaydi.
11. **Render:** kvadrat, 2160×2160 (kamida 1440), soniyasiga 30 kadr, 10–12 soniya, ya'ni 300–360 kadr; har kadr
    alohida PNG; yengil harakat xiralashuvi (motion blur).
12. **Tekshirish:** ketma-ket ko'rilganda sakrash, miltillash, fonda farq yo'q.

### 4-bosqich. Kadrlarni saytga tayyorlash (1 kun, asosan avtomatik)
13. **`tools/video_to_frames.py`** orqali to'plamlar yasaladi:
    - s — 480 px, darhol ko'rinadi;
    - p — 560 px, telefon uchun;
    - m — 1080 px;
    - d — 1440 px, kompyuter uchun.
    Formatlar AVIF va WebP, chetlari sahifa qorasiga yumshoq o'tadi.
14. **Hajm chegarasi:** telefon to'plami 2–3 MB dan oshmasin (testlar tekshiradi).

### 5-bosqich. Saytga ulash (1–2 kun)
15. **Kadrlarni almashtirish:** `ustalar/<usta>/kadrlar` papkasini yangisi bilan almashtirish; kod tayyor.
16. **Sahna va matnni moslash:** sarlavhalar chiqadigan joylar (`templates/usta.html`, `data-from` / `data-to`)
    yangi sahnalarga moslanadi; kadr ko'paysa, bosh qism biroz uzayadi.
17. **Matn va mashinka:** matn chiqqanda mashinka joy beradi, matn yorqin joy ustida turmaydi.

### 6-bosqich. Tezlik va sinov (1–2 kun)
18. **`?fps=1` bilan o'lchash:** soniyasiga 55–60 kadr, tushgan kadr 2% dan kam, xira kadr 0%.
19. **Telefonlar:** egasining Samsung'i, bitta arzon Android, iPhone, Telegram va Instagram ichidagi brauzer.
20. **Kompyuter:** 1440 px va 1920 px ekranlar.

### 7-bosqich. Chiqarish va kuzatish
21. **Egasining ruxsati bilan:** `python build.py <usta> --editor`, keyin Vercel'ga chiqarish.
22. **Fikr:** usta va bir nechta mijozdan fikr so'rash, sayqal berish.
23. **Boshqa ustalar:** har biriga o'z asbobi bilan video qilinadi, sayt kodi bir xil qoladi.

## Keyingi daraja (tanlov)

1. **Yaxshiroq manba video:** mashinkaning 3D modeli (Blender bepul, yoki buyurtma), 10–12 soniyalik, 2K,
   300 kadrlik render. Kod deyarli o'zgarmaydi, faqat kadrlar almashadi. Eng katta sifat sakrashi shu.
2. **Haqiqiy 3D model (Three.js):** mashinkani barmoq yoki sichqoncha bilan istalgan tomonga aylantirish mumkin;
   yaxshi model va ancha ko'p ish kerak.

Ikkalasi ham Higgsfield obunasini talab qilmaydi, lekin model yasash yoki buyurtma berish kerak.
