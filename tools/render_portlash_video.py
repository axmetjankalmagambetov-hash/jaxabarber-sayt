"""Render the v7 3-Mode Non-360 Scroll-Harmonized 3D Clipper ("sway", "macro", "cascade") as 60fps videos & stills.

    python tools/render_portlash_video.py --stills              -> stills for all 3 modes
    python tools/render_portlash_video.py --mode all            -> 1080p 60fps videos for all 3 modes
    python tools/render_portlash_video.py --mode sway           -> single mode video

Matches web/portlash/portlash.js:
  1) sway    — S-corridor weave opposite alternating cards + +-34 deg 3D pendulum bank (never upside-down!)
  2) macro   — 3D cinema macro camera tour zooming & panning Blade -> Motor/PCB -> Battery/Grip -> Full
  3) cascade — 1:1 vertical scroll lift cascade stretching vertically with scroll and stacking shut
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

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web" / "portlash"
PAGE = (9, 12, 18)

MODE_TRACKS = {
    "sway": {
        "x":  [345, -265, 245, -245, 265, 330],
        "y":  [14, -8, 12, -12, 10, 14],
        "s":  [0.40, 0.36, 0.34, 0.34, 0.37, 0.40],
        "rz": [90, 54, 116, 56, 112, 90],
        "rx": [0, 22, -18, 24, -16, 0],
        "ry": [0, -34, 36, -36, 28, 0],
        "focus": [0, 0, 0, 0, 0, 0],
        "axial": 1.0,
    },
    "macro": {
        "x":  [0, 0, 0, 0, 0, 0],
        "y":  [10, 6, 0, -6, 6, 10],
        "s":  [0.43, 0.50, 0.48, 0.47, 0.45, 0.43],
        "rz": [90, 90, 90, 90, 90, 90],
        "rx": [0, 12, -10, 12, -8, 0],
        "ry": [0, -16, 18, -16, 12, 0],
        "focus": [0, -175, 0, 145, 45, 0],
        "axial": 1.0,
    },
    "cascade": {
        "x":  [345, -270, 270, -265, 280, 330],
        "y":  [-10, -4, 4, 8, 14, 16],
        "s":  [0.40, 0.35, 0.315, 0.315, 0.36, 0.40],
        "rz": [90, 80, 99, 82, 96, 90],
        "rx": [0, 18, -16, 20, -14, 0],
        "ry": [0, -34, 36, -36, 26, 0],
        "focus": [0, -220, -40, 190, 70, 0],
        "axial": 1.14,
    },
}


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smoothstep(a, b, x):
    t = clamp((x - a) / max(1e-6, b - a))
    return t * t * (3.0 - 2.0 * t)


def smoother(t):
    t = clamp(t)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def lerp(a, b, t):
    return a + (b - a) * t


def catmull(vals: list, p: float) -> float:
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


def rot_xyz(x, y, z, rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    y1, z1 = y * cx - z * sx, y * sx + z * cx
    cy, sy = math.cos(ry), math.sin(ry)
    x2, z2 = x * cy + z1 * sy, -x * sy + z1 * cy
    cz, sz = math.cos(rz), math.sin(rz)
    return x2 * cz - y1 * sz, x2 * sz + y1 * cz, z2


def load():
    layers = json.loads((WEB / "qatlamlar" / "layers.json").read_text(encoding="utf-8"))
    spec = json.loads((WEB / "holatlar.json").read_text(encoding="utf-8"))
    return layers, spec


def step_envelope(p: float, win: list) -> float:
    t0, t1 = win[0], win[1]
    if p <= 0.5:
        return smoother((p - t0) / max(1e-6, t1 - t0))
    return smoother(((1.0 - t0) - p) / max(1e-6, t1 - t0))


def pose_for_progress(p: float, layers: dict, spec: dict, mode: str = "sway", pulse_phase: float = 0.0) -> dict:
    p = clamp(p, 0.0, 1.0)
    trk = MODE_TRACKS.get(mode, MODE_TRACKS["sway"])
    sin1 = math.sin(math.pi * p)
    sin2 = math.sin(2.0 * math.pi * p)
    bell = 0.5 * (1.0 - math.cos(2.0 * math.pi * p))

    grx = math.radians(catmull(trk["rx"], p))
    gry = math.radians(catmull(trk["ry"], p))
    grz = math.radians(catmull(trk["rz"], p))
    focus_lx = catmull(trk["focus"], p)
    axial = trk["axial"]

    fx, fy, fz = rot_xyz(focus_lx, 0.0, 0.0, grx, gry, grz)

    g = {
        "x": catmull(trk["x"], p),
        "y": catmull(trk["y"], p),
        "z": 70.0 * sin1,
        "s": catmull(trk["s"], p),
        "rx": grx,
        "ry": gry,
        "rz": grz,
        "fx": fx,
        "fy": fy,
        "fz": fz,
        "axial": axial,
        "bell": bell,
        "pulse": (p * 3.0 + pulse_phase) % 1.0,
    }
    glow = lerp(0.95, 0.65, bell)
    windows = spec["stepWindows"]
    is_macro = mode == "macro"
    parts3d = spec.get("macroParts3d", spec["parts3d"]) if is_macro else spec["parts3d"]
    shell_open = step_envelope(p, windows[2])

    items = []
    connectors = []
    for meta in layers["parts"]:
        pid = meta["id"]
        hx, hy = meta["home"]
        cfg = parts3d[pid]
        e = step_envelope(p, windows[cfg["step"]])

        tx = cfg["p3"][0] * axial
        ty = cfg["p3"][1]
        tz = cfg["p3"][2]

        # Subtle blade cutting stroke & breathing depth while open
        blade_stroke = 14.0 * math.sin(6.0 * math.pi * p) * bell if pid == "pichoq" else 0.0
        breath_z = 22.0 * math.sin(2.0 * math.pi * p + cfg["step"] * 0.7) * e

        lx = lerp(hx, tx, e)
        ly = lerp(hy, ty + blade_stroke, e)
        lz = lerp(0.0, tz + breath_z, e)

        wx, wy, wz = rot_xyz(lx, ly, lz, grx, gry, grz)
        wx -= fx
        wy -= fy
        wz = wz - fz + g["z"] * e

        if e > 0.06 and pid != "taroq":
            ax, ay, az = cfg["anchor"][0] * axial, cfg["anchor"][1], cfg["anchor"][2]
            awx, awy, awz = rot_xyz(lerp(hx, ax, e), lerp(hy, ay, e), lerp(0.0, az, e), grx, gry, grz)
            awx -= fx
            awy -= fy
            awz = awz - fz + g["z"] * e
            dist3 = math.hypot(tx - ax, ty - ay) + abs(tz - az)
            if dist3 > 60:
                connectors.append((wx, wy, wz, awx, awy, awz, e))

        prx = e * (math.radians(cfg.get("tiltX", 10)) * sin2 + 0.45 * grx)
        pry = e * (math.radians(cfg.get("tiltY", 12)) * sin1 + 0.45 * gry)
        prz = grz + math.radians(e * cfg.get("spinZ", 0))

        vol = cfg.get("vol", 0.66)
        ux0, uy0, _ = rot_xyz(1.0, 0.0, 0.0, prx, pry, 0.0)
        vx0, vy0, _ = rot_xyz(0.0, 1.0, 0.0, prx, pry, 0.0)
        um = math.hypot(ux0, uy0)
        if um < vol and um > 1e-6:
            ux0, uy0 = ux0 * (vol / um), uy0 * (vol / um)
        vm = math.hypot(vx0, vy0)
        if vm < vol and vm > 1e-6:
            vx0, vy0 = vx0 * (vol / vm), vy0 * (vol / vm)

        sc = lerp(0.94 if meta["kind"] == "inner" else 1.0, cfg.get("s", 1.0), e)
        if meta["kind"] == "inner":
            if is_macro:
                if pid in ("vint1", "vint2", "vint3", "vint4", "richag_vint", "shayba1", "shayba2"):
                    op = smoothstep(0.0, 0.04, e)
                elif pid == "taroq":
                    op = smoothstep(0.0, 0.12, e)
                else:
                    op = smoothstep(0.02, 0.14, max(e, shell_open))
            else:
                op = smoothstep(0.0, 0.16, e)
        else:
            op = 1.0
        flip = 1.0 - smoothstep(0.06, 0.42, e)

        sx = 1.0
        if meta["flip"] == "edge":
            sx = clamp(2.0 * flip - 1.0)
        elif meta["flip"] == "face":
            sx = clamp(1.0 - 2.0 * flip)

        cz, sz = math.cos(prz), math.sin(prz)
        ux = (ux0 * cz - uy0 * sz) * sx
        uy = (ux0 * sz + uy0 * cz) * sx
        vx = vx0 * cz - vy0 * sz
        vy = vx0 * sz + vy0 * cz

        shade = clamp(1.0 + 0.24 * (wz / 520.0) * e, 0.74, 1.16)
        sort_key = wz * (e * e) + meta["z"] * (1.0 - e * 0.65) * 28.0

        items.append(
            {
                "id": pid,
                "w": meta["w"],
                "h": meta["h"],
                "wx": wx,
                "wy": wy,
                "wz": wz,
                "e": e,
                "ux": ux,
                "uy": uy,
                "vx": vx,
                "vy": vy,
                "sc": sc,
                "op": op,
                "sx": sx,
                "shade": shade,
                "sort": sort_key,
            }
        )

    items.sort(key=lambda it: it["sort"])
    return {
        "g": g,
        "glow": glow,
        "items": items,
        "connectors": connectors,
        "focal": spec.get("focal", 1500.0),
        "rings": (spec.get("macroRings") if is_macro else None) or spec.get("rings", []),
        "spineLine": (spec.get("macroSpineLine") if is_macro else None) or spec.get("spineLine", [-1060, 1040]),
    }


def progress_at_time(sec: float, vcfg: dict) -> float:
    hs = vcfg.get("holdStart", 0.45)
    dur = vcfg.get("flightDuration", 12.8)
    if sec <= hs:
        return 0.0
    if sec >= hs + dur:
        return 1.0
    return (sec - hs) / dur


_SPRITES = {}


def sprite(pid):
    if pid not in _SPRITES:
        _SPRITES[pid] = Image.open(WEB / "qatlamlar" / "1x" / f"{pid}.webp").convert("RGBA")
    return _SPRITES[pid]


_GLOW = None


def glow_img(size=256):
    global _GLOW
    if _GLOW is None:
        g = Image.new("L", (size, size), 0)
        d = ImageDraw.Draw(g)
        for i in range(size // 2, 0, -2):
            v = (1 - i / (size / 2)) ** 1.8
            d.ellipse([size / 2 - i, size / 2 - i, size / 2 + i, size / 2 + i], fill=int(255 * v))
        _GLOW = g
    return _GLOW


def proj3(wx, wy, wz, cx, cy, k, sc_global, focal):
    wzs = clamp(wz * sc_global, -850.0, 750.0)
    kp = focal / (focal - wzs)
    return cx + wx * sc_global * k * kp, cy + wy * sc_global * k * kp, kp


def draw_hologram_guides(frame: Image.Image, pose: dict, cx: float, cy: float, k: float, sc_global: float, front: bool):
    g = pose["g"]
    bell = g["bell"]
    if bell < 0.03:
        return
    focal = pose["focal"]
    axial = g["axial"]
    overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    steps = 84
    for r_cfg in pose["rings"]:
        col = tuple(int(c) for c in r_cfg["color"].split(","))
        pz = math.radians(r_cfg.get("phaseZ", 0.0))
        rz_plane = math.radians(r_cfg.get("rotZ", 0.0))
        pts = []
        for s in range(steps + 1):
            ang = (2.0 * math.pi * s) / steps
            ox = r_cfg["rx"] * axial * math.cos(ang)
            oy = r_cfg["ry"] * math.sin(ang)
            oz = r_cfg["rz"] * math.sin(ang + pz)
            ox, oy, oz = rot_xyz(ox, oy, oz, 0.0, 0.0, rz_plane)
            wx, wy, wz = rot_xyz(ox * bell, oy * bell, oz * bell, g["rx"], g["ry"], g["rz"])
            wx -= g["fx"]
            wy -= g["fy"]
            wz = wz - g["fz"] + g["z"] * bell
            px, py, _ = proj3(wx, wy, wz, cx, cy, k, sc_global, focal)
            pts.append((px, py, wz))
        for s in range(steps):
            x0, y0, z0 = pts[s]
            x1, y1, z1 = pts[s + 1]
            if (0.5 * (z0 + z1) >= 0) != front:
                continue
            alpha = int(255 * bell * (0.17 if front else 0.06))
            if alpha > 2:
                d.line([(x0, y0), (x1, y1)], fill=col + (alpha,), width=max(1, round(1.25 * k)))

    if not front:
        x_a, x_b = pose["spineLine"][0] * axial, pose["spineLine"][1] * axial
        w0 = rot_xyz(x_a * bell, 0.0, 0.0, g["rx"], g["ry"], g["rz"])
        w1 = rot_xyz(x_b * bell, 0.0, 0.0, g["rx"], g["ry"], g["rz"])
        p0 = proj3(w0[0] - g["fx"], w0[1] - g["fy"], w0[2] - g["fz"] + g["z"] * bell, cx, cy, k, sc_global, focal)
        p1 = proj3(w1[0] - g["fx"], w1[1] - g["fy"], w1[2] - g["fz"] + g["z"] * bell, cx, cy, k, sc_global, focal)
        a_sp = int(255 * bell * 0.28)
        d.line([(p0[0], p0[1]), (p1[0], p1[1])], fill=(103, 198, 248, a_sp), width=max(1, round(1.5 * k)))

        for sp_i in range(3):
            u_sp = (g["pulse"] + sp_i / 3.0) % 1.0
            lx_sp = lerp(650.0 * axial, -980.0 * axial, u_sp) * bell
            ws = rot_xyz(lx_sp, 0.0, 0.0, g["rx"], g["ry"], g["rz"])
            ps = proj3(ws[0] - g["fx"], ws[1] - g["fy"], ws[2] - g["fz"] + g["z"] * bell, cx, cy, k, sc_global, focal)
            rad_p = max(2, round(4.2 * k * ps[2]))
            a_p = int(255 * bell * math.sin(math.pi * u_sp) * 0.85)
            if a_p > 4:
                d.ellipse([ps[0] - rad_p, ps[1] - rad_p, ps[0] + rad_p, ps[1] + rad_p], fill=(255, 105, 125, a_p))

        for wx, wy, wz, awx, awy, awz, e in pose["connectors"]:
            pa = proj3(wx, wy, wz, cx, cy, k, sc_global, focal)
            pb = proj3(awx, awy, awz, cx, cy, k, sc_global, focal)
            a_c = int(255 * e * bell * 0.30)
            if a_c <= 3:
                continue
            segs = 7
            for sg in range(0, segs, 2):
                t0, t1 = sg / segs, min(1.0, (sg + 1) / segs)
                d.line(
                    [(lerp(pa[0], pb[0], t0), lerp(pa[1], pb[1], t0)), (lerp(pa[0], pb[0], t1), lerp(pa[1], pb[1], t1))],
                    fill=(125, 211, 252, a_c),
                    width=max(1, round(1.15 * k)),
                )
            rn = max(1, round(2.4 * k))
            d.ellipse([pb[0] - rn, pb[1] - rn, pb[0] + rn, pb[1] + rn], fill=(229, 36, 59, min(255, a_c + 40)))

    frame.alpha_composite(overlay)


def transform_sprite_3d(img: Image.Image, ux: float, uy: float, vx: float, vy: float, shade: float, op: float):
    w0, h0 = img.size
    corners = [(-w0 * 0.5, -h0 * 0.5), (w0 * 0.5, -h0 * 0.5), (w0 * 0.5, h0 * 0.5), (-w0 * 0.5, h0 * 0.5)]
    xs = [ux * x + vx * y for x, y in corners]
    ys = [uy * x + vy * y for x, y in corners]
    hw = math.ceil(max(abs(v) for v in xs)) + 3
    hh = math.ceil(max(abs(v) for v in ys)) + 3
    out_w, out_h = max(2, hw * 2), max(2, hh * 2)

    det = ux * vy - vx * uy
    if abs(det) < 1e-5:
        return None
    inv00, inv01 = vy / det, -vx / det
    inv10, inv11 = -uy / det, ux / det
    c_off = w0 * 0.5 - inv00 * hw - inv01 * hh
    f_off = h0 * 0.5 - inv10 * hw - inv11 * hh

    src = img
    if abs(shade - 1.0) > 0.02:
        r, g, b, al = src.split()
        rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(shade)
        src = Image.merge("RGBA", (*rgb.split(), al))

    warped = src.transform(
        (out_w, out_h), Image.AFFINE, (inv00, inv01, c_off, inv10, inv11, f_off), resample=Image.BICUBIC
    )
    if op < 0.999:
        warped.putalpha(warped.getchannel("A").point(lambda v: int(v * op)))
    return warped


def render(pose, W, H, portrait, layers):
    stage = (960, 1520) if portrait else (1600, 900)
    k = min(W / stage[0], H / stage[1])
    frame = Image.new("RGBA", (W, H), PAGE + (255,))
    g = pose["g"]
    gx, gy = g["x"], g["y"]
    sc_global = g["s"]
    if portrait:
        gx = gx * 0.22
        gy = gy * 0.55
        sc_global = g["s"] * 0.98

    cx, cy = W / 2 + gx * k, H / 2 + gy * k
    focal = pose["focal"]

    gs = int(1460 * k * sc_global * (0.85 + 0.35 * pose["glow"]))
    if gs > 8 and pose["glow"] > 0.02:
        gh = int(gs * 0.86)
        a = glow_img().resize((gs, gh), Image.BILINEAR)
        a_red = a.point(lambda v: int(v * 0.21 * min(1.3, pose["glow"])))
        red = Image.new("RGBA", a.size, (229, 36, 59, 0))
        red.putalpha(a_red)
        frame.alpha_composite(red, (int(cx - a.width / 2), int(cy - a.height / 2)))

        a_ice = a.point(lambda v: int(v * 0.12))
        ice = Image.new("RGBA", a.size, (103, 198, 248, 0))
        ice.putalpha(a_ice)
        frame.alpha_composite(ice, (int(cx - a.width * 0.46), int(cy - a.height * 0.52)))

    draw_hologram_guides(frame, pose, cx, cy, k, sc_global, front=False)

    front_drawn = False
    for it in pose["items"]:
        if not front_drawn and it["wz"] * it["e"] >= 0 and g["bell"] > 0.03:
            draw_hologram_guides(frame, pose, cx, cy, k, sc_global, front=True)
            front_drawn = True

        if it["op"] * it["sx"] < 0.01:
            continue
        px, py, kp = proj3(it["wx"], it["wy"], it["wz"], cx, cy, k, sc_global, focal)
        m = k * sc_global * kp * it["sc"]
        warped = transform_sprite_3d(
            sprite(it["id"]), it["ux"] * m, it["uy"] * m, it["vx"] * m, it["vy"] * m, it["shade"], it["op"]
        )
        if warped is None:
            continue
        frame.alpha_composite(warped, (int(round(px - warped.width / 2)), int(round(py - warped.height / 2))))

    if not front_drawn:
        draw_hologram_guides(frame, pose, cx, cy, k, sc_global, front=True)

    out = frame.convert("RGB")
    return out.filter(ImageFilter.UnsharpMask(radius=0.9, percent=45, threshold=2))


def _job(args):
    idxs, fps, W, H, portrait, mode, out = args
    layers, spec = load()
    vcfg = spec["video"]
    for i in idxs:
        sec = i / fps
        p = progress_at_time(sec, vcfg)
        render(pose_for_progress(p, layers, spec, mode=mode, pulse_phase=sec * 0.65), W, H, portrait, layers).save(
            out / f"{i:04d}.png", compress_level=1
        )
    return len(idxs)


def video(path, W, H, portrait, mode="sway"):
    layers, spec = load()
    vcfg = spec["video"]
    fps = int(vcfg.get("fps", 60))
    total = vcfg.get("holdStart", 0.45) + vcfg.get("flightDuration", 12.8) + vcfg.get("holdEnd", 0.65)
    n = int(round(total * fps))
    tmp = Path(tempfile.mkdtemp(prefix=f"portlash_{mode}_"))
    try:
        workers = max(1, (os.cpu_count() or 4) - 1)
        chunks = [list(range(i, n, workers)) for i in range(workers)]
        with ProcessPoolExecutor(workers) as ex:
            done = sum(ex.map(_job, [(c, fps, W, H, portrait, mode, tmp) for c in chunks]))
        path.parent.mkdir(parents=True, exist_ok=True)
        ff = shutil.which("ffmpeg")
        if not ff:
            cands = list((ROOT / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries").glob("ffmpeg*.exe"))
            ff = str(cands[0]) if cands else "ffmpeg"
        subprocess.run(
            [
                ff,
                "-v",
                "error",
                "-y",
                "-framerate",
                str(fps),
                "-i",
                str(tmp / "%04d.png"),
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
                str(path),
            ],
            check=True,
        )
        print(path, mode, done, "frames @", fps, "fps", f"{total:.2f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def stills(out, mode_filter="all"):
    layers, spec = load()
    out.mkdir(parents=True, exist_ok=True)
    modes = ("sway", "macro", "cascade") if mode_filter == "all" else (mode_filter,)
    for mode in modes:
        for idx, p in enumerate((0.00, 0.22, 0.45, 0.68, 0.85, 1.00), 1):
            pose = pose_for_progress(p, layers, spec, mode=mode, pulse_phase=p * 2.0)
            render(pose, 1920, 1080, False, layers).save(out / f"{mode}_{idx:02d}.jpg", quality=93)
    print(f"stills ({modes}) ->", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", nargs="?", const=str(WEB / "video" / "holatlar"))
    ap.add_argument("--mode", choices=["sway", "macro", "cascade", "all"], default="all")
    a = ap.parse_args()
    if a.stills:
        stills(Path(a.stills), a.mode)
    else:
        if a.mode in ("sway", "all"):
            video(WEB / "video" / "usul1-syolak-1080p.mp4", 1920, 1080, False, "sway")
            shutil.copyfile(WEB / "video" / "usul1-syolak-1080p.mp4", WEB / "video" / "portlash-1080p.mp4")
            video(WEB / "video" / "portlash-telefon.mp4", 1080, 1920, True, "sway")
        if a.mode in ("macro", "all"):
            video(WEB / "video" / "usul2-macro-1080p.mp4", 1920, 1080, False, "macro")
            video(WEB / "video" / "usul2-macro-telefon.mp4", 1080, 1920, True, "macro")
        if a.mode in ("cascade", "all"):
            video(WEB / "video" / "usul3-vertikal-1080p.mp4", 1920, 1080, False, "cascade")
