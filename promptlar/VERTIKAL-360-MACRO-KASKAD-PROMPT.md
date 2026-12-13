# Vertikal 360° Pro (Photorealistic + Macro + Kaskad) — Birlashtirilgan Master Prompt

Ushbu prompt **haqiqiy fotorealistik vertikal mashinka** (ketma-ket chap/o'ng ajralish, qat'iy 2 ta ustki oltin bolt, to'liq 360° aylanish va teskari yig'ilish) hamda **Macro + Kaskad** kinematografik dvigateli (3D gologramma halqalari, shtrixli CAD bog'lovchi chiziqlari, quvvat oqimi, Macro kamera fokus-yaqinlashishi, scroll tezligiga mos 3D inersiya va 60 FPS GPU tiniqlik)ni bitta tizimga birlashtirish uchun yozildi.

---

## 1. AI Rasm / Video Tayanch Kadrlar Prompti (Haqiqiy fotorealistik ko'rinish — hech qachon plastik 3D maket emas!)

### 1A. 180° Orqa Ko'rinish Tayanch Kadri (Nano Banana / Gemini Image)
```text
Generate a photorealistic 8K studio product photograph showing the EXACT 180-degree rear view of this vertical exploded red-and-gold BaBylissPRO hair clipper against a pure flat solid pitch-black background (#000000), zero vignette, zero floor:
- Far LEFT: rear red housing seen from its smooth glossy curved outer back with diamond-knurled lower grip and brushed-gold circular rear emblem.
- Inner LEFT: blue cylindrical 18650 Li-ion battery, chrome steel coil spring below, silver L-bracket above.
- Exact CENTER: matte-black vertical internal chassis rear view with gold fade blade rear (2 silver phillips screws), gold taper lever on the right, silver/copper DC motor, copper stator coils, and gold cylindrical bottom end cap.
- Far RIGHT: front red housing seen from its hollow molded red interior cavity with ribs and screw bosses.
- TOP BOLTS: Strictly ONLY TWO gold bolts in total (1 above left housing, 1 above right housing — NEVER 4).
Balanced medium studio shot (56% frame height), razor-sharp metallic rim lighting.
```

### 1B. Video Generator Master Prompti (Veo 3 / Kling / Runway)
```text
Ultra-sharp 8K 60fps photorealistic commercial mechanical product animation of a single cordless red-and-gold BaBylissPRO hair clipper standing strictly VERTICAL in the center against a pure solid dark obsidian void (#090c12), balanced MEDIUM camera distance (56%–60% frame height, neither close-up nor distant):
- 0s–1s: Fully assembled vertical clipper in crisp studio rim light.
- 1s–4.2s (Sequential Left/Right Cascade + Subtle Macro Focus Zoom): First the upper/front glossy red cover glides smoothly LEFT; next the lower/rear red cover glides RIGHT; next strictly ONLY TWO gold bolts unscrew at the top (1 top-LEFT, 1 top-RIGHT); then the gold bottom cap drops down while internal blue Li-ion battery, silver L-bracket, and steel coil spring glide sequentially RIGHT. Camera glides +14% closer (Macro focus) on the blade, 2 bolts, copper motor, and green SMD PCB with crisp micro-clarity.
- 4.2s–8.0s (Silky Full 360° Turntable Rotation): Camera pulls back slightly to balanced medium distance as the entire exploded vertical assembly rotates a smooth continuous 360 degrees (0° -> 90° -> 180° rear view -> 270° -> 360°) around the vertical Y-axis with rigid solid photorealistic metallic surfaces and zero morphing.
- 8.0s–12.0s (Strict Reverse Sequential Reassembly): Internal spring, bracket, battery, and bottom cap lock back first, then the 2 top gold bolts, then rear right housing, then front left housing closing seamlessly into the exact assembled vertical clipper.
```

### Negative Prompt
```text
plastic 3D toy model, low-poly CGI, 4 top bolts, four screws, simultaneous explosion, partial 90 degree turn, blurry frames, cropped edges, white background, studio floor, human hands, duplicate red housing, morphing parts, jump cut, watermark.
```

---

## 2. Saytga Ulash Texnik Prompti (`gsap-scrolltrigger` + `animation-vocabulary` + `ui-ux-pro-max`)

```text
JaxaBarber saytining orqa fonida (`position: fixed; inset: 0; z-index: 0; pointer-events: none`) sintetik 3D primitivlar o'rniga 100% HAQIQIY FOTOREALISTIK vertikal mashinka qatlamlari asosida "Vertikal 360° Pro (Macro + Kaskad)" 60 FPS scroll-background dvigatelini qur.

Qat'iy sifat, harakat va unumdorlik qoidalari:
1. HAQIQIY FOTOREALISTIK AKTIVLAR (2 TA BOLT):
   - Videodan va 180° orqa kadrdan radial fon shovqinisiz ajratilgan 9 ta real detal × 8 burchak (`0°, 30°, 60°, 90°, 180°, 270°, 300°, 330°`) + yig'ilgan kadr (`1x` HD WebP ~708 KB, past RAM uchun `05x` ~260 KB) `createImageBitmap()` bilan GPU xotirasiga oldindan ochilsin.
   - Ustki qismda qat'iy 2 ta oltin bolt (`bolt_chap`, `bolt_ong`) ko'rinsin; qobiqlar ochilish/yig'ilishda hech qachon shaffof (X-ray) bo'lib qolmasin (`100%` qattiq metall).
   - Canvas supersampling: `dpr = Math.min(2.25, Math.max(devicePixelRatio, isTouch ? 1.5 : 1.75))` va `imageSmoothingQuality = "high"`.

2. XOREOGRAFIYA VA MACRO + KASKAD BIRLASHMASI:
   - `0% -> 35%` (Ketma-ket chap/o'ng ochilish + Macro fokus): avval ustki qizil korpus chapga, keyin ostki qizil korpus o'ngga, so'ng 2 ta oltin bolt, pastki oltin qopqoq va ichki detallar (batareya, kronshteyn, prujina) ketma-ket ajraladi; kamera `catmull` egri chizig'i bo'ylab `+14%` yumshoq Macro fokusga yaqinlashadi.
   - `35% -> 67%` (Silliq to'liq 360° aylanish): `0.55 * smoother + 0.45 * smoothstep` tezlik egri chizig'i bilan 0° → 90° → 180° → 270° → 360° bo'ylab 3D perspektiva va Z-chuqurlik tartiblash (`Z-sort`) bilan silliq aylanadi.
   - `67% -> 100%` (Teskari ketma-ket yig'ilish): avval ichki detallar, keyin 2 ta bolt, keyin o'ng va chap qobiqlar lazer chiziqlari bo'ylab qulflanib markazdagi vertikal mashinkaga qaytadi.
   - O'rtacha masofa: kompyuterda ekran balandligining ~57%, telefonda ~48% (na juda yaqin, na juda uzoq).

3. CHIZIQLAR, GOLOGRAMMA VA FLEKSIBILLIK (MACRO + KASKAD EFFEKTLARI):
   - 2 ta 3D gologramma halqa (muzdek ko'k `103,198,248` va qizil `229,36,59`): orqa yarmi detallar orqasida, old yarmi detallar ustida chizilsin.
   - Vertikal markaziy lazer o'qi va u bo'ylab pastdan yuqoriga oquvchi 3 ta qizil quvvat impulsi.
   - Har bir ajralgan detalni markaziy shassidagi uyasiga bog'lovchi shtrixli muzdek-ko'k CAD chiziqlari (`setLineDash`) va qizil anker nuqtalari.
   - Egiluvchanlik (Flexibility): scroll tezligiga javob beruvchi 3D aerodinamik og'ish (`velBankY`, `velBankZ`), kaskad elastik cho'zilishi (`velStretch`), va detallarning jonli `breathZ` nafas olishi.

4. QOTMASLIK (60 FPS ZERO-JANK — `gsap-scrolltrigger`):
   - `gsap.registerPlugin(ScrollTrigger)` bir marta chaqirilsin, `ease: "none"`, `scrub: isTouch ? 0.20 : 0.34`.
   - Scroll vaqtida DOM o'lchamlari (`getBoundingClientRect`, `offsetTop`) o'qilmasin; `backdrop-filter: blur` ishlatilmasin; `prefers-reduced-motion: reduce` hurmat qilinsin.
```
