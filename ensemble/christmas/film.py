import sys, json, subprocess as sp
from pathlib import Path as P
from functools import lru_cache
import numpy as np, cv2 as cv
from PIL import Image, ImageDraw, ImageFont

from fixture import cabinet

d = P("render")
d.mkdir(exist_ok=True)
audit = json.loads(P("take/audit.json").read_text())
nodes = [c["node"] for c in audit["cells"]]
starts = np.array(audit["start_us"])
off = round(starts[0] * 0.02205)
sig = np.stack(
    [np.fromfile("take/%d.f32" % j, "<f4")[off : off + 150 * 22050] for j in range(12)]
)
wall = np.memmap("take/wall.rgb", "u1", "r", shape=(1540, 720, 1280, 3))[
    audit["first_frame"] :
][:1500]
boot = P("startup.log").read_text().splitlines()
last = [int(l.split()[3]) for l in boot if l.startswith("LOGIN")]
la = [json.loads(l[l.index("[") :]) for l in boot if l.startswith("LAUNCH")]
assert len(last) == 12 and la[-1] == [5] * 12
K = "#06131d"
B = "#102835"
T = "#56efd1"
G = "#ffcf63"
R = "#ff8665"
W = "#ecf3e9"
M = "#97b8c6"
L = "#254353"


@lru_cache(None)
def font(size, style):
    return ImageFont.truetype(
        "/System/Library/Fonts/"
        + [
            "Menlo.ttc",
            "Supplemental/DIN Condensed Bold.ttf",
            "Supplemental/DIN Alternate Bold.ttf",
        ][style],
        size,
    )


def box(x, y, w, h, col):
    draw.rectangle((x, y, x + w - 1, y + h - 1), col)


def put(x, y, s, size=24, c=W, style=0, anchor="lm"):
    f = font(size, style)
    assert x + f.getlength(s) <= 1601 or anchor != "lm", (s, x)
    draw.text((x, y), s, c, f, anchor=anchor)


def paste(a, x, y, w, h, near=False):
    im.paste(
        Image.fromarray(
            cv.resize(
                a, (w, h), interpolation=cv.INTER_NEAREST if near else cv.INTER_AREA
            )
        ),
        (x, y),
    )


@lru_cache(90)
def get(name):
    return np.fromfile("boot/" + name, "u1").reshape(-1, 640, 4)[:, :, :3]


def base(title, tag, t):
    global im, draw
    im = Image.new("RGB", (1600, 900), K)
    draw = ImageDraw.Draw(im)
    box(0, 0, 1600, 6, T)
    box(39, 35, 8, 57, G)
    put(66, 67, title, 57, W, 1)
    put(1560, 46, "WRBG   /   LEAVE THE LIGHT ON", 22, T, 0, "rm")
    put(1560, 81, tag, 20, M, 0, "rm")
    box(40, 111, 1520, 2, L)


def foot(a, b):
    box(40, 806, 1520, 2, L)
    put(40, 852, a, 26, W, 2)
    put(1560, 852, b, 22, G, 0, "rm")


def intro(n):
    if n < 22:
        base("LEAVE THE LIGHT ON", "WRBG   /   BEHIND THE SCENES", n)
        paste(cabinet(wall[n, :, :, ::-1])[:, :, ::-1], 40, 149, 1088, 612)
        put(1164, 200, "12", 116, G, 1)
        put(1164, 304, "ICON2s", 74, T, 1)
        put(1164, 401, "ONE SONG", 55, W, 1)
        put(1164, 471, "11 HANDOFFS", 55, W, 1)
        for b in range(12):
            x = 1167 + (b % 4) * 93
            y = 541 + (b // 4) * 60
            box(x, y, 80, 50, T if b <= n * 0.6 else B)
            put(x + 40, y + 26, str(nodes[b]), 24, K if b <= n * 0.6 else M, 0, "mm")
        foot("The Treatment Plant Safety Committee Band", "QNX 2    /    ARCNET")
    elif n < 85:
        base(
            "TWELVE ICON2s   /   ONE LEXICON",
            "STARTUP CAPTURE   +   TIME COMPRESSED",
            n,
        )
        for j, node in enumerate(nodes):
            x = 40 + 383 * (j % 4)
            y = 128 + 224 * (j // 4)
            m = min(last[j], max(0, round((n - 22 - j * 0.72) * 1.39)))
            a = get(f"{j}-{m}.rgb")
            box(x, y, 370, 213, B)
            put(x + 11, y + 17, f"NODE {node}", 19, T)
            put(x + 357, y + 17, "LOGIN" if m == last[j] else "BOOT", 18, G, 0, "rm")
            paste(a, x + 5, y + 34, 360, 174)
        foot("Each workstation boots QNX over ARCNET.", "12 CLIENTS   /   1 FILESERVER")
    elif n < 140:
        base("FROM LOGIN TO THE QNX SHELL", "STARTUP CAPTURE   +   COMMAND ROWS", n)
        for j, node in enumerate(nodes):
            x = 40 + 383 * (j % 4)
            y = 130 + 224 * (j // 4)
            box(x, y, 370, 208, B)
            put(x + 18, y + 32, f"NODE {node}   /   CRT {j + 1:02d}", 22, T)
            stage = n - 85 - j // 3
            if stage < 6:
                row = get(f"{j}-{last[j]}.rgb")[-10:]
            elif stage < 16:
                row = get(f"shell{j}")
            else:
                row = get(f"cmd{j}-11")
            paste(row[:, :216], x + 11, y + 76, 348, 30, True)
            put(
                x + 18,
                y + 158,
                "LOGIN"
                if stage < 6
                else "SHELL READY"
                if stage < 16
                else "EXECUTE"
                if n < 115
                else "MODE 5"
                if la[min(len(la) - 1, int((n - 115) * len(la) / 22))][j] == 5
                else "READING BANK",
                21,
                G,
            )
            if n >= 115 and la[min(len(la) - 1, int((n - 115) * len(la) / 22))][j] == 5:
                paste(get(f"active{j}")[:, ::2], x + 250, y + 116, 104, 78)
        foot(
            "The last argument selects the workstation’s part."
            if n < 115
            else "The screen changes to 16-colour mode when its bank is ready.",
            "CREDENTIAL ENTRY OMITTED",
        )
    else:
        base(
            "ARCNET   /   LOCK THE BAND",
            "SYSLOG   +   RECONSTRUCTED FROM GUEST REPORTS",
            n,
        )
        put(40, 166, "NODE 24", 46, G, 1)
        put(232, 166, "SUNOBAND", 40, T, 1)
        put(40, 219, "Each of 11 peers measures four round trips.", 30, W, 2)
        put(40, 266, "The fastest reply sets its clock offset.", 30, W, 2)
        for j, node in enumerate(nodes):
            x = 40 + j % 6 * 125
            y = 339 + j // 6 * 116
            box(x, y, 112, 90, B)
            put(x + 56, y + 30, str(node), 34, W, 0, "mm")
            if j:
                for q in range(4):
                    box(
                        x + 12 + q * 23,
                        y + 64,
                        18,
                        9,
                        T if (j - 1) * 4 + q <= (n - 140) * 1.55 else L,
                    )
            else:
                put(x + 56, y + 66, "LEADER", 17, G, 0, "mm")
        put(40, 626, "44 PROBES", 47, T, 1)
        put(40, 692, "One release. Twelve local sample clocks.", 31, W, 2)
        put(40, 754, "Silent count-in    /    8,100 samples on node 24", 20, M)
        put(850, 167, "DAC STARTS   /   µs AFTER FIRST", 23, G)
        for j, node in enumerate(nodes):
            y = 223 + j * 43
            u = int(starts[j] - min(starts))
            put(850, y, f"{node}", 22, W)
            box(923, y - 2, 482, 4, L)
            box(923 + round(u * 472 / max(1, np.ptp(starts))), y - 10, 9, 20, T)
            put(1540, y, f"+{u}", 23, W, 0, "rm")
        foot(
            "The performance starts on the guest clocks.",
            f"{np.ptp(starts)} µs START SPREAD",
        )
    return np.asarray(im)


def monitor(k, h):
    t = k / 10
    z = h * 12.5
    out = h - 1
    inc = h
    base(
        "SYSLOG   /   DAC HANDOFF",
        f"RECONSTRUCTION   +   SONG {k // 600:02d}:{k // 10 % 60:02d}.{k % 10}",
        k,
    )
    paste(wall[k], 40, 150, 944, 531)
    box(40, 694, 944, 79, B)
    for j in range(12):
        active = j in [out, inc]
        col = R if j == out else T if j == inc else M
        if active:
            x = 40 + 236 * (j % 4)
            y = 150 + 177 * (j // 4)
            draw.rectangle((x, y, x + 235, y + 176), outline=col, width=5)
            box(x, y, 48, 33, col)
            put(x + 24, y + 16, str(nodes[j]), 23, K, 0, "mm")
        x = 52 + j * 77
        box(x, 705, 70, 56, col if active else K)
        put(x + 35, 733, str(nodes[j]), 26, K if active else M, 0, "mm")
    put(1020, 158, f"{nodes[out]}", 64, R, 1)
    put(1100, 158, ">", 54, W, 1)
    put(1154, 158, f"{nodes[inc]}", 64, T, 1)
    put(
        1555,
        158,
        "CROSSFADE" if k == h * 125 else ("SENDING" if t < z else "PLAYING"),
        25,
        G,
        0,
        "rm",
    )
    put(1020, 223, f"HANDOFF {h:02d} / 11     {int(z) // 60}:{z % 60:04.1f}", 23, M)
    for j, col, y in [(out, R, 290), (inc, T, 495)]:
        put(1020, y, f"NODE {nodes[j]}", 24, col)
        put(1555, y, "OUT" if j == out else "IN", 21, M, 0, "rm")
        box(1020, y + 27, 536, 128, B)
        # Measured waveforms over the same six-second window.
        a = sig[j, round((z - 3) * 22050) : round((z + 3) * 22050)]
        peak = np.maximum.reduceat(abs(a), np.arange(536) * len(a) // 536)
        for x, v in enumerate(peak):
            height = min(59, int(v * 314))
            box(1020 + x, y + 91 - height, 1, 1 + height * 2, col)
        for u in [263, 272]:
            box(1020 + u, y + 27, 1, 128, G)
        box(1020 + round((t - z + 3) * 536 / 6), y + 27, 3, 128, W)
    put(1020, 706, "DAC OUTPUT   /   6 SEC WINDOW", 22, W)
    put(1020, 747, "100 ms overlap", 25, G)
    put(1555, 747, "6.4 kHz", 22, M, 0, "rm")
    for j in range(12):
        box(40 + j * 127, 792, 120, 8, T if j == int(t / 12.5) else L)
    notes = [
        "Each ICON2 plays 12.5 seconds of the song.",
        "The red trace fades out as the green one fades in.",
        "The gold lines mark the 100 ms crossfade.",
        "All twelve sample clocks keep running, even during silence.",
        "Each machine stores just its own part of the recording.",
        "The file server loaded the music before the first note.",
        "Each sound chip plays 6,400 samples a second.",
        "Each screen follows its own audio counter.",
        "The white line tracks playback across both recordings.",
        "All twelve outputs share one recording timeline.",
        "Node 27 takes the last verse and the closing notes.",
    ]
    foot(notes[h - 1], "QNX 2    /    ARCNET")
    return np.asarray(im)


def mode(k):
    if k < 0:
        return "startup"
    h = round(k / 125)
    if 0 < h < 12 and abs(k - 125 * h) < 30:
        return f"log{h}"
    return (
        "cabinet"
        if int(k // 125) % 2 == 0 and not 197 <= k < 235 and k < 1399
        else "grid"
    )


def frame(n):
    k = n - 200
    tag = mode(k)
    if k < 0:
        return intro(n)
    if tag.startswith("log"):
        return monitor(k, int(tag[3:]))
    if tag == "cabinet":
        return cabinet(wall[k, :, :, ::-1])[:, :, ::-1]
    return cv.resize(wall[k], (1600, 900), interpolation=cv.INTER_NEAREST)


if __name__ == "__main__":
    if "test" in sys.argv:
        for n in [2, 80, 110, 162, 324]:
            Image.fromarray(frame(n)).resize((800, 450)).save(d / f"{n}.jpg")
        sys.exit()
    cmd = (
        "ffmpeg -v error -n -f rawvideo -s 1600x900 -r 10 -pix_fmt rgb24 -i - -i take/live.wav -af adelay=10000:all=1 -c:a aac -b:a 128k -c:v libx264 -preset veryfast -pix_fmt yuv420p -crf 15 -movflags +faststart".split()
        + [d / "Christmas-Wall-Syslog.mp4"]
    )
    with sp.Popen(cmd, stdin=sp.PIPE) as enc:
        for n in [*range(0, 200, 2), *range(200, 1700)]:
            enc.stdin.write(frame(n).tobytes())
        enc.stdin.close()
        assert enc.wait() == 0
