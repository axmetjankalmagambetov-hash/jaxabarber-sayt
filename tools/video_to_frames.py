"""Cut a short square video into the hero frames of a master's site.

    python tools/video_to_frames.py ustalar/jaxabarber/video/mashinka-higgsfield.mp4 jaxabarber

Quality pipeline (owner, 2026-11-14: "the clipper looks soft"): the source is decoded once at full quality,
denoised (nlmeans: removes the codec's blocking and mush), scaled up with Lanczos to the largest set, sharpened
with Contrast Adaptive Sharpening, then every set is resized from that master with Lanczos and encoded twice:

    ustalar/<slug>/kadrlar/s/NNN.avif|webp   480 px   instant preview, loads first
    ustalar/<slug>/kadrlar/m/NNN.avif|webp  1080 px   phones
    ustalar/<slug>/kadrlar/d/NNN.avif|webp  1440 px   laptops and desktops

motion.js picks AVIF when the browser decodes it (WebP otherwise) and the set by the DRAWN size in device pixels,
so the browser never stretches a small frame. Behind the content the page runs these frames back and forth.
Then `python build.py <slug>` copies them into dist/<slug>/kadrlar.
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

USTALAR = Path(__file__).resolve().parent.parent / "ustalar"
MASTER = 1440
SETS = {  # folder -> (pixels, avif quality, webp quality)
    "s": (480, 55, 72),
    "m": (1080, 60, 82),
    "d": (1440, 62, 84),
}
FILTERS = (f"nlmeans=s=2.2:p=5:r=11,"
           f"scale={MASTER}:{MASTER}:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int,"
           f"crop={MASTER}:{MASTER},cas=0.55")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video")
    parser.add_argument("slug", help="the master's folder in ustalar/")
    args = parser.parse_args()
    OUT = USTALAR / args.slug / "kadrlar"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", args.video, "-vf", FILTERS,
                        str(Path(tmp) / "%04d.png")], check=True)
        source = sorted(Path(tmp).glob("*.png"))
        if len(source) < 2:
            raise SystemExit("no frames in the video")
        for folder in SETS:
            shutil.rmtree(OUT / folder, ignore_errors=True)
        totals = {name: {"avif": 0, "webp": 0} for name in SETS}
        for name in SETS:
            (OUT / name).mkdir(parents=True)
        for index, path in enumerate(source):
            master = Image.open(path).convert("RGB")
            for name, (size, q_avif, q_webp) in SETS.items():
                image = master if size == MASTER else master.resize((size, size), Image.LANCZOS)
                for fmt, kwargs in (("avif", {"quality": q_avif, "speed": 6}), ("webp", {"quality": q_webp, "method": 6})):
                    target = OUT / name / f"{index:03d}.{fmt}"
                    image.save(target, fmt.upper(), **kwargs)
                    totals[name][fmt] += target.stat().st_size
        for name, (size, *_rest) in SETS.items():
            sums = ", ".join(f"{fmt} {kb / 1024:.0f} KB" for fmt, kb in totals[name].items())
            print(f"{name}: {len(source)} frames {size}px ({sums})")


if __name__ == "__main__":
    main()
