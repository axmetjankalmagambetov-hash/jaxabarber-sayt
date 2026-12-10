# Jaxa Barber: jury bahosi
Taxmin, Awwwards bilan aloqasi yo'q. Mustaqil critic (subagent, kod va izohlarni ko'rmagan), 4 sahifa (/, /qq/, /ru/, 404), 2026-12-10.
Manba: lokal production build (`python build.py jaxabarber`, editor'siz), 127.0.0.1:4400. Live sayt (jaxabarber.vercel.app) bu sessiya tarmog'ida yopiq.

**Critic g'oyani shunday o'qidi:** Nukusdagi bitta barber uchun bir sahifali yozilish sayti. Barberning qizil-oltin mashinkasi asosiy qahramon: hero'da suzib turadi, scroll paytida qismlarga ajraladi, keyin kartalar orqasida harakatlanadi. Har bir bo'lim "Telegram orqali yozilish" bilan tugaydi.
**Critic umumiy bahosi: 6.9** (0.4 Dizayn + 0.3 Qulaylik + 0.2 Ijodkorlik + 0.1 Kontent, qattiq shkala)
**Jury taxmini: taxminan 8.0** (critic + 1.1). Bu farq faqat 2 ta Site of the Day g'olibida o'lchangan, kuchsizroq saytlarda tekshirilmagan.
**Daraja (taxmin bo'yicha):** Site of the Day oralig'i (7.2 va undan yuqori). Ehtiyotkor o'qish: Honorable Mention'dan yuqori.

| Mezon | Ball | Dalil |
|---|---|---|
| Dizayn (40%) | 7 | d-01: kuchli poster-hero, bitta qizil aksent. d-02: sarlavha mashinka tig'iga kirib ketgan. d-04..d-07: hamma bo'lim bir xil ~760 px karta. d-06: Manzil ustuni bo'sh. 404 bezaksiz. |
| Qulaylik (30%) | 7 | LCP ~1.0 s, CLS 0.001, 60 fps. Mobil'da pastda yopishqoq "Yoziliş" tugmasi bor. m-03..m-05: matn shaffof header ostidan ko'rinib turadi. m-01: chip qatori "Mar"da kesilgan. skip link yo'q. |
| Ijodkorlik (20%) | 7 | Ustaning o'z mashinkasi scroll'ga bog'langan qahramon, d-02 dagi qismlarga ajralish esa eng esda qoladigan joy. Pastki bo'limlar oddiy glass kartalar. |
| Kontent (10%) | 6 | Narx, davomiylik, ish vaqti (BUGUN belgisi) va qoidalar aniq. Fikrlar "NAMUNA" belgili va /ru/, /qq/ sahifalarida o'zbekcha qolgan. Ish rasmlari yo'q, Instagram kartasi bo'sh. Manzil faqat shahar nomi. |

| Dasturchi | Ball | Dalil |
|---|---|---|
| Semantika/SEO | 5 | robots.txt, sitemap va JSON-LD yo'q (JSON-LD `sample:true` sabab ataylab o'chirilgan). 3 tilda title bir xil. 404 sahifada h1 yo'q. |
| Animatsiya/O'tishlar | 6 | Til almashtirganda sahifa to'liq qayta yuklanadi (d-90..d-91). Hover'lar asosan haqiqiy, lekin til tugmasida faqat rang o'zgaradi yoki hech narsa o'zgarmaydi. |
| Accessibility | 6 | Asosiy sahifalarda 0 ta jiddiy axe xatosi, focus ko'rinadi. Skip link yo'q, sticky "Yoziliş →" tugmasida focus ko'rinmaydi, 404 da 2 ta axe xatosi. |
| WPO | 7 | LCP ~1 s, JS 10 KB gz. Shriftlar 1084 KB, TTF ko'rinishida (pastdagi izohga qarang). |
| Responsive | 7 | Gorizontal overflow yo'q, mobil versiya qaytadan tuzilgan. Header orqasidan matn ko'rinadi, kartalar ostida ~300 px bo'sh joy qoladi. |
| Markup/Meta | 5 | og:image va favicon yo'q. 404 da title va lang yo'q. |

## Tuzatishlar (eng ko'p ball beradiganidan boshlab)
1. [Dizayn, Qulaylik] m-03..m-05: mobil header va chip qatoriga to'liq #0a0a0b fon bering. Sectionlarga `scroll-margin-top` qo'ying.
2. [Dizayn] d-02: "Usta qöli. Aniq çiziq." sarlavhasi mashinka tig'iga kirib ketgan. Matn kengligini ~44vw bilan cheklang.
3. [Kontent] /ru/ va /qq/ dagi fikrlarni tarjima qiling. Bo'sh Instagram kartasini 3-4 ta haqiqiy soch turmagi rasmi bilan almashtiring.
4. [Dizayn, Kontent] d-06: Manzil ustunida xarita ishlamasa ham ko'rinadigan zaxira kerak: ko'cha manzili va mo'ljal.
5. [Ko'p soha] Sayt uslubidagi 404.html qo'shing: h1, lang, title, bosh sahifaga va yozilishga havolalar.
6. [Meta, SEO] og:image (hero'dan 1200×630), favicon (J monogramma), har bir til uchun alohida title/description, robots.txt va hreflang bilan sitemap qo'shing.
7. [Animatsiya] Til almashtirishga `@view-transition { navigation: auto }` qo'shing.
8. [A11y] Birinchi Tab'da skip link chiqsin. Sticky "Yoziliş →" tugmasiga qizil focus ring bering.
9. [Dizayn] d-07: konturli wordmark ichida bir-birining ustiga tushgan chiziqlar ko'rinadi. Yassilangan SVG yoki 4% oq to'ldirish ishlating.
10. [Dizayn] d-04..d-07: kamida bitta bo'lim bir xil kartalar ritmidan chiqsin (masalan, xizmatlar to'liq kenglikda).
11. [Animatsiya] Til tugmasiga ham nav'dagi kabi pill-fill hover bering.
12. [Responsive] m-01: chip qatorining o'ng chetiga fade qo'shing, shunda surilishi bilinadi.
13. [A11y, Dizayn] r-01: reduced-motion rejimidagi hero'ni qaytadan joylashtiring.

## O'lchangan
Mobil LCP 956–1020 ms, CLS 0.001, loader yo'q, FPS 60/60, asosiy sahifalarda jiddiy axe xatosi 0 (404 da 2), overflow yo'q, `noHoverChange` 1 (joriy til tugmasi), `colorOnly` 2, idleMotion bor. Audit: 0 FAIL, 34 WARN.

## Muhit artefaktlari (ballni o'qishda hisobga oling)
- Yandex xaritasi faqat shu sessiya tarmog'ida bloklangan, live saytda yuklanishi kerak. 4-tuzatish zaxira variant sifatida baribir foydali.
- 404 sahifani lokal server berdi. Lekin `dist/` da 404.html yo'q, shuning uchun live saytda ham Vercel'ning standart 404 sahifasi chiqadi. 5-tuzatish shuning uchun haqiqiy.
- TTF shriftlar: Google Fonts headless brauzerga TTF bergan. Oddiy brauzer odatda woff2 oladi, demak 1084 KB pessimistik raqam.

Baholanmadi: suratlarda ko'rinmaydigan narsalar (harakatning his qilinishi, scrub sifati).
