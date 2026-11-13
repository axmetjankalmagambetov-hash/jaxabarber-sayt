"""Draft hero animation for the "motion" salon page: a hair clipper that turns once, comes apart and
reassembles. Rendered with plain Pillow (no 3D engine): boxes and prisms, painter's algorithm, flat shading
with a warm brass rim light on the page's graphite background.

    python tools/render_clipper_frames.py OUT_DIR            # -> OUT_DIR/{d,m,db,mb}/NNN.webp
    python tools/render_clipper_frames.py OUT_DIR --png DIR  # also PNG frames (to build an mp4 with ffmpeg)

HISTORY: this drawn draft was the source video for the one free Higgsfield generation
(ustalar/jaxabarber/video/mashinka-manba.mp4 -> mashinka-higgsfield.mp4). The live frames come from that real video
(tools/video_to_frames.py). Never write the draft into ustalar/<slug>/kadrlar.
"""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

FRAMES = 120
BG = (29, 30, 33)          # --ink of the page (#1d1e21): the frame melts into the hero
BRASS = (200, 162, 106)    # --brass (#c8a26a)
SIZES = {"d": 900, "m": 540}
SS = 2                     # supersampling



# ---------- tiny vector helpers ----------

def rot_x(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def rot_y(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)


def rot_z(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------- geometry: a part = faces (lists of points) + material + where it flies when the clipper opens ----------

def box(center, size, taper=1.0):
    """Faces of a box; `taper` shrinks the +x end (y and z)."""
    cx, cy, cz = center
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    pts = {}
    for sx in (-1, 1):
        k = taper if sx == 1 else 1.0
        for sy in (-1, 1):
            for sz in (-1, 1):
                pts[(sx, sy, sz)] = (cx + sx * hx, cy + sy * hy * k, cz + sz * hz * k)
    quads = [
        [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], [(-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)],
        [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)], [(-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)],
        [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)],
    ]
    return [[pts[k] for k in quad] for quad in quads]


def prism(center, radius, length, axis="x", sides=18):
    """A cylinder as a prism along `axis`."""
    cx, cy, cz = center
    ring = [(math.cos(2 * math.pi * i / sides) * radius, math.sin(2 * math.pi * i / sides) * radius) for i in range(sides)]

    def at(end, u, v):
        if axis == "x":
            return (cx + end, cy + u, cz + v)
        return (cx + v, cy + end, cz + u)  # axis y

    h = length / 2
    faces = []
    for i in range(sides):
        (u1, v1), (u2, v2) = ring[i], ring[(i + 1) % sides]
        faces.append([at(-h, u1, v1), at(-h, u2, v2), at(h, u2, v2), at(h, u1, v1)])
    faces.append([at(h, u, v) for u, v in ring])
    faces.append([at(-h, u, v) for u, v in reversed(ring)])
    return faces


MATTE = {"color": (48, 49, 55), "spec": 0.15, "rim": 0.3}
# The barber's own clipper (owner's photos, 2026-11-12): a red body, a darker knurled grip, gold blade, lever and cap.
RED = {"color": (186, 26, 40), "spec": 0.5, "rim": 0.2}
RED_GRIP = {"color": (150, 20, 34), "spec": 0.15, "rim": 0.2}
GOLD = {"color": (214, 176, 92), "spec": 0.8, "rim": 0.25}
STEEL = {"color": (176, 180, 188), "spec": 0.75, "rim": 0.35}
DARK_STEEL = {"color": (70, 73, 80), "spec": 0.5, "rim": 0.4}
COPPER = {"color": (190, 122, 78), "spec": 0.6, "rim": 0.3}


def half_prism(center, radius, length, top=True, sides=9):
    """Half of a cylinder along x (a body shell): the upper (y >= 0) or the lower half, closed, faces turned outwards."""
    cx, cy, cz = center
    start = -math.pi / 2 if top else math.pi / 2
    ring = [(math.cos(start + math.pi * i / sides) * radius, math.sin(start + math.pi * i / sides) * radius)
            for i in range(sides + 1)]
    h = length / 2

    def at(end, u, v):
        return (cx + end, cy + u, cz + v)

    faces = [[at(-h, *ring[i]), at(-h, *ring[i + 1]), at(h, *ring[i + 1]), at(h, *ring[i])] for i in range(sides)]
    faces.append([at(h, u, v) for u, v in ring])
    faces.append([at(-h, u, v) for u, v in ring])
    faces.append([at(-h, *ring[0]), at(h, *ring[0]), at(h, *ring[-1]), at(-h, *ring[-1])])  # the cut plane
    middle = (cx, cy + (radius * 0.4 if top else -radius * 0.4), cz)
    out = []
    for face in faces:
        centre = tuple(sum(p[i] for p in face) / len(face) for i in range(3))
        normal = cross(sub(face[1], face[0]), sub(face[2], face[0]))
        out.append(face if dot(normal, sub(centre, middle)) >= 0 else face[::-1])
    return out


def build_parts():
    parts = []

    def add(faces, material, fly, inner=False):
        # the model is built around x = 0.8; shift it so it turns around its own middle
        faces = [[(x - 0.8, y, z) for x, y, z in face] for face in faces]
        parts.append((faces, material, fly, inner))

    add(box((2.42, 0.0, 0.0), (0.62, 0.42, 1.0), taper=0.55), MATTE, (1.9, 0.0, 0.0))            # comb guard
    for i in range(9):                                                                                 # its tines
        z = -0.44 + i * 0.11
        add(box((2.86, -0.02, z), (0.3, 0.1, 0.045)), MATTE, (1.9, 0.0, 0.0))
    add(box((2.02, 0.05, 0.0), (0.3, 0.07, 0.94)), GOLD, (1.25, 0.25, 0.0))                        # gold moving blade
    for i in range(13):                                                                                # teeth
        z = -0.42 + i * 0.07
        add(box((2.2, 0.05, z), (0.13, 0.05, 0.035)), GOLD, (1.25, 0.25, 0.0))
    add(box((1.98, -0.06, 0.0), (0.42, 0.07, 1.0)), DARK_STEEL, (0.85, -0.25, 0.0))               # fixed blade
    add(box((1.42, 0.0, 0.0), (0.78, 0.7, 0.96), taper=0.7), RED, (0.42, 0.0, 0.0))               # head housing
    add(box((1.38, 0.335, 0.0), (0.46, 0.04, 0.34)), GOLD, (0.42, 0.55, 0.0))                     # the gold name plate
    add(half_prism((0.45, 0.0, 0.0), 0.44, 1.2, top=True), RED, (0.0, 1.05, 0.0))                 # glossy shell, top
    add(half_prism((0.45, 0.0, 0.0), 0.44, 1.2, top=False), RED, (0.0, -1.05, 0.0))               # glossy shell, bottom
    add(half_prism((-0.65, 0.0, 0.0), 0.43, 1.0, top=True), RED_GRIP, (-0.2, 1.05, 0.0))          # knurled grip, top
    add(half_prism((-0.65, 0.0, 0.0), 0.43, 1.0, top=False), RED_GRIP, (-0.2, -1.05, 0.0))        # knurled grip, bottom
    add(box((0.5, 0.43, 0.0), (0.34, 0.06, 0.22)), GOLD, (0.0, 1.5, 0.0))                         # the gold switch
    add(prism((0.55, 0.0, 0.0), 0.2, 0.8), COPPER, (0.0, 0.0, 0.0), inner=True)                    # motor
    add(prism((0.05, 0.0, 0.0), 0.08, 0.3), STEEL, (0.0, 0.0, 0.0), inner=True)                    # shaft
    add(prism((-0.6, 0.0, 0.0), 0.19, 0.9), DARK_STEEL, (-0.25, 0.0, 0.0), inner=True)             # battery
    add(prism((-1.28, 0.0, 0.0), 0.44, 0.26), GOLD, (-1.05, 0.0, 0.0))                             # gold bottom cap
    add(box((1.15, -0.08, 0.5), (0.75, 0.22, 0.07)), GOLD, (0.0, 0.0, 0.85))                      # gold taper lever
    for x, z in ((1.25, 0.36), (1.25, -0.36), (1.6, 0.3), (1.6, -0.3)):                           # screws
        add(prism((x, 0.37, z), 0.045, 0.05, axis="y", sides=10), GOLD, (0.42, 1.9, 0.0))
    return parts


PARTS = build_parts()
LIGHT = norm((-0.45, 0.75, 0.55))
HALF = norm((LIGHT[0], LIGHT[1], LIGHT[2] + 1.0))
CAMERA_Z = 11.0


def shade(material, normal):
    diffuse = max(0.0, dot(normal, LIGHT))
    facing = max(0.0, normal[2])
    rim = (1.0 - facing) ** 2.4 * material["rim"]
    spec = max(0.0, dot(normal, HALF)) ** 24 * material["spec"]
    out = []
    for base, warm in zip(material["color"], BRASS):
        value = base * (0.2 + 0.86 * diffuse) + warm * rim + 255 * spec
        out.append(int(max(0, min(255, value))))
    return tuple(out)


def pose(point, fly, opened, yaw, roll=24.0, pitch=16.0):
    p = (point[0] + fly[0] * opened, point[1] + fly[1] * opened, point[2] + fly[2] * opened)
    p = rot_y(p, yaw)
    p = rot_z(p, math.radians(roll))   # the long axis sits on a diagonal
    return rot_x(p, math.radians(pitch))


LOOP_FRAMES = 180


def burst(part_faces):
    """Where a part flies in the "burst" opening: straight away from the middle of the clipper."""
    pts = [p for face in part_faces for p in face]
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    return (c[0] * 0.75, c[1] * 2.6 + (0.35 if c[1] >= 0 else -0.35), c[2] * 2.2)


def motion(index: int, loop: bool):
    """(yaw rad, roll deg, pitch deg, opened 0..1, burst weight 0..1) of a frame.
    Hero: one eased turn, apart in the middle, whole at the end. Loop (plays behind the content, repeats seamlessly
    and starts in the hero's last pose): the clipper tumbles on all three axes and opens twice, each time differently."""
    if not loop:
        t = index / (FRAMES - 1)
        yaw = math.radians(-38 + 360 * (t * t * (3 - 2 * t)))
        return yaw, 24.0, 16.0, smooth(0.14, 0.5, t) * (1.0 - smooth(0.68, 0.92, t)), 0.0
    u = index / LOOP_FRAMES
    turn = 2 * math.pi * u
    yaw = math.radians(-38 - 360 * u + 55 * math.sin(2 * turn))
    roll = 24 + 70 * math.sin(turn) * math.sin(turn) - 30 * math.sin(2 * turn)
    pitch = 16 + 48 * math.sin(2 * turn) + 22 * math.sin(3 * turn)
    opened = math.sin(turn) ** 2
    opened = opened * opened * (3 - 2 * opened)
    return yaw, roll, pitch, opened, 1.0 if u < 0.5 else 0.0


def render(index: int, size: int, loop: bool = False) -> Image.Image:
    yaw, roll, pitch, opened, burst_w = motion(index, loop)
    ring = 0  # the brass ring is drawn by motion.js (so the loop can start from the hero's last frame)
    px = size * SS
    scale = px * (1.0 - 0.42 * opened) * 0.2 * CAMERA_Z
    image = Image.new("RGB", (px, px), BG)

    # soft floor shadow and, at the end, the brass ring behind the clipper
    glow = Image.new("L", (px, px), 0)
    g = ImageDraw.Draw(glow)
    width = px * (0.3 + 0.12 * opened)
    g.ellipse((px / 2 - width, px * 0.83, px / 2 + width, px * 0.89), fill=110)
    shadow = glow.filter(ImageFilter.GaussianBlur(px * 0.03))
    image.paste((16, 17, 19), mask=shadow)
    if ring > 0:
        halo = Image.new("L", (px, px), 0)
        h = ImageDraw.Draw(halo)
        r = px * 0.44
        h.ellipse((px / 2 - r, px / 2 - r, px / 2 + r, px / 2 + r), outline=int(255 * ring), width=max(2, px // 220))
        soft = halo.filter(ImageFilter.GaussianBlur(px * 0.012))
        image.paste(BRASS, mask=soft.point(lambda v: int(v * 0.55)))
        image.paste((226, 196, 148), mask=halo)

    drawn = []
    for part_faces, material, fly, inner in PARTS:
        if burst_w:
            fly = burst(part_faces)
        if inner and opened < 0.03:
            continue  # closed: the motor and the battery are inside the shell
        faces = []
        for face in part_faces:
            pts = [pose(p, fly, opened, yaw, roll, pitch) for p in face]
            normal = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
            view = (-pts[0][0], -pts[0][1], CAMERA_Z - pts[0][2])
            if dot(normal, view) <= 0:
                continue  # back face
            depth = sum(p[2] for p in pts) / len(pts)
            flat = [(px / 2 + p[0] * scale / (CAMERA_Z - p[2]), px / 2 - p[1] * scale / (CAMERA_Z - p[2])) for p in pts]
            faces.append((depth, flat, shade(material, normal)))
        if faces:
            # painter's algorithm per part (parts never intersect); inner parts go behind the shells around them
            middle = sum(f[0] for f in faces) / len(faces) - (0.7 if inner else 0.0)
            drawn.append((middle, sorted(faces, key=lambda item: item[0])))
    draw = ImageDraw.Draw(image)
    for _, faces in sorted(drawn, key=lambda item: item[0]):
        for _, flat, color in faces:
            draw.polygon(flat, fill=color)
    return image.resize((size, size), Image.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", help="output folder (NOT ustalar/<slug>/kadrlar)")
    parser.add_argument("--png", help="also write PNG frames of the large size into this folder")
    args = parser.parse_args()
    OUT = Path(args.out)
    jobs = [(name, size, False, FRAMES) for name, size in SIZES.items()]
    jobs += [(name + "b", size, True, LOOP_FRAMES) for name, size in SIZES.items()]  # db / mb: the loop
    for name, size, loop, count in jobs:
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        total = 0
        for index in range(count):
            frame = render(index, size, loop)
            path = folder / f"{index:03d}.webp"
            frame.save(path, "WEBP", quality=74, method=6)
            total += path.stat().st_size
            if args.png and name == "d":
                Path(args.png).mkdir(parents=True, exist_ok=True)
                frame.save(Path(args.png) / f"{index:03d}.png")
        print(f"{name}: {count} frames {size}px, {total / 1024:.0f} KB")


if __name__ == "__main__":
    main()
