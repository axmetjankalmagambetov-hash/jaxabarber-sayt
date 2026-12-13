"""Cut the clean clipper renders into layers for the scroll "portlash" (exploded view) animation.

    python tools/clipper_layers.py            (system Python: needs numpy + scipy + Pillow)

Sources (web/portlash/manba/, made with Nano Banana from the owner's photos of his red-and-gold clipper, all on
pure black so the matte is exact and the layers meet the page black with no fringe):
    yigilgan.jpg   the assembled clipper, side view, ~1200 px long: the OUTER parts are cut from it, so the assembled
                   state on the page is this photo, pixel for pixel
    portlash.jpg   the exploded view: the INNER parts (motor, board, battery, blade set, screws, chassis) come from it

Every part exists exactly once (the old video showed two top housings, a hand and loose bits; owner, 2026-12-12).
Output: web/portlash/qatlamlar/{1x,05x}/<id>.webp (alpha) + web/portlash/qatlamlar/layers.json.
Coordinates in layers.json are pixels of yigilgan.jpg, relative to the assembled clipper's centre.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "web" / "portlash" / "manba"
OUT = ROOT / "web" / "portlash" / "qatlamlar"
CENTER = (675.0, 413.0)       # centre of the assembled clipper in yigilgan.jpg (x 75..1275, y 228..599)
K = 2.24                      # portlash.jpg -> yigilgan.jpg scale (front housing 220 px -> 493 px)


def matte(rgb: np.ndarray) -> np.ndarray:
    """Clean noise-free alpha from a pure black background (ignores JPEG dark noise <= 13)."""
    mx = rgb.max(axis=2).astype(np.float32)
    core = ndi.binary_opening(mx > 16, iterations=1)
    core = ndi.binary_fill_holes(ndi.binary_closing(core, iterations=2))
    keep = ndi.binary_dilation(core, iterations=2)
    soft = np.clip((mx - 12.0) / 18.0, 0.0, 1.0) * keep
    solid = ndi.binary_erosion(core, iterations=2)
    return np.maximum(soft, solid.astype(np.float32))


def rgba(rgb: np.ndarray, alpha: np.ndarray) -> Image.Image:
    """Un-premultiply (edge pixels were blended with black) so the layer composites back to the same colour."""
    a = alpha[..., None]
    col = np.where(a > 0.04, rgb.astype(np.float32) / np.maximum(a, 0.04), 0)
    out = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def poly_mask(size, polys, feather=0.8):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon(p, fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(feather)), dtype=np.float32) / 255.0


def sharpen_rgba(img: Image.Image, radius=1.4, percent=85, threshold=2) -> Image.Image:
    r, g, b, al = img.split()
    rgb = Image.merge("RGB", (r, g, b)).filter(
        ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold)
    )
    return Image.merge("RGBA", (*rgb.split(), al))


def trim(img: Image.Image, pad=3):
    box = img.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(img.width, x1 + pad), min(img.height, y1 + pad)
    return img.crop((x0, y0, x1, y1)), (x0, y0, x1, y1)


# ---- outer parts: cut from the assembled photo along the product's own seams --------------------------------------
W, H = 1344, 756
TONGUE = [(631, 293), (660, 297), (700, 307), (750, 323), (795, 340), (822, 358), (829, 386),
          (822, 414), (795, 432), (750, 449), (700, 465), (660, 476), (631, 481)]  # glossy V tongue + gold switch
SEAM = 631                                              # housing | knurled sleeve
TEETH = 138                                             # blade teeth | housing front
CAP_POLY = [(1213, 238), (1220, 265), (1226, 300), (1229, 340), (1230, 376),
            (1229, 415), (1226, 450), (1220, 485), (1212, 512), (W, 512), (W, 238)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


LEVER = [(225, 520), (316, 520), (322, 528), (370, 528), (375, 542), (530, 542), (530, H), (225, H)]
OUTER = {  # name -> (polygons added, polygons cut away)
    "tig": ([rect(0, 0, TEETH, H)], []),
    "richag": ([LEVER], []),
    "korpus": ([rect(TEETH, 0, SEAM, H), TONGUE], [LEVER]),
    "gilza": ([rect(SEAM, 0, 1232, H)], [TONGUE, CAP_POLY]),
    "qopqoq": ([CAP_POLY], []),
}

# ---- inner parts: components of the exploded render (bbox in portlash.jpg) and where they sit when assembled ------
# home = centre in yigilgan.jpg pixels (hidden under the shell when assembled); scale 1 = K
INNER = {
    "taroq":       ((65, 319, 158, 441), (107, 380)),     # gold comb blade (face on); flips into the edge-on teeth
    "pichoq":      ((174, 328, 235, 430), (220, 380)),    # silver cutting blade
    "karetka":     ((246, 334, 297, 424), (275, 380)),    # white blade carrier
    "prujina":     ((304, 327, 372, 435), (335, 380)),    # tension spring
    "motor":       ((606, 341, 730, 416), (470, 382)),
    "plata":       ((739, 343, 910, 415), (760, 380)),    # circuit board with wires
    "batareya":    ((916, 354, 1064, 403), (965, 380)),
    "shassi":      ((568, 449, 901, 552), (760, 382)),    # inner chassis / back shell
    "vint1":       ((25, 333, 55, 354), (165, 305)),      # blade screws
    "vint2":       ((25, 407, 55, 428), (165, 465)),
    "richag_vint": ((424, 180, 450, 219), (272, 505)),    # taper lever screw
    "shayba1":     ((423, 225, 451, 238), (272, 505)),
    "shayba2":     ((422, 291, 454, 304), (272, 505)),
    "vint3":       ((1250, 332, 1272, 346), (1205, 325)), # end cap screws
    "vint4":       ((1252, 413, 1274, 426), (1205, 445)),
}

# draw order (low = behind) and the order parts leave the clipper (0 first)
Z = ["shassi", "batareya", "plata", "motor", "prujina", "karetka", "pichoq", "taroq", "vint1", "vint2",
     "richag_vint", "shayba1", "shayba2", "vint3", "vint4", "gilza", "qopqoq", "korpus", "richag", "tig"]
ORDER = {
    "vint1": 0.00, "vint2": 0.00, "vint3": 0.00, "vint4": 0.00, "qopqoq": 0.05,
    "tig": 0.15, "taroq": 0.15, "richag_vint": 0.18, "shayba1": 0.20, "shayba2": 0.20, "richag": 0.22,
    "korpus": 0.32, "gilza": 0.36, "shassi": 0.40,
    "pichoq": 0.48, "karetka": 0.52, "prujina": 0.56,
    "motor": 0.70, "plata": 0.66, "batareya": 0.60,
}
FLIP = {"tig": "edge", "taroq": "face"}       # one blade, seen edge on when assembled and face on when apart


def save(name, img, parts, home, kind):
    for folder, f in (("1x", 1.0), ("05x", 0.5)):
        d = OUT / folder
        d.mkdir(parents=True, exist_ok=True)
        im = img if f == 1 else img.resize((max(1, round(img.width * f)), max(1, round(img.height * f))),
                                           Image.LANCZOS)
        im.save(d / f"{name}.webp", "WEBP", quality=97, method=6, alpha_quality=100)
    parts.append({"id": name, "w": img.width, "h": img.height,
                  "home": [round(home[0] - CENTER[0], 1), round(home[1] - CENTER[1], 1)],
                  "z": Z.index(name), "order": ORDER[name], "kind": kind, "flip": FLIP.get(name)})


def main():
    parts = []
    a_rgb = np.asarray(Image.open(SRC / "yigilgan.jpg").convert("RGB"))
    assert a_rgb.shape[:2] == (H, W), a_rgb.shape
    a_alpha = matte(a_rgb)
    for name, (add, cut) in OUTER.items():
        m = poly_mask((W, H), add)
        if cut:
            m = np.clip(m - poly_mask((W, H), cut), 0, 1)
        raw, (x0, y0, x1, y1) = trim(rgba(a_rgb, a_alpha * m))
        img = sharpen_rgba(raw, radius=1.2, percent=65, threshold=2)
        save(name, img, parts, ((x0 + x1) / 2, (y0 + y1) / 2), "outer")

    e_rgb = np.asarray(Image.open(SRC / "portlash.jpg").convert("RGB"))
    e_alpha = matte(e_rgb)
    lab, _ = ndi.label(e_alpha > 0.05)
    for name, ((x0, y0, x1, y1), home) in INNER.items():
        pad = 3
        sl = (slice(y0 - pad, y1 + pad), slice(x0 - pad, x1 + pad))
        ids, counts = np.unique(lab[y0:y1, x0:x1][lab[y0:y1, x0:x1] > 0], return_counts=True)
        keep = np.isin(lab[sl], ids[counts >= max(8, counts.max() * 0.02)])   # only this part, no neighbours
        alpha = e_alpha[sl] * ndi.binary_dilation(keep, iterations=2)
        small = rgba(e_rgb[sl], alpha)
        big = small.resize((round(small.width * K), round(small.height * K)), Image.LANCZOS)
        img, _ = trim(sharpen_rgba(big, radius=1.8, percent=115, threshold=2))
        save(name, img, parts, home, "inner")

    parts.sort(key=lambda p: p["z"])
    meta = {"source": "web/portlash/manba (Nano Banana, 2026-12-12)", "unit": "px of yigilgan.jpg",
            "length": 1200, "height": 372, "parts": parts}
    (OUT / "layers.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(parts), "layers ->", OUT)


if __name__ == "__main__":
    main()
