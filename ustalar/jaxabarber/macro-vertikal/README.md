# Tasdiqlangan Animatsiya: Macro (Vertikal — Yon Tarafga Sochilish, v12)

Egasi tomonidan 2026-12-13 da tasdiqlangan va saytga joylashtirish uchun saqlab qo'yilgan rasmiy mashinka animatsiyasi paketi.

## Tarkibi
- `video/macro-vertikal-1080p.mp4` — `1920×1080`, 60 FPS, 834 kadr (kompyuter)
- `video/macro-vertikal-telefon.mp4` — `1080×1920`, 60 FPS, 834 kadr (telefon 9:16)
- `qatlamlar/1x/*.webp`, `qatlamlar/05x/*.webp`, `qatlamlar/layers.json` — 20 ta fotorealistik shaffof WebP detal qatlami
- `holatlar.json` — `macroParts3d`, `macroRings`, `macroSpineLine`, `stepWindows` sozlamalari
- `portlash.js`, `portlash.css`, `vendor/gsap.min.js`, `vendor/ScrollTrigger.min.js` — 60 FPS GPU `createImageBitmap` + `GSAP ScrollTrigger` dvigateli

## Asosiy xususiyatlari
- Mashinka qat'iy **90° vertikal** holatda ekran markazida turadi.
- 20 ta haqiqiy detal 5 bosqichda **chap va o'ng yon taraflarga** bir-biriga tegmasdan sochiladi (Macro kamera fokus + 3D gologramma halqalari + shtrixli CAD chiziqlari + scroll inersiya).
- Yig'ilishda ichki detallar (`motor`, `plata`, `batareya`, `shassi`, `pichoq`, `karetka`, `prujina`) yo'qolib ketmasdan markazda to'liq yig'ilib ko'rinib turadi, ustidan qizil `korpus` va `gilza` yopilgach ichkarida qoladi.
