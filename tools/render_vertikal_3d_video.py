"""Render deterministic 60 FPS 1080p & 9:16 mobile MP4 videos from the true 3D Three.js WebGL scene.

    python tools/render_vertikal_3d_video.py --stills   -> 3x3 visual inspection grid (0°..360°)
    python tools/render_vertikal_3d_video.py --all      -> 1920x1080 + 1080x1920 60fps H.264 MP4s

Starts an in-process HTTP server on a free localhost port, drives `web/portlash/render3d.html`
via Playwright Chromium WebGL, and pipes frames directly into FFmpeg (zero temp files).
"""
import argparse
import functools
import http.server
import io
import shutil
import socketserver
import subprocess
import threading
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
VIDEO_OUT = WEB_DIR / "portlash" / "video"
STILLS_OUT = Path(
    r"C:/Users/AXMET/.gemini/antigravity/brain/c1a90599-3516-4b32-9761-36f967b16016/scratch/v3d_stills"
)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server():
    handler = functools.partial(_QuietHandler, directory=str(WEB_DIR))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def find_ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    cands = list((ROOT / ".venv" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries").glob("ffmpeg*.exe"))
    if cands:
        return str(cands[0])
    return "ffmpeg"


def launch_webgl_browser(pw):
    return pw.chromium.launch(
        headless=True,
        args=[
            "--enable-webgl",
            "--ignore-gpu-blocklist",
            "--use-gl=angle",
            "--use-angle=swiftshader-webgl",
            "--enable-unsafe-swiftshader",
            "--disable-dev-shm-usage",
        ],
    )


def render_stills(url: str) -> None:
    STILLS_OUT.mkdir(parents=True, exist_ok=True)
    samples = [
        ("01_yigilgan_00", 0.00),
        ("02_ustki_chap_10", 0.10),
        ("03_ostki_ong_17", 0.17),
        ("04_2bolt_ichki_28", 0.28),
        ("05_toliq_ochiq_35", 0.35),
        ("06_3d_90deg", 0.453),
        ("07_3d_180deg", 0.510),
        ("08_3d_270deg", 0.567),
        ("09_qayta_yigilish_86", 0.86),
    ]
    with sync_playwright() as pw:
        browser = launch_webgl_browser(pw)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(url, wait_until="networkidle")
        page.wait_for_function("window.__ready3D === true", timeout=15000)

        grid = Image.new("RGB", (640 * 3, 360 * 3), (0, 0, 0))
        dr = ImageDraw.Draw(grid)
        for i, (name, p) in enumerate(samples):
            page.evaluate(f"window.__setProgress({p})")
            raw = page.screenshot(type="png")
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.save(STILLS_OUT / f"{name}.jpg", quality=92)
            th = im.resize((640, 360), Image.LANCZOS)
            gx, gy = (i % 3) * 640, (i // 3) * 360
            grid.paste(th, (gx, gy))
            dr.rectangle((gx + 8, gy + 8, gx + 250, gy + 32), fill=(0, 0, 0))
            dr.text((gx + 14, gy + 14), f"{name} (p={p:.3f})", fill=(255, 220, 120))
        browser.close()

    out = STILLS_OUT / "stills_3d_grid.jpg"
    grid.save(out, quality=92)
    print("3D stills grid saved:", out)


def render_video(url: str, w: int, h: int, fps: int, seconds: float, out_mp4: Path) -> None:
    VIDEO_OUT.mkdir(parents=True, exist_ok=True)
    n_frames = int(round(fps * seconds))
    ff = find_ffmpeg()

    cmd = [
        ff,
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]

    with sync_playwright() as pw:
        browser = launch_webgl_browser(pw)
        page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        page.goto(url, wait_until="networkidle")
        page.wait_for_function("window.__ready3D === true", timeout=15000)

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert proc.stdin is not None
        try:
            for i in range(n_frames):
                p = i / max(1, n_frames - 1)
                page.evaluate(f"window.__setProgress({p:.6f})")
                jpg = page.screenshot(type="jpeg", quality=96)
                proc.stdin.write(jpg)
        finally:
            proc.stdin.close()
            rc = proc.wait()
            browser.close()
            if rc != 0:
                raise RuntimeError(f"ffmpeg failed with exit code {rc}")

    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"Rendered TRUE-3D {out_mp4.name} ({w}x{h} @ {fps}fps, {n_frames} frames, {mb:.2f} MB)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--desktop", action="store_true")
    ap.add_argument("--mobile", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--seconds", type=float, default=10.0)
    args = ap.parse_args()

    httpd, port = start_server()
    url = f"http://127.0.0.1:{port}/portlash/render3d.html"
    try:
        if args.stills or not (args.desktop or args.mobile or args.all):
            render_stills(url)
        if args.desktop or args.all:
            render_video(url, 1920, 1080, args.fps, args.seconds, VIDEO_OUT / "vertikal-360-1080p.mp4")
        if args.mobile or args.all:
            render_video(url, 1080, 1920, args.fps, args.seconds, VIDEO_OUT / "vertikal-360-telefon.mp4")
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
