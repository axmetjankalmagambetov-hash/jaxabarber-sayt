# JaxaBarber: mashinka telefonda surganda silliq aylansin — reja va prompt, 2026-11-14

Egasi: "Barchasi zo'r, lekin mashinkaning animatsiyasi telefonda surganda qotib harakatlanyapti."
Yuqorida qisqa reja (o'zbekcha), pastda Claude uchun prompt (inglizcha).

## Nima uchun qotadi (kodga qarab topildi, telefonda hali o'lchanmagan)

| # | Sabab | Qayerda |
|---|---|---|
| 1 | **Barmoq va qiyalik mashinkani tortadi.** Surayotganda barmoq ekran bo'ylab yuradi, mashinka uning ortidan siljiydi va buriladi; qo'l qimirlashi (giroskop) ham tebratadi. Sahifa bir tomonga, mashinka boshqa tomonga harakatlanadi | `static/touch.js` (touchmove, deviceorientation) → `clipper.js` `leanX * 14`, `leanY * 10`, `leanX * 0.05` |
| 2 | **Prujina orqaga qaytadi.** Mashinka surishdan orqada qoladi, to'xtaganda o'tib ketib qaytadi; tez-tez surganda oldinga-orqaga silkinadi | `clipper.js` `tick()`: `velocity += (target - current) * 0.075; velocity *= 0.72` |
| 3 | **Tez surganda xira kadr.** Telefonda faqat ~38 ta tiniq kadr tayyor turadi; qolganida 330 px'lik xira nusxa chiqadi, keyin tiniqlashadi | `clipper.js` `plan()`, `refill()`, `frameAt()` |
| 4 | **Kadr kam.** 120 kadr 3 ekranga (har ~20 px'da bitta); sekin surganda zinapoyadek | `.js .track { height: 300vh }` |

## Reja

1. **O'lchash:** `?fps=1` bilan telefonda ekran burchagida kadr tezligi, tushib qolgan kadrlar va xira kadrlar soni
   ko'rinadi. Siz skrinshot yuborasiz, natijani raqam bilan ko'ramiz (oldin va keyin).
2. **Surish paytida barmoq va qiyalik effektini o'chirish.** Qiyalik faqat sahifa tinch turganda, juda yumshoq ishlaydi.
3. **Prujina o'rniga silliq "yetib olish".** Orqaga qaytish yo'q, tezlik chegaralangan. Barmoq qanday surmasin,
   mashinka bir tekis aylanadi.
4. **Xira kadr yo'q.** Telefon uchun ekranga mos alohida kadrlar to'plami tayyorlanadi va iloji boricha hammasi
   oldindan ochib qo'yiladi. Kuchsiz telefonda eng yaqin tiniq kadr ko'rsatiladi, xira nusxa emas.
5. **Solishtirish:** bir muddat `?harakat=eski` manzili eski harakatni ko'rsatadi, siz ikkalasini telefonda
   solishtirasiz. Keyin eskisi olib tashlanadi.
6. **Agar baribir yetmasa (2-bosqich):** kadrlar o'rniga mashinkani telefonning o'z video dekoderi bilan aylantirish.

Saytga chiqarish faqat sizning ruxsatingiz bilan.

---

## Prompt (for Claude)

Work in `D:\Proyektler\Barbershop\JaxaBarber_sayt` (read `CLAUDE.md` first; `promptlar/JAXABARBER-TUZATISH-PROMPT.md`
P0 describes the current renderer). The site is live at https://jaxabarber.vercel.app with the hidden editor; every
deploy is `python build.py jaxabarber --editor` then `cd dist/jaxabarber && npx vercel deploy --prod --yes`, and only
after the owner's explicit OK. The owner tests on a real Android phone (Samsung) and judges by eye; talk to him in
short plain Uzbek.

### Problem

On phones the clipper moves jerkily while the page is swiped. Desktop is fine. The renderer is `static/clipper.js`
(Worker + OffscreenCanvas, decoded ImageBitmaps only); `static/motion.js` posts the scroll progress; `static/touch.js`
posts a lean from the finger and the phone tilt.

Causes found in the code (confirm each with measurements before and after; do not trust this list blindly):

1. **The lean fights the scroll.** `touch.js` turns `touchmove` (finger x/y) and `deviceorientation` into a lean,
   `clipper.js` moves the clipper by `leanX * 14` / `leanY * 10` px and rotates it by `leanX * 0.05` rad. During a
   vertical swipe the finger's y and the hand's shake move the clipper against the page.
2. **An under-damped spring** in `tick()` (`velocity += (target - current) * 0.075; velocity *= 0.72`) lags, overshoots
   and swings back; with an uneven finger (and momentum scrolling) it oscillates.
3. **Blurry fallback frames.** On phones the sharp window holds ~38 frames (`plan()`: 120 MB budget minus all previews
   at ~330 px); a fast swipe walks past the window and `frameAt()` falls back to the 330 px preview, then the sharp
   frame pops in: a visible jump in sharpness.
4. **Coarse sampling.** 120 frames over a 300vh hero on phones = a new frame every ~20 px of scroll.

### Required work, in this order

**M0. Measure first (keep the tool).**
- `?fps=1` adds a small overlay (top-left, monospace, pointer-events none, only with the parameter): display fps,
  dropped frames per second (a frame longer than 1.5 × the median), the share of drawn frames that were a fallback
  (preview or a neighbour instead of the wanted sharp frame), sharp frames decoded / total, estimated decoded MB, and
  the renderer (worker / main). The worker posts these numbers once per second; nothing is computed when the
  parameter is absent.
- Ask the owner for a screenshot of the overlay on his phone after 3 fast and 3 slow swipes through the hero and the
  page, before any change (he opens `https://jaxabarber.vercel.app/?fps=1` once this part alone is deployed with his OK),
  and again after the fix. Report both numbers.

**M1. No lean while the page moves.**
- While the page is scrolling (from the first scroll event until 300 ms after the last one) and while a finger is
  down, the lean target is 0 and the clipper eases back to centre.
- Finger lean: drop it on phones (a finger on a phone means scrolling, not pointing).
- Tilt (Android only): keep it only at rest, low-pass filtered (a time constant of ~400 ms), with a dead zone of
  ±2°, max ±3° rotation and ±6 px offset; ignore it entirely while scrolling.
- Desktop pointer lean stays as it is.

**M2. A smooth follow instead of the spring.**
- Replace the spring with a critically damped follow in frame units: `current` moves toward `target` with an
  exponential approach (time constant ~120 ms on phones, framerate independent: use the real `dt`), with no overshoot,
  and a speed cap (e.g. 90 frames/s on phones) so a flick plays the frames out evenly instead of skipping.
- Keep the gentle "settle" feel when the finger stops only if it does not overshoot.
- Make the hero a little longer on phones if the measurements show stepping (e.g. 300vh -> 340vh) so a frame
  covers fewer pixels; keep the beats where they are relative to the progress.
- Keep idle rocking (the owner liked it) but start it only after 1.5 s of rest, as now.

**M3. No blurry frames while swiping.**
- Add a phone frame set made for the drawn size: `tools/video_to_frames.py` gets a `p` set (~560 px, WebP, same
  page-black background and feathered edges). Update the frame-budget test (`p` <= 2.0 MB per format).
- On phones decode the WHOLE `p` set once (as ImageBitmaps, in the worker) when the device can afford it:
  `navigator.deviceMemory >= 4` (or unknown) -> all 120 frames (~150 MB); otherwise a window of 48 around the position,
  prefetched in the scroll direction by the current speed. Start decoding the `p` frames right after the first
  preview frames, nearest to the start of the hero first.
- `frameAt(i)`: prefer the nearest SHARP frame within ±2 over the exact preview frame; use the preview only when no
  sharp frame is that close. Never block on decoding.
- Laptops keep the current `m` / `d` behaviour.

**M4. A/B for the owner, then clean up.**
- `?harakat=eski` keeps the old spring and lean for one round so he can compare on the same phone; after his verdict
  remove the old path and the parameter.

**M5 (only if M1-M3 do not reach the targets). Video instead of images on phones.**
- Encode the clipper as an all-intra (every frame a keyframe) H.264 MP4 and VP9 WebM at ~560 px with the page-black
  background, and drive it from the worker with WebCodecs `VideoDecoder` (decode all frames once into ImageBitmaps or
  VideoFrames), or as a fallback a `<video>` element seeked by `currentTime` with `requestVideoFrameCallback`. Measure
  against M3 and keep the faster one. Do not buy or generate anything new: use `ustalar/jaxabarber/video/mashinka-higgsfield.mp4`.

### Targets (on the owner's phone, with `?fps=1`)
- 55-60 fps while swiping, under 2 % dropped frames, under 1 % fallback frames after the first 3 s.
- No visible move of the clipper against the swipe direction; no overshoot when the finger stops.
- Desktop unchanged (check 1440 px and 1920 px).

### Tests to add or update
- The renderer follow is critically damped: a unit test of the follow function in Node (or a small pure function
  copied into a test via Python's `subprocess` + `node`, if Node is available; otherwise a Python port of the formula)
  shows no overshoot for a step and for a fast ramp, and the speed cap holds.
- `touch.js` sends no lean while scrolling (static check: the lean is gated by the scrolling state), and there is no
  `touchmove` lean on phones.
- The `p` frame set exists for every frame and fits its budget; `?fps=1` code paths do nothing without the parameter.
- Keep all current tests green (`.venv/Scripts/python -m pytest -q`).

### Report
- Append a short Uzbek section to `HISOBOT.md`: what changed, the before/after numbers from his phone, how to open
  `?fps=1` and `?harakat=eski`. Keep `CLAUDE.md` short (one line about the follow, the `p` set and `?fps=1`).
- Ask for the OK before every deploy; build with `--editor`.
