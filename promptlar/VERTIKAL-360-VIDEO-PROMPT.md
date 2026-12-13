# Vertikal 360° Mashinka — Video Tahrirlash va 60 FPS Scroll-Background Promptlari (2026-12-13)

Yuklangan vertikal video (`gemini_generated_video.mp4`) asosida yaratilgan tahrirlash va 60 FPS scroll-background promptlari (`gsap-scrolltrigger`, `animation-vocabulary` va `ui-ux-pro-max` skillari asosida).

## 1. 180° Orqa Ko'rinish + 2 ta Boltli Tayanch Kadr Prompti (Nano Banana / Gemini Image)
```text
Generate the exact 180-degree rear view (back side) of the vertical exploded red-and-gold BaBylissPRO hair clipper against a pure flat solid pitch-black (#000000) background, zero vignette, zero floor:
- Far LEFT: rear red housing seen from its smooth glossy curved outer back.
- Inner LEFT: blue cylindrical Li-ion battery, steel coil spring below, silver L-bracket above.
- Exact CENTER: matte-black vertical internal chassis rear view with gold fade blade rear, gold taper lever on right, copper DC motor, and bottom gold cylindrical end cap.
- Far RIGHT: front red housing seen from its hollow inner red cavity.
- TOP BOLTS: Strictly ONLY TWO gold bolts total (1 above left shell, 1 above right shell — NOT 4).
Crisp 8K metallic rim lighting, balanced medium shot (55%–60% frame height).
```

## 2. AI Video Generator Master Prompti (Veo 3 / Kling / Runway)
```text
Ultra-clean 8K 60fps commercial 3D mechanical product animation of a single cordless red-and-gold BaBylissPRO hair clipper standing strictly VERTICAL in the exact center against a pure flat solid pitch-black void (#000000), balanced MEDIUM studio shot (58% frame height, not too close, not too far).
- 0.0s–1.0s: Fully assembled vertical clipper centered at rest.
- 1.0s–4.0s (Sequential Left/Right Staggered Disassembly): First the upper/front glossy red cover glides LEFT; next the lower/rear red cover glides RIGHT; next strictly ONLY TWO gold bolts at the top unscrew (1 top-LEFT, 1 top-RIGHT); then bottom gold cap drops down while internal blue Li-ion battery, silver L-bracket, and steel coil spring glide sequentially RIGHT.
- 4.0s–7.0s (Full 360° Turntable Rotation): The entire exploded vertical assembly rotates a full continuous 360 degrees (0° -> 90° -> 180° -> 270° -> 360°) around the central vertical Y-axis with rigid metallic reflections and zero morphing.
- 7.0s–10.0s (Strict Reverse Sequential Reassembly): Internal parts return first, then the 2 top bolts, then rear right shell, then front left shell locking seamlessly into the exact assembled vertical clipper.
```

### Negative Prompt
```text
4 top screws, four bolts, extra floating screws, simultaneous explosion, partial 90 degree turn, close-up crop, tiny distant object, red vignette, studio floor, human hands, duplicate red housing, morphing parts, jump cut, blur, watermark.
```

## 3. Loyihada Bajarilgan Natija
- **Detallarni ajratish:** `tools/extract_vertikal_360_parts.py` -> 9 ta detal × 8 burchak (`0°, 30°, 60°, 90°, 180°, 270°, 300°, 330°`) + yig'ilgan kadr (`web/portlash/vertikal360/qatlamlar/{1x,05x}/`, jami `708 KB` / `260 KB`). Ustki qismda qat'iy **2 ta oltin bolt** (`bolt_chap`, `bolt_ong`).
- **Tahrirlangan 60 FPS videolar (`tools/render_vertikal_360_video.py`):**
  - `web/portlash/video/vertikal-360-1080p.mp4` (`1920×1080`, 60 FPS)
  - `web/portlash/video/vertikal-360-telefon.mp4` (`1080×1920`, 60 FPS)
- **Saytning 60 FPS scroll-background dvigateli (`web/portlash/portlash.js`, `index.html`, `holatlar.json`):**
  - `GSAP ScrollTrigger` (`ease: "none"`, `scrub: 0.36` / mobil `0.22`, scroll paytida 0 ta DOM layout o'qish, `createImageBitmap` GPU qatlamlari) orqali markazda o'rtacha masofada qotmasdan ishlaydi.
