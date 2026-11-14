"""Cut a short square video into the hero frames of a master's site.

    python tools/video_to_frames.py ustalar/jaxabarber/video/mashinka-higgsfield.mp4 jaxabarber

Quality pipeline (owner, 2026-11-14: "the clipper looks soft"): the source is decoded once at full quality,
denoised (nlmeans: removes the codec's blocking and mush), scaled up with Lanczos to the largest set, sharpened
with Contrast Adaptive Sharpening, then every set is resized from that master with Lanczos and encoded twice:

    ustalar/<slug>/kadrlar/s/NNN.avif|webp   480 px   instant preview, loads first
    ustalar/<slug>/kadrlar/m/NNN.avif|webp  1080 px   phones
    ustalar/<slug>/kadrlar/d/NNN.avif|webp  1440 px   laptops and desktops
    ustalar/<slug>/kadrlar/p/NNN.avif|webp   560 px   phones: decoded whole up front, so a swipe never shows a blurry frame

No square (owner, 2026-11-13: "a square behind the clipper and a red circle behind it"): the near-uniform dark
background of the video (#1a191c) is keyed out with a soft ramp (ffmpeg colorkey), the outer 6 % of every side fades
out, and the result is laid on the PAGE black #0a0a0b. The frames stay opaque (an alpha plane tripled the bytes and
slowed WebP encoding 20x), but their background IS the page colour, so a frame and the page meet with no edge at any
angle; clipper.js draws the red glow over them with "lighten", which only lights the black around the clipper.

static/clipper.js decodes the frames off the main thread at the DRAWN size, picks the format that decodes faster on
the device and the set by the drawn size in device pixels, so the browser never stretches a small frame.
Then `python build.py <slug>` copies them into dist/<slug>/kadrlar.
"""
import argparse
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageChops

USTALAR = Path(__file__).resolve().parent.parent / "ustalar"
MASTER = 1440
SETS = {  # folder -> (pixels, avif quality, webp quality)
    "s": (480, 55, 72),
    "m": (1080, 60, 82),
    "d": (1440, 62, 84),
    "p": (560, 58, 80),   # phones: the drawn size, decoded whole and kept ready (owner, 2026-11-14: "jerky on swipe")
}
BACKGROUND = "0x1A191C"   # the video's flat background
PAGE = (10, 10, 11)         # the page black of motion.css (--ink #0a0a0b): the frames' new background
KEY = "0.045:0.10"          # colorkey similarity : blend (soft ramp, keeps the clipper's own dark parts)
FEATHER = 0.06              # the outer 6 % of every side fades into the page black: no straight edge anywhere
FILTERS = (f"nlmeans=s=2.2:p=5:r=11,"
           f"scale={MASTER}:{MASTER}:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int,"
           f"crop={MASTER}:{MASTER},cas=0.55,colorkey={BACKGROUND}:{KEY},format=rgba")


def edge_mask(size: int) -> Image.Image:
    """1 inside, a linear fade to 0 over the outer FEATHER of every side."""
    ramp = max(1, round(size * FEATHER))
    line = Image.new("L", (size, 1))
    line.putdata([round(255 * min(1, (i + 0.5) / ramp, (size - i - 0.5) / ramp)) for i in range(size)])
    across = line.resize((size, size))
    return ImageChops.darker(across, across.transpose(Image.Transpose.TRANSPOSE))


def encode(job: tuple[int, str, str, tuple[str, ...]]) -> dict:
    """One video frame -> the chosen sets in AVIF and WebP (run in parallel, one process per core)."""
    index, path, out, chosen = job
    out = Path(out)
    keyed = Image.open(path).convert("RGBA")
    keyed.putalpha(ImageChops.multiply(keyed.getchannel("A"), edge_mask(MASTER)))
    master = Image.alpha_composite(Image.new("RGBA", keyed.size, PAGE + (255,)), keyed).convert("RGB")
    sizes = {}
    for name, (size, q_avif, q_webp) in SETS.items():
        if name not in chosen:
            continue
        image = master if size == MASTER else master.resize((size, size), Image.LANCZOS)
        for fmt, kwargs in (("avif", {"quality": q_avif, "speed": 6}), ("webp", {"quality": q_webp, "method": 6})):
            target = out / name / f"{index:03d}.{fmt}"
            image.save(target, fmt.upper(), **kwargs)
            sizes[(name, fmt)] = target.stat().st_size
    return sizes


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video")
    parser.add_argument("slug", help="the master's folder in ustalar/")
    parser.add_argument("--sets", default=",".join(SETS), help="only these sets, e.g. --sets p (the others stay as they are)")
    args = parser.parse_args()
    chosen = tuple(name for name in args.sets.split(",") if name in SETS)
    OUT = USTALAR / args.slug / "kadrlar"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", args.video, "-vf", FILTERS,
                        str(Path(tmp) / "%04d.png")], check=True)
        source = sorted(Path(tmp).glob("*.png"))
        if len(source) < 2:
            raise SystemExit("no frames in the video")
        for folder in chosen:
            shutil.rmtree(OUT / folder, ignore_errors=True)
        totals = {name: {"avif": 0, "webp": 0} for name in chosen}
        for name in chosen:
            (OUT / name).mkdir(parents=True)
        jobs = [(index, str(path), str(OUT), chosen) for index, path in enumerate(source)]
        with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as pool:
            for sizes in pool.map(encode, jobs):
                for (name, fmt), size in sizes.items():
                    totals[name][fmt] += size
        for name, (size, *_rest) in SETS.items():
            if name not in chosen:
                continue
            sums = ", ".join(f"{fmt} {kb / 1024:.0f} KB" for fmt, kb in totals[name].items())
            print(f"{name}: {len(source)} frames {size}px ({sums})")


if __name__ == "__main__":
    main()
