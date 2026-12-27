from bank import pack, pcm, save
from config import party_root, private
from pathlib import Path
import numpy as np
from PIL import Image
from PIL import ImageDraw
from functools import lru_cache
import os, sys

root = Path.cwd()
party = party_root()
os.chdir(party / "performance-v2")
sys.path.insert(0, str(Path.cwd()))
import wall, art, show

os.chdir(root)

allframes = np.memmap("tiles.rgb", "u1", "r", shape=(1800, 12, 120, 160, 3))
x = pcm()
terms = [
    (float(s.split(" ", 1)[0]), s.split(" ", 1)[1].split("|"))
    for s in Path("titles.txt").read_text().splitlines()
]
assert all(len(h) == 4 for _, h in terms)


def title(j, q):
    art.init(160, 120, 1)
    wall.flurry(q * 13)
    wall.trees(q)
    wall.lights(q)
    line = terms[q][1][j]
    w = line.split() if len(line) > 6 and len(line.split()) == 2 else [line]
    for n, word in enumerate(w):
        y = 57 + (2 * n + 1 - len(w)) * 19
        for off, col in [(3, 0), (0, [6, 4, 3, 6][j])]:
            art.text(80, y + off, word, 38 if len(w) > 1 else 66, col, "d", 149)
    art.rect(0, 99, 160, 21, 0)
    art.text(
        80,
        109,
        (
            ["FROM", "THE", "NIGHT", "SHIFT"]
            if q >= 38
            else ["WASI", "RIVER", "BLUEGRASS", "1987"]
        )[j],
        12,
        15,
        "m",
    )
    return art.color(art.im)


@lru_cache(None)
def picture(s):
    name = s.split(":")[0]
    path = (
        party
        / ("encore" if (party / "encore" / f"{name}.png").exists() else "regalia")
        / (name + ".png")
    )
    im = Image.open(path).convert("RGB")
    w, h = im.size
    x = float(s.split(":")[1]) if ":" in s else 0.5
    z = float(s.split(":")[2]) if s.count(":") == 2 else 1
    a = int(h / z * 0.667)
    b = int(h / z * 0.5)
    cx = min(w - a, max(a, round(w * x)))
    cy = min(h - b, max(b, int(h * 0.42)))
    return im.crop((cx - a, cy - b, cx + a, cy + b)).resize((160, 120), 1)


# Independent shots per tube, no characters or text divided by the cabinet rails.
parts = [
    (0, "opening:0.23 leader fourband intern:0.24"),
    (4.2, "intern:0.23 @1 @2 @3"),
    (9.5, "duet:0.24 leader:0.55:1.35 five intern:0.23"),
    (14.7, "@0 leader @2 mugs"),
    (23.5, "outfall @1 @2 leader"),
    (28.58, "intern:0.23 @1 @2 outfall"),
    (32.7, "@0 @1 @2 @3"),
    (36.7, "outfall @1 @2 intern:0.23"),
    (40.6, "@0 @1 @2 @3"),
    (45.2, "duet:0.22 five leader intern:0.23"),
    (49, "ray:0.37 @1 @2 outfall"),
    (53.5, "ray:0.27 @1 @2 intern:0.23"),
    (56.7, "ray:0.27 @1 @2 intern:0.23"),
    (61.2, "outfall ray:0.62 mugs leader"),
    (64.5, "mugs @1 @2 ray:0.78"),
    (72.7, "duet:0.22 five leader intern:0.23"),
    (76.4, "chair @1 @2 fourband"),
    (80.9, "leader trio five intern:0.23"),
    (84.3, "@0 @1 @2 @3"),
    (89.5, "apology:0.23 chair ray:0.62 mugs"),
    (92.1, "apology:0.23 @1 @2 ray:0.62"),
    (98, "coffee @1 @2 mugs"),
    (106.3, "leader mugs coffee intern:0.23"),
    (108.3, "@0 @1 @2 @3"),
    (113.6, "@0 @1 @2 @3"),
    (117.1, "chair @1 @2 fourband"),
    (121.5, "duet:0.22 leader five fourband:0.83:1.7"),
    (123.3, "coffee key:0.73 intern:0.23 leader"),
    (128.5, "leader trio five intern:0.23"),
    (133.5, "@0 @1 @2 @3"),
    (137.8, "outfall @1 @2 mugs"),
    (148.25, "duet:0.22 leader trio fourband"),
]


def select(j, t):
    c = j % 4
    if j < 4:
        return ("title", max(q for q, (a, _) in enumerate(terms) if a <= t))
    e = min(1.0, float(show.power[round(t * 24)]))
    if 19.75 <= t < 23.5 or 139.83 <= t < 148.25:
        if j >= 8:
            return ("scope", round(t * 12))
        return ("band", round(t * 6) % 9, round(e * 2) * 2)
    if j >= 8:
        return ("band", round(t * 6) % 9, round(e * 2) * 2)
    a, scene = next((a, n) for a, n in reversed(parts) if a <= t)
    shot = scene.split()[c]
    if not shot.startswith("@"):
        return ("pic", shot)
    if a == 92.1:
        return ("story", a, round(min(3, max(0, t - 93)) * 3))
    if a == 64.5:
        return ("story", a, round(min(4, max(0, t - 68))))
    if a in (98, 76.4, 117.1, 32.7, 36.7):
        return ("story", a, min(5, int((t - a) * 2)))
    return ("story", a, int((t - a) * 3) % 4)


sys.path.insert(0, str(private("WALL_STORY")))
import story as st

st.levels = [
    np.array([np.sin(i * 0.51 + j) ** 2 for i in range(1800)]) for j in range(3)
]
st.active = np.ones(1800)
st.jaw = np.array([i % 4 for i in range(1800)])


def scene(a, k, c):
    i = round(a * 12) + k
    st.i = i
    st.im = Image.new("RGB", (480, 165), st.K)
    st.d = ImageDraw.Draw(st.im)
    st.d.fontmode = "1"

    def showpic(fun, u, left=0, right=320):
        fun(i * 2, u, 0.7)
        return art.color(art.im).crop((left, 0, right, 180)).resize((160, 120), 0)

    def crop(l, r, b=165, y=0):
        return st.im.crop((l, y, r, b)).resize((160, 120), 0)

    if a in (4.2, 14.7, 32.7, 137.8):
        if c == 2 and a in (4.2, 14.7):
            st.stage(i, 14)
            return crop(0, 220)
        st.sky(i, a == 137.8)
        st.snow(i)
        if a == 32.7:
            if c == 1:
                st.stairs(193 + k, True)
                return crop(179, 399)
            if c == 2:
                return showpic(show.landscape, k / 5, 110)
        return crop(0, 220) if c in (0, 1) else crop(260, 480)
    if a in (23.5, 28.58, 36.7):
        if a == 36.7:
            return showpic(
                show.landscape, 1, 0 if c == 1 else 134, 160 if c == 1 else 320
            )
        if c == 2:
            return showpic(show.rails, 0.25 * k, 24, 252)
        st.stairs(i, False)
        return crop(120, 340)
    if a == 40.6 or a == 108.3:
        st.room(325 + 4 * k if a == 40.6 else 1050 + k, 4 if a == 40.6 else 12)
        if c == 3:
            return picture("mugs")
        return crop(
            *[(5, 150), (150, 294), (295, 449), (338, 444)][c], b=104 if c == 3 else 165
        )
    if a in (49, 53.5, 56.7):
        st.pump(i, 5 if a == 49 else 6)
        if a == 53.5 and c == 1:
            return showpic(show.pump, 0.5 + k / 10, 42, 278)
        if a == 56.7 and c == 2:
            return showpic(show.rails, 0.25 * k, 24, 252)
        if a == 49:
            return crop(0, 135, 143) if c == 1 else crop(339, 475, 143)
        return crop(124, 353, 142)
    if a in (64.5, 92.1):
        st.minutes(533 + 10 * k if a == 64.5 else 876 + 5 * k, 7 if a == 64.5 else 10)
        if c == 1:
            return crop(88, 394)
        if a == 92.1:
            return showpic(show.seat, k / 9, 38, 282)
        st.pump(i, 5)
        return crop(142, 342, 143)
    if a in (76.4, 117.1, 98):
        if a == 98 and c == 2:
            return picture("intern:0.23")
        if a == 98:
            return showpic(
                show.coffee,
                100.14 + 0.31 * k,
                0 if c == 1 else 160,
                160 if c == 1 else 320,
            )
        if c == 1:
            return showpic(show.seat, k / 5, 38, 282)
        st.room(306 + 4 * k, 4)
        return crop(269, 480)
    if a in (84.3, 113.6):
        st.stage(i, 9 if a == 84.3 else 13)
        if c == 0:
            return crop(0, 197)
        center = [0, 238, 324, 411][c]
        return crop(center - 43, center + 43, 147, 36)
    if a == 133.5:
        st.finale(1280 + k * 5)
        return (
            crop(0, 220)
            if c == 0
            else crop(260, 480)
            if c == 3
            else showpic(
                show.finale, 0.15 * k, 0 if c == 1 else 160, 160 if c == 1 else 320
            )
        )
    raise ValueError(a)


def make(j, key):
    kind, v, *arg = key
    c = j % 4
    if kind == "title":
        return title(c, v)
    if kind == "pic":
        return picture(v)
    if kind == "band":
        return wall.performer(c, v, arg[0] / 4, 0).resize((160, 120), 0)
    if kind == "scope":
        return Image.fromarray(allframes[min(v, 1777), j])
    return scene(v, arg[0], c)


for j in range(12):
    keys = [select(j, (k // 2) / 5) for k in range(1500)]
    if j >= 8:
        keys = [
            (
                "scope",
                max(238, min(280, v // 7 * 7 + 3))
                if v < 500
                else max(1679, min(1777, v // 7 * 7 + 3)),
            )
            if kind == "scope"
            else (kind, v, *a)
            for kind, v, *a in keys
        ]
    uniq = list(dict.fromkeys(keys))
    frames = [pack(make(j, key)) for key in uniq]
    print(len(uniq), sum(map(len, frames)), flush=True)
    save(j, frames, [uniq.index(key) for key in keys], x)
