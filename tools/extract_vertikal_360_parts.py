"""Extract clean multi-angle RGBA parts from the user's vertical clipper video + 180° rear reference.

    python tools/extract_vertikal_360_parts.py

Rules implemented from the user's brief:
  - Strictly vertical upright clipper centered in frame
  - Strictly ONLY 2 gold bolts at the top (the 2 extra bolts are completely omitted)
  - Clean radial-glow background removal (pure alpha, zero red fringe)
  - 5 real viewing angles per part: 0°, 30°, 60°, 90° (from the video) + 180° (Nano Banana rear reference)
    plus exact geometric 270°/300°/330° mirrors generated cleanly for full 360° turntable rotation
  - Outputs:
      web/portlash/vertikal360/qatlamlar/{1x,05x}/<part>_<angle>.webp
      web/portlash/vertikal360/qatlamlar/manifest.json
"""
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = ROOT / "web" / "portlash" / "vertikal360"
OUT_LAYERS = OUT_ROOT / "qatlamlar"
OUT_MANBA = OUT_ROOT / "manba"

SCRATCH_FRAMES = Path(
    r"C:/Users/AXMET/.gemini/antigravity/brain/c1a90599-3516-4b32-9761-36f967b16016/scratch/all_frames"
)
BACK_180_SRC = Path(
    r"C:/Users/AXMET/.gemini/antigravity/brain/c1a90599-3516-4b32-9761-36f967b16016/clipper_back_180_1797143411886.jpg"
)
VIDEO_SRC = Path(
    r"C:/Users/AXMET/.gemini/antigravity/brain/c1a90599-3516-4b32-9761-36f967b16016/.user_uploaded/media_1797142577258_59b73505.mp4"
)
SCRATCH_CHECK = Path(
    r"C:/Users/AXMET/.gemini/antigravity/brain/c1a90599-3516-4b32-9761-36f967b16016/scratch/parts_check.png"
)

# Reference canvas center (1280x720 video space)
REF_W, REF_H = 1280, 720
REF_CX, REF_CY = 640.0, 368.0


def fit_radial_bg(f0: np.ndarray) -> np.ndarray:
    """Fit the smooth red radial glow background from the empty regions of frame 1."""
    h, w, _ = f0.shape
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot(xx - w / 2.0, yy - h / 2.0)
    # Include empty waist regions (x < 568 or x > 712 when y > 330) so r=70..130 peak glow is measured accurately
    pure_bg = (
        (xx < 505)
        | (xx > 775)
        | (yy < 60)
        | (yy > 670)
        | ((yy > 335) & ((xx < 568) | (xx > 712)))
    )
    r_s = rr[pure_bg]
    bg = np.zeros_like(f0, dtype=np.float32)
    bins = np.linspace(0, 750, 76)
    for c in range(3):
        v_s = f0[:, :, c][pure_bg]
        rx, ry = [], []
        for i in range(len(bins) - 1):
            m = (r_s >= bins[i]) & (r_s < bins[i + 1])
            if m.sum() > 35:
                rx.append(0.5 * (bins[i] + bins[i + 1]))
                ry.append(np.median(v_s[m]))
        rx, ry = np.array(rx), np.array(ry)
        b = float(np.percentile(ry[-10:], 50))
        valid = (ry - b) > 1.5
        if valid.sum() >= 3:
            slope, intercept = np.polyfit(rx[valid] ** 2, np.log(ry[valid] - b), 1)
            bg[:, :, c] = np.clip(np.exp(intercept) * np.exp(slope * (rr ** 2)) + b, 0, 255)
        else:
            bg[:, :, c] = b
    return bg


def clean_matte_video(
    roi_rgb: np.ndarray,
    roi_bg: np.ndarray,
    fill_holes: bool = True,
    close_iter: int = 2,
    thresh_lo: float = 14.0,
    thresh_hi: float = 28.0,
    keep_dark_neutral: bool = False,
    suppress_red_glow: bool = False,
) -> Image.Image:
    """Extract crisp anti-aliased RGBA from a video ROI against its radial red background."""
    diff = np.linalg.norm(roi_rgb - roi_bg, axis=2)

    # Dark matte-black plastic parts (chassis/blade housing) are neutral gray/black while bg is reddish
    if keep_dark_neutral:
        redness_bg = roi_bg[:, :, 0] - 0.5 * (roi_bg[:, :, 1] + roi_bg[:, :, 2])
        redness_px = roi_rgb[:, :, 0] - 0.5 * (roi_rgb[:, :, 1] + roi_rgb[:, :, 2])
        # A dark pixel that is much LESS red than the radial glow behind it belongs to the black chassis!
        neutral_boost = np.clip((redness_bg - redness_px - 2.5) * 2.8, 0.0, 50.0)
        score = np.maximum(diff, neutral_boost)
    elif suppress_red_glow:
        # Suppress faint residual red background glow around the central assembled silhouette
        glow_like = (roi_rgb[:, :, 0] < 78) & (roi_rgb[:, :, 1] < 32) & (roi_rgb[:, :, 2] < 32)
        score = np.where(glow_like, diff * 0.45, diff)
    else:
        # For outer red shells, lower threshold gently so dark-red metallic reflections stay 100% solid
        score = diff + np.clip(roi_rgb[:, :, 0] - 32.0, 0.0, 22.0) * 0.65

    core = score > thresh_hi
    core = ndi.binary_opening(core, iterations=1)
    if close_iter > 0:
        core = ndi.binary_closing(core, iterations=close_iter)
    if fill_holes:
        core = ndi.binary_fill_holes(core)

    # Keep only significant connected components (removes tiny dust)
    lbl, n = ndi.label(core)
    if n > 1:
        sizes = ndi.sum(core, lbl, range(1, n + 1))
        max_sz = max(sizes)
        keep_ids = [i + 1 for i, s in enumerate(sizes) if s >= max(35, max_sz * 0.012)]
        core = np.isin(lbl, keep_ids)

    # Soft anti-aliased edge ramp around core
    ring = ndi.binary_dilation(core, iterations=2)
    soft = np.clip((score - thresh_lo) / max(1.0, thresh_hi - thresh_lo), 0.0, 1.0) * ring
    inner = ndi.binary_erosion(core, iterations=1)
    alpha = np.maximum(soft, inner.astype(np.float32))
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (3, 3), 0.55)
    alpha = np.clip(alpha, 0.0, 1.0)
    alpha[alpha < 0.03] = 0.0

    # Decontaminate edge pixels from the radial red glow background
    a3 = alpha[..., None]
    decontam = np.where(
        a3 > 0.08,
        (roi_rgb - (1.0 - a3) * roi_bg) / np.maximum(a3, 0.08),
        0.0,
    )
    decontam = np.clip(decontam, 0.0, 255.0)
    out = np.dstack([decontam, alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def clean_matte_black(roi_rgb: np.ndarray, fill_holes: bool = True, close_iter: int = 2) -> Image.Image:
    """Extract crisp anti-aliased RGBA from pure pitch-black (#000000) Nano Banana render."""
    mx = roi_rgb.max(axis=2).astype(np.float32)
    core = mx > 18.0
    core = ndi.binary_opening(core, iterations=1)
    if close_iter > 0:
        core = ndi.binary_closing(core, iterations=close_iter)
    if fill_holes:
        core = ndi.binary_fill_holes(core)

    lbl, n = ndi.label(core)
    if n > 1:
        sizes = ndi.sum(core, lbl, range(1, n + 1))
        max_sz = max(sizes)
        keep_ids = [i + 1 for i, s in enumerate(sizes) if s >= max(35, max_sz * 0.015)]
        core = np.isin(lbl, keep_ids)

    ring = ndi.binary_dilation(core, iterations=2)
    soft = np.clip((mx - 10.0) / 16.0, 0.0, 1.0) * ring
    inner = ndi.binary_erosion(core, iterations=1)
    alpha = np.maximum(soft, inner.astype(np.float32))
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (3, 3), 0.55)
    alpha = np.clip(alpha, 0.0, 1.0)
    alpha[alpha < 0.03] = 0.0

    a3 = alpha[..., None]
    col = np.where(a3 > 0.06, roi_rgb / np.maximum(a3, 0.06), 0.0)
    out = np.dstack([np.clip(col, 0, 255), alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def sharpen_rgba(img: Image.Image, radius=1.1, percent=70, threshold=2) -> Image.Image:
    r, g, b, al = img.split()
    rgb = Image.merge("RGB", (r, g, b)).filter(
        ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold)
    )
    return Image.merge("RGBA", (*rgb.split(), al))


def trim_rgba(img: Image.Image, pad: int = 4) -> tuple[Image.Image, tuple[int, int, int, int]]:
    box = img.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    if box is None:
        return img, (0, 0, img.width, img.height)
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(img.width, x1 + pad), min(img.height, y1 + pad)
    return img.crop((x0, y0, x1, y1)), (x0, y0, x1, y1)


def extract_roi(
    frame: np.ndarray,
    bg: np.ndarray | None,
    box: tuple[int, int, int, int],
    fill_holes: bool = True,
    close_iter: int = 2,
    keep_dark_neutral: bool = False,
    suppress_red_glow: bool = False,
) -> tuple[Image.Image, tuple[float, float]]:
    """Cut a bounding box (x0, y0, x1, y1), matte cleanly, trim, and return (img, (cx, cy) in frame coords)."""
    x0, y0, x1, y1 = box
    roi = frame[y0:y1, x0:x1]
    if bg is not None:
        im = clean_matte_video(
            roi,
            bg[y0:y1, x0:x1],
            fill_holes=fill_holes,
            close_iter=close_iter,
            keep_dark_neutral=keep_dark_neutral,
            suppress_red_glow=suppress_red_glow,
        )
    else:
        im = clean_matte_black(roi, fill_holes=fill_holes, close_iter=close_iter)
    im = sharpen_rgba(im)
    im, (tx0, ty0, tx1, ty1) = trim_rgba(im, pad=3)
    cx = x0 + 0.5 * (tx0 + tx1)
    cy = y0 + 0.5 * (ty0 + ty1)
    return im, (cx, cy)


def save_layer(img: Image.Image, name: str) -> dict:
    p1 = OUT_LAYERS / "1x" / f"{name}.webp"
    p05 = OUT_LAYERS / "05x" / f"{name}.webp"
    img.save(p1, "WEBP", quality=95, method=4)
    w05 = max(4, round(img.width * 0.55))
    h05 = max(4, round(img.height * 0.55))
    img.resize((w05, h05), Image.LANCZOS).save(p05, "WEBP", quality=88, method=4)
    return {"w": img.width, "h": img.height, "file": f"{name}.webp"}


def main() -> None:
    OUT_LAYERS.mkdir(parents=True, exist_ok=True)
    (OUT_LAYERS / "1x").mkdir(parents=True, exist_ok=True)
    (OUT_LAYERS / "05x").mkdir(parents=True, exist_ok=True)
    OUT_MANBA.mkdir(parents=True, exist_ok=True)

    # Copy source media into repo for reproducibility
    if VIDEO_SRC.exists():
        shutil.copy2(VIDEO_SRC, OUT_MANBA / "gemini-vertikal-manba.mp4")
    if BACK_180_SRC.exists():
        shutil.copy2(BACK_180_SRC, OUT_MANBA / "orqa-180-kadr.jpg")

    f001 = np.asarray(Image.open(SCRATCH_FRAMES / "fr_001.png").convert("RGB"), dtype=np.float32)
    f066 = np.asarray(Image.open(SCRATCH_FRAMES / "fr_066.png").convert("RGB"), dtype=np.float32)
    f096 = np.asarray(Image.open(SCRATCH_FRAMES / "fr_096.png").convert("RGB"), dtype=np.float32)
    f122 = np.asarray(Image.open(SCRATCH_FRAMES / "fr_122.png").convert("RGB"), dtype=np.float32)
    f146 = np.asarray(Image.open(SCRATCH_FRAMES / "fr_146.png").convert("RGB"), dtype=np.float32)

    # Normalize 180° back image to 1280x720 space cleanly with Lanczos
    back_pil = Image.open(BACK_180_SRC).convert("RGB").resize((REF_W, REF_H), Image.LANCZOS)
    f180 = np.asarray(back_pil, dtype=np.float32)

    bg = fit_radial_bg(f001)

    # 1) Assembled vertical clipper (0° front, full body) — suppress radial glow on sides cleanly
    assembled_img, (acx, acy) = extract_roi(
        f001, bg, (505, 80, 755, 665), fill_holes=True, close_iter=2, keep_dark_neutral=False, suppress_red_glow=True
    )

    # 2) Define clean ROI boxes per angle for all 9 parts (STRICTLY ONLY 2 BOLTS: bolt_chap & bolt_ong!)
    # Format: (x0, y0, x1, y1, fill_holes, close_iter, keep_dark_neutral)
    ROIS = {
        "0": (
            f066,
            bg,
            {
                "ustki_qopqoq": (385, 148, 526, 636, True, 2, False),
                "ostki_qopqoq": (776, 160, 902, 632, True, 2, False),
                "markaz_shassi": (510, 74, 710, 610, True, 4, True),
                "batareya": (698, 284, 774, 488, True, 2, False),
                "prujina": (714, 496, 768, 588, False, 0, False),
                "kronshteyn": (710, 190, 768, 288, True, 1, False),
                "pastki_qopqoq": (568, 612, 712, 670, True, 2, False),
                # ONLY 2 BOLTS: keep outer left bolt (401..445) & outer right bolt (822..872), omit inner 2 bolts!
                "bolt_chap": (392, 108, 452, 148, True, 1, False),
                "bolt_ong": (818, 114, 876, 154, True, 1, False),
            },
        ),
        "30": (
            f096,
            bg,
            {
                "ustki_qopqoq": (364, 152, 486, 632, True, 2, False),
                "ostki_qopqoq": (808, 160, 926, 632, True, 2, False),
                "markaz_shassi": (520, 72, 706, 610, True, 4, True),
                "batareya": (696, 290, 776, 490, True, 2, False),
                "prujina": (714, 496, 772, 590, False, 0, False),
                "kronshteyn": (714, 190, 772, 290, True, 1, False),
                "pastki_qopqoq": (566, 612, 712, 670, True, 2, False),
                "bolt_chap": (370, 106, 424, 148, True, 1, False),
                "bolt_ong": (842, 112, 896, 154, True, 1, False),
            },
        ),
        "60": (
            f122,
            bg,
            {
                "ustki_qopqoq": (366, 158, 470, 624, True, 2, False),
                "ostki_qopqoq": (822, 156, 922, 634, True, 2, False),
                "markaz_shassi": (542, 70, 686, 610, True, 4, True),
                "batareya": (688, 284, 764, 490, True, 2, False),
                "prujina": (694, 498, 756, 592, False, 0, False),
                "kronshteyn": (694, 186, 748, 288, True, 1, False),
                "pastki_qopqoq": (566, 612, 712, 670, True, 2, False),
                "bolt_chap": (384, 114, 434, 154, True, 1, False),
                "bolt_ong": (834, 108, 882, 148, True, 1, False),
            },
        ),
        "90": (
            f146,
            bg,
            {
                "ustki_qopqoq": (390, 162, 510, 620, True, 2, False),
                "ostki_qopqoq": (780, 152, 906, 640, True, 2, False),
                "markaz_shassi": (544, 70, 683, 610, True, 4, True),
                "batareya": (682, 284, 760, 492, True, 2, False),
                "prujina": (692, 498, 754, 594, False, 0, False),
                "kronshteyn": (688, 186, 748, 288, True, 1, False),
                "pastki_qopqoq": (566, 610, 712, 670, True, 2, False),
                "bolt_chap": (392, 120, 444, 162, True, 1, False),
                "bolt_ong": (818, 104, 872, 144, True, 1, False),
            },
        ),
        # 180° back view (resized 1344x756 -> 1280x720, factor 1/1.05):
        # NOTE: In 180° back view, ustki_qopqoq (front shell inner cavity) is on FAR RIGHT,
        #       ostki_qopqoq (rear shell glossy back) is on FAR LEFT,
        #       bolt_chap is TOP-RIGHT, bolt_ong is TOP-LEFT!
        "180": (
            f180,
            None,
            {
                "ostki_qopqoq": (355, 152, 488, 640, True, 2, False),
                "ustki_qopqoq": (770, 156, 912, 636, True, 2, False),
                "markaz_shassi": (560, 78, 764, 612, True, 4, False),
                "batareya": (498, 304, 568, 492, True, 2, False),
                "prujina": (506, 500, 562, 594, False, 0, False),
                "kronshteyn": (508, 188, 564, 286, True, 1, False),
                "pastki_qopqoq": (568, 612, 712, 670, True, 2, False),
                "bolt_ong": (386, 112, 452, 150, True, 1, False),
                "bolt_chap": (812, 112, 878, 150, True, 1, False),
            },
        ),
    }

    extracted: dict[str, dict[str, Image.Image]] = {}
    centers0: dict[str, tuple[float, float]] = {}

    for angle, (frame, bg_m, boxes) in ROIS.items():
        extracted[angle] = {}
        for pid, (x0, y0, x1, y1, fh, ci, dn) in boxes.items():
            im, (cx, cy) = extract_roi(frame, bg_m, (x0, y0, x1, y1), fill_holes=fh, close_iter=ci, keep_dark_neutral=dn)
            extracted[angle][pid] = im
            if angle == "0":
                centers0[pid] = (cx, cy)

    # Normalize heights of each part across angles to match angle "0" smoothly (eliminates vertical jitter during 360°!)
    for pid in ROIS["0"][2]:
        ref_h = extracted["0"][pid].height
        for angle in ("30", "60", "90", "180"):
            im = extracted[angle][pid]
            if abs(im.height - ref_h) > 2:
                scale = ref_h / max(1, im.height)
                nw = max(4, round(im.width * scale))
                extracted[angle][pid] = im.resize((nw, ref_h), Image.LANCZOS)

    # Save all layers (including exact horizontal mirrors for 270°, 300°, 330°!)
    manifest = {
        "ref_w": REF_W,
        "ref_h": REF_H,
        "assembled": {
            **save_layer(assembled_img, "assembled"),
            "cx": round(acx - REF_CX, 1),
            "cy": round(acy - REF_CY, 1),
        },
        "angles": [0, 30, 60, 90, 180, 270, 300, 330],
        "parts": {},
    }

    # Define sequential staggered disassembly choreography & 3D home/exploded offsets (centered on vertical clipper)
    # Disassembly order (user brief):
    #   1. ustki_qopqoq (upper/front cover) -> LEFT
    #   2. ostki_qopqoq (lower/rear cover) -> RIGHT
    #   3. ONLY 2 gold bolts (bolt_chap -> TOP-LEFT, bolt_ong -> TOP-RIGHT)
    #   4. pastki_qopqoq (gold bottom cap) -> DOWN-CENTER
    #   5. Internal parts sequentially: batareya -> INNER-RIGHT, kronshteyn -> UPPER-RIGHT, prujina -> LOWER-RIGHT
    #      (and markaz_shassi stays cleanly anchored on center vertical axis!)
    PART_META = {
        "ustki_qopqoq": {
            "label": "Ustki qizil korpus",
            "side": "left",
            "home": [0.0, 24.0, 24.0],
            "exploded": [-218.0, 24.0, 24.0],
            "win": [0.03, 0.14],
            "symmetric": False,
        },
        "ostki_qopqoq": {
            "label": "Ostki qizil korpus",
            "side": "right",
            "home": [0.0, 26.0, -24.0],
            "exploded": [218.0, 26.0, -24.0],
            "win": [0.08, 0.19],
            "symmetric": False,
        },
        "bolt_chap": {
            "label": "1-oltin bolt (chap)",
            "side": "left",
            "home": [-42.0, -222.0, 14.0],
            "exploded": [-208.0, -242.0, 18.0],
            "win": [0.13, 0.23],
            "symmetric": False,
        },
        "bolt_ong": {
            "label": "2-oltin bolt (o'ng)",
            "side": "right",
            "home": [42.0, -222.0, -14.0],
            "exploded": [208.0, -242.0, -18.0],
            "win": [0.16, 0.26],
            "symmetric": False,
        },
        "pastki_qopqoq": {
            "label": "Oltin pastki qopqoq",
            "side": "center",
            "home": [0.0, 260.0, 0.0],
            "exploded": [0.0, 294.0, 0.0],
            "win": [0.18, 0.28],
            "symmetric": True,
        },
        "batareya": {
            "label": "Li-ion batareya",
            "side": "right",
            "home": [6.0, 22.0, -6.0],
            "exploded": [114.0, 22.0, -10.0],
            "win": [0.21, 0.31],
            "symmetric": True,
        },
        "kronshteyn": {
            "label": "Metall kronshteyn",
            "side": "right",
            "home": [10.0, -124.0, -4.0],
            "exploded": [114.0, -124.0, -8.0],
            "win": [0.24, 0.33],
            "symmetric": False,
        },
        "prujina": {
            "label": "Prujina",
            "side": "right",
            "home": [8.0, 174.0, -6.0],
            "exploded": [114.0, 174.0, -10.0],
            "win": [0.26, 0.35],
            "symmetric": True,
        },
        "markaz_shassi": {
            "label": "Markaziy shassi (tig', motor, plata)",
            "side": "center",
            "home": [-4.0, -26.0, 0.0],
            "exploded": [-10.0, -26.0, 0.0],
            "win": [0.03, 0.25],
            "symmetric": False,
        },
    }

    for pid, meta in PART_META.items():
        views = {}
        for ang in ("0", "30", "60", "90", "180"):
            views[ang] = save_layer(extracted[ang][pid], f"{pid}_{ang}")
        # Geometric mirrors for 270° (=mirror 90°), 300° (=mirror 60°), 330° (=mirror 30°)
        for dst_ang, src_ang in (("270", "90"), ("300", "60"), ("330", "30")):
            mir = extracted[src_ang][pid].transpose(Image.FLIP_LEFT_RIGHT)
            views[dst_ang] = save_layer(mir, f"{pid}_{dst_ang}")

        cx0, cy0 = centers0[pid]
        manifest["parts"][pid] = {
            **meta,
            "ref0_offset": [round(cx0 - REF_CX, 1), round(cy0 - REF_CY, 1)],
            "views": views,
        }

    (OUT_LAYERS / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build a visual verification sheet (assembled, 0°, 90°, 180° on dark slate #161a24)
    sheet = Image.new("RGB", (1800, 780), (22, 26, 36))
    # 1: assembled
    sheet.paste(assembled_img, (20, 60), assembled_img)
    # 2: 0° exploded preview
    ox, oy = 520, 390
    for pid in ("ostki_qopqoq", "batareya", "prujina", "kronshteyn", "markaz_shassi", "pastki_qopqoq", "ustki_qopqoq", "bolt_chap", "bolt_ong"):
        im = extracted["0"][pid]
        ex, ey, _ = PART_META[pid]["exploded"]
        sheet.paste(im, (int(ox + ex * 0.85 - im.width / 2), int(oy + ey - im.height / 2)), im)
    # 3: 90° exploded preview
    ox90, oy90 = 1020, 390
    for pid in ("ostki_qopqoq", "batareya", "prujina", "kronshteyn", "markaz_shassi", "pastki_qopqoq", "ustki_qopqoq", "bolt_chap", "bolt_ong"):
        im = extracted["90"][pid]
        ex, ey, _ = PART_META[pid]["exploded"]
        sheet.paste(im, (int(ox90 + ex * 0.85 - im.width / 2), int(oy90 + ey - im.height / 2)), im)
    # 4: 180° exploded preview
    ox2, oy2 = 1520, 390
    for pid in ("ustki_qopqoq", "batareya", "prujina", "kronshteyn", "markaz_shassi", "pastki_qopqoq", "ostki_qopqoq", "bolt_chap", "bolt_ong"):
        im = extracted["180"][pid]
        ex, ey, _ = PART_META[pid]["exploded"]
        sheet.paste(im, (int(ox2 - ex * 0.85 - im.width / 2), int(oy2 + ey - im.height / 2)), im)

    sheet.save(SCRATCH_CHECK)
    print("OK: saved manifest and", len(list((OUT_LAYERS / "1x").glob("*.webp"))), "1x webp layers")
    print("Check sheet:", SCRATCH_CHECK)


if __name__ == "__main__":
    main()
