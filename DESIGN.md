# DESIGN.md: Jaxa Barber, "Fade" redesign (2026-12-10)

Made with the `/awwwards` skill. The owner picked concept A out of three on 2026-12-10.
Owner rules from CLAUDE.md still apply: palette A, the real clipper frames, no logo work, no new
purchases, sample data stays tagged.

## Brief
- Subject: Jaxa, a barber in Nukus, 10 years in the trade, owner of the Jaxa Barber salon.
- Audience: men and parents in Nukus who book from a phone, in Uzbek, Karakalpak or Russian.
- Job: get booked through the Telegram bot. Every section ends one tap from booking.
- Assets: the real red-and-gold clipper (120 frames cut from a video), data.json. No photos of
  the work yet, so none are invented: the Instagram link stands in until the owner adds some.
- Scale: a local service site. It gets craft in type, layout and motion, but no loader and no
  WebGL. The clipper canvas is already the spectacle.

## Concepts (scored O / F / Fe / P, P lower is better)
| | Idea | Anchor | Score |
|---|---|---|---|
| **A. Fade** (picked) | The page is one skin fade: the name gets its fade as the clipper passes, and every section is cut clean | the master's own clipper and the fade, the cut he does most | 4 / 5 / 4 / 3 |
| B. 45 minutes | The page is one appointment from 00:00 to 45:00 | the real service minutes in data.json | 4 / 4 / 5 / 3 |
| C. Queue ticket | Booking is a ticket torn from the Navbat roll | the platform's name | 3 / 4 / 4 / 4 |

A fits best and has the strongest single image. From B we take one detail: each service shows
its real length as a line, so the minutes become a shape.

## Concept card
```
Idea:        The site is a fade haircut. The clipper passes over the name and leaves a fade;
             every section below starts with a clean cut.
Metaphor:    a barber's chair: before, the pass of the clipper, after.
Signature:   the hero name. Scrolling the hero runs the clipper frames and, on the same number,
             opens thin gaps between the lower bands of the name, widest at the bottom, like a
             skin fade. Transform only (bands are aria-hidden copies clipped to a strip).
Emotion:     first 3 seconds: a clean, sharp, confident shop. Red light on black.
Motion verb: "one clean pass": things are revealed left to right by a straight edge (clip-path),
             fast in, slow out, never bouncing.
Screenshot:  the clipper mid-pass beside the name, its lower half already faded into lines.
```

## System
- **Palette** (palette A, unchanged): ground `#0a0a0b`, ink `#f7f7f8`, muted `#b4b4bc`
  (11.5:1 on ground), line `rgba(255,255,255,.12)`, accent `#e5243b` (fills, the cut line),
  accent text `#ff5a6a` (6.3:1 on ground), curtain `#e5243b`. Sample tag keeps the old brass
  `#c8a26a` (owner's rule). No glass, no blur.
- **Type**: Unbounded 600/800 for display (wide, it reads as a shop sign), Onest 400/500/600 for
  everything else (it has Uzbek and Karakalpak letters; Golos Text adds Ǵ ǵ). Fluid scale:
  display `clamp(56px, 11vw, 188px)` leading .86 tracking -.045em; h2 `clamp(34px, 5.4vw, 76px)`
  leading .95 tracking -.03em; body 17px/1.55; small UI 13 to 14px. Numbers tabular.
- **Grid**: 12 columns, gutter `clamp(16px, 2.4vw, 32px)`, margin `clamp(16px, 5vw, 72px)`.
  Three hang lines: col 1 (headings), col 5 (body), col 9 (actions, prices).
- **Rhythm**: the fade runs down the page. Sections near the top are dense and tall, sections
  near the end are shorter and cleaner (padding moods: 160, 128, 96, 72 px on desktop).
- **Shape**: one radius rule: 999px for pills and buttons, 0 for everything else. No cards.
- **Motion**: one ease `cubic-bezier(.16,1,.3,1)`, 700 ms for headings, 450 ms for small UI,
  stagger 40 ms. Headings and section cut lines reveal with clip-path left to right.
  Hover: buttons flood red from the left (the pass), nav and text links draw a cut line under
  the word, service rows run their red length line. Reduced motion: no scrub, no reveals,
  the fade is shown finished.
- **Idle**: the clipper rocks slightly at rest (existing renderer, off under reduced motion).

## Composition (each section its own family)
```
HERO (poster)        | J A X A          [clipper  ] |   name bands fade on scroll
                     | B A R B E R      [  frames ] |   beats in the left column only
                     | ★ 4.9  [Telegram orqali →]   |
FACTS (data)         | 10 yil ───── 1 240 ───── 4.9 |   big tabular numbers on one cut line
ABOUT (statement)    | Usta haqida                  |
                     |        bio set large, 8 cols |   chips + Instagram line under it
SERVICES (index)     | Soç oliş   ────────── 45 daq   60 000 söm  [Yozilish] |  full width rows
HOW (staircase)      | 1 ...                        |   three steps stepping down like a fade
                     |      2 ...                   |
                     |           3 ...              |
REVIEWS (wall)       | big quote left / quote right offset / quote left
RULES (list)         | questions as full-width rows (details/summary)
PLACE (pair)         | hours table      | address, route, map (with a text fallback)
FINAL (footer)       | the name, finished fade, one big booking button, profiles
404                  | the name fully cut away: "Bu sahifa qirqib tashlangan"
```

## Genericness test
- A generic model lands on "dark barber site, gold accents, glass cards over a photo". Changed:
  no cards at all, the concept lives in the name and the cut lines, not in a background.
- A generic hero centres the name over a blob. Changed: left-hung name, clipper on its own column.
- Generic services are a card grid. Changed: an index list where each row carries its real length.

## Still is a decision
The page itself does not move at rest except the clipper's slow rocking (the concept object).
