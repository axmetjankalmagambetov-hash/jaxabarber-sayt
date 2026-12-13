# BaBylissPRO Mashinka — Scroll Background va Toza Exploded-View Video Promptlari

Ushbu hujjat yuklangan eski videodagi (`Hair_clipper_product_animation_0d7431bc_1080p.mp4`, 15 s, 360 kadr) xatolarni tahlil qilish, ularni bartaraf etib yangi toza video va qotmaydigan 60 FPS scroll-background yaratish uchun tayyorlandi.

---

## 1. Eski videoda aniqlangan 5 ta asosiy xato (360 kadr tahlili)

1. **Ortiqcha odam qo'li (`11.5 s – 13.5 s`, 276–324-kadrlar):** O'ng tomondan odam panjasi kirib, orqa qizil qopqoqni ushlab qolgan.
2. **Mashinkaning ustki qizil korpusi ikkita bo'lib qolgan (`3.5 s – 10.5 s`):** AI ichki shassi o'rniga ikkinchi yaltiroq ustki qizil qopqoqni (`BaBylissPRO` yorliqli old korpusni) dublikat qilib chizib yuborgan.
3. **Yig'ilishda sakrash (Jump-cut, `13.2 s -> 13.6 s`):** Sochilib turgan detallar silliq yig'ilish o'rniga birdan sakrab, tik turgan yig'ilgan mashinkaga aylanib qolgan.
4. **Detallarning erib o'zgarishi (Morphing):** Prujina, vintlar va ko'k batareya harakat davomida shaklini yo'qotib, ko'payib-kamayib turgan.
5. **Oq studiya foni va pol soyasi (`#F2F2F0`):** Saytning tungi foniga (`#090C12` Obsidian Ice va `#0A0A0B` Fade) qo'yganda chetida oq gardish qoladi. Shuningdek, MP4 videoni brauzerda `video.currentTime` orqali scroll'ga bog'lash telefonlarda kuchli qotish beradi.

---

## 2. Tayanch Kadrlar (Keyframes) yaratish uchun Rasm Promptlari
*(Nano Banana / Flux / Midjourney uchun — avval toza boshlang'ich va o'rta kadr olinadi)*

### 2.1. Yig'ilgan holat (Start & End Keyframe — `16:9`)
```text
Photorealistic studio product photograph of a cordless red-and-gold BaBylissPRO FX870 "Red FX" hair clipper, fully assembled, strict orthographic perpendicular side view, the clipper's long axis perfectly horizontal, gold fade blade teeth on the left end, gold end cap on the right end, gold taper lever underneath the glossy candy-red upper housing, gold BaBylissPRO badge and gold power switch visible, diamond-knurled red anodized aluminum grip sleeve. Perfectly flat pure solid pitch-black background (#000000), zero floor, zero ground shadow, zero gradient, dark luxury studio rim lighting with crisp metallic highlights, razor-sharp 8k macro detail, no hands, no props, no text overlay.
```

### 2.2. Texnik yoyilgan holat (Exploded View Mid Keyframe — `16:9`)
```text
Photorealistic technical exploded-view studio photograph of a single red-and-gold BaBylissPRO FX870 "Red FX" cordless hair clipper along one strict horizontal axis on a perfectly flat pure solid black background (#000000). Clean black gaps between every component, zero overlapping parts, EVERY part appears EXACTLY ONCE (strictly ONLY ONE glossy red upper front housing):
Left to right along the center axis: two tiny gold blade screws, gold titanium fade blade, silver moving cutting blade, white blade guide block, steel tension spring, ONE glossy candy-red front housing with gold BaBylissPRO plaque, compact silver DC motor with copper windings and brass eccentric shaft, green electronic PCB circuit board, single blue cylindrical lithium-ion battery, hollow diamond-knurled red aluminum handle sleeve, gold bottom end cap with hanging ring and two tiny gold screws.
Floating cleanly above the axis: gold taper lever with its single pivot screw and two washers, gold power switch cap.
Floating cleanly below the axis: ONE matte-red internal rear chassis half.
No hands, no duplicate housings, no floor, no smoke, razor-sharp orthographic product lighting, 8k macro clarity.
```

---

## 3. AI Video Generatorlar uchun Master Prompt
*(Kling 2.1 / 3.0, Google Veo 3, Runway Gen-4, Higgsfield — **First Frame + Last Frame** rejimida ishlating)*

### Master Prompt (Positive)
```text
Ultra-clean commercial 3D mechanical exploded-view product animation of a single red-and-gold BaBylissPRO FX870 hair clipper floating in zero gravity against a pure pitch-black void (#000000).
0s–2s: The fully assembled clipper floats horizontally in crisp studio rim light.
2s–6s: Smooth precision disassembly — the gold end cap, blade screws, gold taper lever, diamond-knurled red sleeve, and the SINGLE glossy red front housing glide smoothly apart along curved mechanical axes, revealing the copper-wound motor, green PCB, steel spring, and blue lithium battery inside. Every component maintains rigid solid metal and plastic geometry without bending or duplicating.
6s–9s: All components hover weightlessly in a balanced spacious constellation with subtle slow parallax rotation; every single detail remains fully inside the frame.
9s–14s: Reverse-order magnetic reassembly — internal battery, PCB, motor, chassis, and blades slide back into precise alignment first, then the knurled red sleeve, the single glossy red front housing, taper lever, and gold end cap lock seamlessly shut into the exact assembled clipper.
60fps smooth easing, luxury macro lighting, zero camera shake, pure black background.
```

### Negative Prompt (Majburiy cheklovlar)
```text
human hands, fingers, arm, person holding product, duplicate red housing, two top covers, extra floating screws, morphing metal, melting parts, sudden jump cut, teleporting parts, white background, studio floor, cast shadow on floor, smoke, sparks, depth-of-field blur, watermark, text, logo overlay, cropped edges.
```

---

## 4. Saytning Background Scroll Animatsiyasi uchun Texnik Prompt (`gsap-scrolltrigger`)

```text
Saytning orqa fonida (`position: fixed; inset: 0; z-index: 0; pointer-events: none`) BaBylissPRO mashinkasining scroll bilan boshqariladigan 60 FPS sochilib-yig'ilish animatsiyasini quring.

Qat'iy unumdorlik va sifat qoidalari:
1. Og'ir MP4 videoni `<video>.currentTime` orqali scroll'ga bog'lamang (GOP kadr qidiruvi mobil brauzerlarda qotadi). Buning o'rniga toza qora fondan ajratilgan 20 ta shaffof WebP detal qatlamini (`layers.json` + `1x` / `05x` to'plamlari, jami ~319 KB) sahifa yuklanganda `createImageBitmap()` orqali GPU xotirasiga oldindan ochib oling.
2. Rasmiy `gsap-scrolltrigger` skill qoidalariga amal qiling:
   - `gsap.registerPlugin(ScrollTrigger)` bir marta chaqirilsin.
   - Har bir sahifa bo'limiga (`[data-clipper-state]`) aniq kadr holati biriktirilsin:
     * 1-sahifa (Hero) -> `yigilgan` (0% — mashinka butun va jips)
     * 2-sahifa (Faktlar) -> `ochilish` (qulf, vintlar va old tig' bo'shalishi)
     * 3-sahifa (Ustalar) -> `texnik` (20 ta detalning tartibli muhandislik chizmasi)
     * 4-sahifa (Onlayn do'kon) -> `sochilgan` + `sochilgan2` (ekran bo'ylab chuqur parallaks va sekin orbita)
     * 5-sahifa (Qanday ishlaydi) -> `yigilish` (ichki detallar oldin kiruvchi teskari yig'ilish)
     * 6-sahifa (Yakun / Footer) -> `yakun` (100% qayta yig'ilgan tayyor mashinka)
   - Scroll pozitsiyalari faqat `ScrollTrigger` ning `onRefresh` hodisasida o'lchansin; scroll paytida DOM'dan `offsetTop` yoki `getBoundingClientRect` o'qilmasin.
   - `ease: "none"` va `scrub: 0.48` (mobil ekranda `0.25`) qo'llansin.
   - Canvas ustidagi kartochkalarda `backdrop-filter: blur()` ishlatilmasin (yarim shaffof to'q sirt `rgba(18,24,36,0.84)` va `1px` chiziq yetarli — shunda 60 FPS tushmaydi).
   - Tik telefon ekranlarida (`portrait`) sahna avtomatik +90° burilib, mashinka ekran bo'ylab vertikal joylashsin.
```
