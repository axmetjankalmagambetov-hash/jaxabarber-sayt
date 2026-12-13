"""Render the Photorealistic Vertikal 360° Pro (Macro + Kaskad) 60fps 1080p & 9:16 mobile MP4 videos.

    python tools/render_vertikal_360_video.py --stills   -> 3x3 visual inspection grid
    python tools/render_vertikal_360_video.py --all      -> 1920x1080 + 1080x1920 60fps H.264 MP4

Combines:
  - 100% REAL photorealistic clipper parts extracted from the user's video + matching 180° rear reference
    (strictly ONLY 2 top gold bolts, solid opaque shells, balanced medium distance)
  - Sequential staggered left/right disassembly -> silky full 360° rotation -> strict reverse reassembly
  - Macro camera focus zoom & pan + Kaskad flexible living breath & elastic wave
  - 3D hologram orbital rings (back/front depth split), vertical laser spine with 3 crimson energy pulses,
    and dashed ice-blue CAD docking connector lines with crimson anchor pins (matching web/portlash/portlash.js 1:1)
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
V360_DIR = ROOT / "web" / "portlash" / "vertikal360"
LAYERS_DIR = V360_DIR / "qatlamlar"
VIDEO_OUT = ROOT / "web" / "portlash" / "video"
STILLS_OUT = Path(
    r"C:/Users/AXMET/.gemini/antigravity/brain/c1a90599-3516-4b32-9761-36f967b16016/scratch/v360_pro_stills"
)

BG_COLOR = (9, 12, 18)  # Obsidian #090c12
ANGLES = [0, 30, 60, 90, 180, 270, 300, 330, 360]
MACRO_ZOOM = [1.0, 1.14, 1.10, 0.98, 1.09, 1.0]
MACRO_PANY = [0.0, 44.0, -18.0, 0.0, 18.0, 0.0]
RINGS = [
    {"rx": 285.0, "ry": 88.0, "rz": 285.0, "rotZ": -12.0, "color": (103, 198, 248)},
    {"rx": 235.0, "ry": 96.0, "rz": 235.0, "rotZ": 16.0, "color": (229, 36, 59)},
]


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else b if x > b else x


def smoother(t: float) -> float:
    t = clamp(t)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def smoothstep(a: float, b: float, x: float) -> float:
    t = clamp((x - a) / max(1e-6, b - a))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def catmull(vals: list[float], p: float) -> float:
    n = len(vals) - 1
    f = clamp(p, 0.0, 1.0) * n
    i = min(n - 1, int(f))
    t = f - i
    v0 = vals[max(0, i - 1)]
    v1 = vals[i]
    v2 = vals[i + 1]
    v3 = vals[min(n, i + 2)]
    m1 = 0.45 * (v2 - v1) if i == 0 else 0.5 * (v2 - v0)
    m2 = 0.45 * (v2 - v1) if i == n - 1 else 0.5 * (v3 - v1)
    t2 = t * t
    t3 = t2 * t
    return (2 * t3 - 3 * t2 + 1) * v1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * v2 + (t3 - t2) * m2


def rot_xyz(x: float, y: float, z: float, rx: float, ry: float, rz: float) -> tuple[float, float, float]:
    cx, sx = math.cos(rx), math.sin(rx)
    y1, z1 = y * cx - z * sx, y * sx + z * cx
    cy, sy = math.cos(ry), math.sin(ry)
    x2, z2 = x * cy + z1 * sy, -x * sy + z1 * cy
    cz, sz = math.cos(rz), math.sin(rz)
    return x2 * cz - y1 * sz, x2 * sz + y1 * cz, z2


def part_sep_progress(p: float, win: list[float]) -> float:
    t0, t1 = win[0], win[1]
    if p <= 0.35:
        return smoother((p - t0) / max(1e-6, t1 - t0))
    if p <= 0.67:
        return 1.0
    mirror_p = clamp(1.02 - p, 0.0, 0.35)
    return smoother((mirror_p - t0) / max(1e-6, t1 - t0))


def angle_blend_pair(deg: float) -> tuple[int, int, float, int]:
    d = deg % 360.0
    for i in range(len(ANGLES) - 1):
        a0, a1 = ANGLES[i], ANGLES[i + 1]
        if a0 <= d <= a1:
            u = (d - a0) / max(1e-6, a1 - a0)
            return a0 % 360, a1 % 360, u, a1 - a0
    return 0, 0, 0.0, 30


def make_backdrop(w: int, h: int) -> Image.Image:
    """Clean Obsidian studio backdrop with balanced dual crimson + ice ambient glow."""
    bg = Image.new("RGB", (w, h), BG_COLOR)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(glow)
    cx, cy = w // 2, h // 2
    r_max = int(min(w, h) * 0.45)
    for step in range(26, 0, -1):
        f = step / 26.0
        r = int(r_max * f)
        a_red = int(17 * (1.0 - f) ** 1.65)
        a_ice = int(10 * (1.0 - f) ** 1.8)
        if a_red > 0:
            dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(210, 34, 54, a_red))
        if a_ice > 0:
            ri = int(r * 0.88)
            dr.ellipse((cx - ri, cy - ri - int(h * 0.02), cx + ri, cy + ri - int(h * 0.02)), fill=(103, 198, 248, a_ice))
    return Image.alpha_composite(bg.convert("RGBA"), glow).convert("RGB")


def draw_dashed_line(dr: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, color: tuple, dash: float, width: int) -> None:
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 2:
        return
    steps = max(1, int(dist / (dash * 2.0)))
    for k in range(steps):
        t0 = (k * 2.0 * dash) / dist
        t1 = min(1.0, ((k * 2.0 + 1.0) * dash) / dist)
        dr.line(
            (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1),
            fill=color,
            width=width,
        )


def draw_guides(
    canvas: Image.Image,
    cx0: float,
    cy0: float,
    scale: float,
    focal: float,
    bell: float,
    grx: float,
    gry: float,
    grz: float,
    pulse: float,
    connectors: list,
    front: bool,
    k_px: float,
) -> Image.Image:
    if bell < 0.03:
        return canvas
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)
    deg = math.pi / 180.0
    steps = 76

    def proj_v(x: float, y: float, z: float) -> tuple[float, float, float, float]:
        wx, wy, wz = rot_xyz(x, y, z, grx, gry, grz)
        persp = focal / max(360.0, focal - wz)
        return cx0 + wx * scale * persp, cy0 + (wy * persp + wz * 0.045) * scale, wz, persp

    # 1. Two 3D Hologram Orbital Rings (rear half behind parts, front half wrapping in front)
    ring_w = max(1, int(round(1.6 * k_px)))
    for rc in RINGS:
        a_val = int(255 * bell * (0.34 if front else 0.14))
        if a_val < 3:
            continue
        col = (*rc["color"], a_val)
        rp = rc["rotZ"] * deg
        pts = []
        for s in range(steps + 1):
            ang = (2.0 * math.pi * s) / steps
            ox = rc["rx"] * math.cos(ang) * bell
            oy = rc["ry"] * math.sin(ang) * bell
            oz = rc["rz"] * math.sin(ang) * bell
            tx, ty, tz = rot_xyz(ox, oy, oz, 0.0, 0.0, rp)
            pts.append(proj_v(tx, ty, tz))
        for j in range(steps):
            p0, p1 = pts[j], pts[j + 1]
            if (0.5 * (p0[2] + p1[2]) >= 0.0) == front:
                dr.line((p0[0], p0[1], p1[0], p1[1]), fill=col, width=ring_w)

    # 2. Back-pass Vertical Laser Spine, 3 Crimson Energy Pulses, & Dashed Ice-Blue CAD Connectors
    if not front:
        sp_top = proj_v(0.0, -310.0 * bell, 0.0)
        sp_bot = proj_v(0.0, 315.0 * bell, 0.0)
        sp_alpha = int(255 * bell * 0.38)
        if sp_alpha > 3:
            dr.line((sp_top[0], sp_top[1], sp_bot[0], sp_bot[1]), fill=(103, 198, 248, sp_alpha), width=max(1, int(round(1.7 * k_px))))

        for pi in range(3):
            up = (pulse + pi / 3.0) % 1.0
            py = lerp(300.0, -295.0, up) * bell
            px, ppy, _, pp = proj_v(0.0, py, 0.0)
            pa = int(255 * bell * math.sin(math.pi * up) * 0.90)
            if pa > 5:
                rad = max(2.0, 4.2 * k_px * pp)
                dr.ellipse((px - rad, ppy - rad, px + rad, ppy + rad), fill=(255, 105, 125, pa))

        dash_len = max(4.0, 5.5 * k_px)
        line_w = max(1, int(round(1.35 * k_px)))
        dot_r = max(2.0, 3.0 * k_px)
        for x0, y0, x1, y1, sep in connectors:
            ca = int(255 * sep * bell * 0.46)
            if ca < 4:
                continue
            draw_dashed_line(dr, x0, y0, x1, y1, (125, 211, 252, ca), dash_len, line_w)
            da = min(255, ca + 65)
            dr.ellipse((x1 - dot_r, y1 - dot_r, x1 + dot_r, y1 + dot_r), fill=(229, 36, 59, da))

    return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")


def composite_sprite(
    canvas: Image.Image,
    im: Image.Image,
    cx: float,
    cy: float,
    target_w: float,
    target_h: float,
    opacity: float = 1.0,
    brightness: float = 1.0,
    rot_deg: float = 0.0,
) -> None:
    if opacity <= 0.01 or target_w < 2 or target_h < 2:
        return
    tw = max(2, int(round(target_w)))
    th = max(2, int(round(target_h)))
    sp = im.resize((tw, th), Image.LANCZOS)
    if abs(rot_deg) > 0.08:
        sp = sp.rotate(-rot_deg, resample=Image.BICUBIC, expand=True)
    if abs(brightness - 1.0) > 0.015:
        r, g, b, al = sp.split()
        rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(brightness)
        sp = Image.merge("RGBA", (*rgb.split(), al))
    if opacity < 0.995:
        r, g, b, al = sp.split()
        al = al.point(lambda v: int(v * opacity))
        sp = Image.merge("RGBA", (r, g, b, al))
    px = int(round(cx - sp.width / 2.0))
    py = int(round(cy - sp.height / 2.0))
    canvas.paste(sp, (px, py), sp)


def render_frame_pil(
    p: float,
    w: int,
    h: int,
    manifest: dict,
    sprites: dict,
    backdrop: Image.Image,
) -> Image.Image:
    p = clamp(p)
    canvas = backdrop.copy()
    sec_sim = p * 12.0  # 12s cinematic timebase

    open_env = smoothstep(0.03, 0.28, p) * (1.0 - smoothstep(0.72, 0.97, p))
    k_px = min(w, h) / 1080.0

    # Balanced MEDIUM viewing distance + smooth Macro focus zoom & pan
    if h > w:
        base_scale = min((w * 0.84) / 535.0, (h * 0.48) / 565.0)
    else:
        base_scale = min((h * 0.57) / 565.0, (w * 0.46) / 560.0)

    macro_zoom = catmull(MACRO_ZOOM, p)
    macro_pany = catmull(MACRO_PANY, p)
    frame_scale = base_scale * macro_zoom

    live_float_y = math.sin(sec_sim * 1.5) * 5.0 * open_env
    cx0 = w * 0.5
    cy0 = h * 0.5 + (macro_pany + live_float_y) * frame_scale

    # Silky FULL 360° turntable rotation (p = 0.35 -> 0.67) with steady luxurious middle speed
    raw_rot = 0.0 if p <= 0.35 else 1.0 if p >= 0.67 else clamp((p - 0.35) / 0.32)
    rot_t = 0.55 * smoother(raw_rot) + 0.45 * smoothstep(0.0, 1.0, raw_rot)
    theta_deg = (rot_t * 360.0) % 360.0

    deg = math.pi / 180.0
    live_pitch = math.sin(sec_sim * 1.35) * 2.0 * open_env
    live_yaw = math.cos(sec_sim * 1.05) * 2.2 * open_env
    grx = (math.sin(rot_t * math.pi) * 5.5 + live_pitch) * deg
    gry = (theta_deg + live_yaw) * deg
    grz = (math.sin(sec_sim * 1.1) * 1.4 * open_env) * deg

    stack_on = 0.02 < p < 0.98
    assembled_alpha = clamp(1.0 - smoothstep(0.020, 0.042, p) + smoothstep(0.958, 0.980, p), 0.0, 1.0)

    view_deg = (theta_deg + live_yaw * 0.5) % 360.0
    ang0, ang1, u_raw, span = angle_blend_pair(view_deg)
    u_s = smoothstep(0.32, 0.68, u_raw) if span >= 80 else u_raw * u_raw * (3.0 - 2.0 * u_raw)

    focal = 1650.0
    pulse = (p * 3.2 + sec_sim * 0.16) % 1.0
    draw_items = []
    connectors = []

    for idx, (pid, meta) in enumerate(manifest["parts"].items()):
        sep = part_sep_progress(p, meta["win"])
        hx, hy, hz = meta["home"]
        ex, ey, ez = meta["exploded"]

        breath_z = (14.0 * math.sin(2.0 * math.pi * p + idx * 0.7) + 5.0 * math.sin(sec_sim * 1.8 + idx)) * sep
        kaskad_y = (-10.0 if meta["side"] == "left" else 10.0 if meta["side"] == "right" else 0.0) * math.sin(math.pi * p) * sep

        lx = lerp(hx, ex, sep)
        ly = lerp(hy, ey + kaskad_y, sep)
        lz = lerp(hz, ez + breath_z, sep)

        wx, wy, wz = rot_xyz(lx, ly, lz, grx, gry, grz)
        persp = focal / max(360.0, focal - wz)
        sx = cx0 + wx * frame_scale * persp
        sy = cy0 + (wy * persp + wz * 0.045) * frame_scale

        if not stack_on:
            vis = 0.0
        elif pid in ("batareya", "prujina", "kronshteyn"):
            vis = smoothstep(0.02, 0.22, sep)
        elif pid in ("bolt_chap", "bolt_ong"):
            vis = smoothstep(0.0, 0.18, sep)
        else:
            vis = 1.0

        if vis <= 0.01:
            continue

        if pid != "markaz_shassi" and sep > 0.08:
            hwx, hwy, hwz = rot_xyz(hx, hy, hz, grx, gry, grz)
            hp = focal / max(360.0, focal - hwz)
            connectors.append((sx, sy, cx0 + hwx * frame_scale * hp, cy0 + (hwy * hp + hwz * 0.045) * frame_scale, sep))

        im0 = sprites[pid][str(ang0)]
        im1 = sprites[pid][str(ang1)]
        tw = lerp(im0.width, im1.width, u_s) * frame_scale * persp
        th = lerp(im0.height, im1.height, u_s) * frame_scale * persp
        bright = clamp(1.0 + (wz / 400.0) * 0.14, 0.80, 1.08)
        tilt_deg = math.degrees(grz) + (-1.0 if meta["side"] == "left" else 1.0 if meta["side"] == "right" else 0.0) * sep * math.sin(sec_sim * 1.4 + idx)

        draw_items.append((wz, sx, sy, tw, th, im0, im1, vis, bright, tilt_deg))

    draw_items.sort(key=lambda item: item[0])

    # Back-pass 3D Hologram Rings, Vertical Laser Spine, Crimson Energy Pulses, & Dashed Connectors
    canvas = draw_guides(canvas, cx0, cy0, frame_scale, focal, open_env, grx, gry, grz, pulse, connectors, False, k_px)

    front_drawn = False
    for wz, sx, sy, tw, th, im0, im1, vis, bright, tilt_deg in draw_items:
        if not front_drawn and wz >= 0.0 and open_env > 0.03:
            canvas = draw_guides(canvas, cx0, cy0, frame_scale, focal, open_env, grx, gry, grz, pulse, connectors, True, k_px)
            front_drawn = True
        if u_s <= 0.01 or im0 is im1:
            composite_sprite(canvas, im0, sx, sy, tw, th, opacity=vis, brightness=bright, rot_deg=tilt_deg)
        elif u_s >= 0.99:
            composite_sprite(canvas, im1, sx, sy, tw, th, opacity=vis, brightness=bright, rot_deg=tilt_deg)
        else:
            composite_sprite(canvas, im0, sx, sy, tw, th, opacity=vis * (1.0 - 0.32 * u_s), brightness=bright, rot_deg=tilt_deg)
            composite_sprite(canvas, im1, sx, sy, tw, th, opacity=vis * u_s, brightness=bright, rot_deg=tilt_deg)

    if not front_drawn and open_env > 0.03:
        canvas = draw_guides(canvas, cx0, cy0, frame_scale, focal, open_env, grx, gry, grz, pulse, connectors, True, k_px)

    if assembled_alpha > 0.01:
        am = manifest["assembled"]
        aim = sprites["assembled"]
        composite_sprite(
            canvas,
            aim,
            cx0 + am["cx"] * frame_scale,
            cy0 + am["cy"] * frame_scale,
            aim.width * frame_scale,
            aim.height * frame_scale,
            opacity=assembled_alpha,
            brightness=1.0,
            rot_deg=math.degrees(grz),
        )

    return canvas


_G_MANIFEST = None
_G_SPRITES = None
_G_BACKDROP = None
_G_WH = (1920, 1080)


def _init_worker(w: int, h: int) -> None:
    global _G_MANIFEST, _G_SPRITES, _G_BACKDROP, _G_WH
    _G_WH = (w, h)
    _G_MANIFEST = json.loads((LAYERS_DIR / "manifest.json").read_text(encoding="utf-8"))
    _G_SPRITES = {"assembled": Image.open(LAYERS_DIR / "1x" / _G_MANIFEST["assembled"]["file"]).convert("RGBA")}
    for pid, meta in _G_MANIFEST["parts"].items():
        _G_SPRITES[pid] = {
            ang: Image.open(LAYERS_DIR / "1x" / v["file"]).convert("RGBA")
            for ang, v in meta["views"].items()
        }
    _G_BACKDROP = make_backdrop(w, h)


def _render_worker(job: tuple[int, float, str]) -> int:
    idx, p, out_path = job
    im = render_frame_pil(p, _G_WH[0], _G_WH[1], _G_MANIFEST, _G_SPRITES, _G_BACKDROP)
    im.save(out_path, "BMP")
    return idx


def render_stills() -> None:
    STILLS_OUT.mkdir(parents=True, exist_ok=True)
    _init_worker(1920, 1080)
    samples = [
        ("01_yigilgan_00", 0.00),
        ("02_chap_macro_12", 0.12),
        ("03_ong_2bolt_22", 0.22),
        ("04_kaskad_ochiq_35", 0.35),
        ("05_orbit_60deg", 0.42),
        ("06_orbit_180deg", 0.51),
        ("07_orbit_300deg", 0.60),
        ("08_teskari_82", 0.82),
        ("09_yakun_99", 0.99),
    ]
    sheet = Image.new("RGB", (640 * 3, 360 * 3), (0, 0, 0))
    dr = ImageDraw.Draw(sheet)
    for i, (name, p) in enumerate(samples):
        im = render_frame_pil(p, 1920, 1080, _G_MANIFEST, _G_SPRITES, _G_BACKDROP)
        im.save(STILLS_OUT / f"{name}.jpg", quality=92)
        thumb = im.resize((640, 360), Image.LANCZOS)
        gx, gy = (i % 3) * 640, (i // 3) * 360
        sheet.paste(thumb, (gx, gy))
        dr.rectangle((gx + 8, gy + 8, gx + 250, gy + 32), fill=(0, 0, 0))
        dr.text((gx + 14, gy + 14), f"{name} (p={p:.2f})", fill=(255, 220, 120))
    sheet_path = STILLS_OUT / "stills_pro_grid.jpg"
    sheet.save(sheet_path, quality=92)
    print("Pro stills grid saved:", sheet_path)


def render_video(w: int, h: int, fps: int, seconds: float, out_mp4: Path) -> None:
    VIDEO_OUT.mkdir(parents=True, exist_ok=True)
    n_frames = int(round(fps * seconds))
    ff = shutil.which("ffmpeg")
    if not ff:
        cand = list((ROOT / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries").glob("ffmpeg*.exe"))
        ff = str(cand[0]) if cand else "ffmpeg"

    workers = max(2, min(os.cpu_count() or 4, 8))
    with tempfile.TemporaryDirectory(prefix="v360pro_") as tmp:
        tmp_dir = Path(tmp)
        jobs = [(i, i / max(1, n_frames - 1), str(tmp_dir / f"f_{i:04d}.bmp")) for i in range(n_frames)]
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(w, h)) as pool:
            for _ in pool.map(_render_worker, jobs, chunksize=8):
                pass

        cmd = [
            ff,
            "-y",
            "-framerate",
            str(fps),
            "-i",
            str(tmp_dir / "f_%04d.bmp"),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"Rendered PRO {out_mp4.name} ({w}x{h} @ {fps}fps, {n_frames} frames, {mb:.2f} MB)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--desktop", action="store_true")
    ap.add_argument("--mobile", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--seconds", type=float, default=12.0)
    args = ap.parse_args()

    if args.stills or not (args.desktop or args.mobile or args.all):
        render_stills()
    if args.desktop or args.all:
        render_video(1920, 1080, args.fps, args.seconds, VIDEO_OUT / "vertikal-360-1080p.mp4")
    if args.mobile or args.all:
        render_video(1080, 1920, args.fps, args.seconds, VIDEO_OUT / "vertikal-360-telefon.mp4")


if __name__ == "__main__":
    main()
