"""Editorial QSB monitor. Cold-start inserts, saved DACs, command banks and guest receipts."""

import bisect, json, re, struct, subprocess as sp, sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

b = Path(__file__).resolve().parents[1] / "build/qsb"
master = b / "QSB-5-Bit.mp4"
movie = b / "QSB-Syslog.mp4"
intro = 60
length = 1083


def read(name):
    return json.loads((b / (name + ".json")).read_text())


roles = read("score")
audit = read("audit")
shots = read("cuts")
pictures = read("pictures")
nodes = audit["report"]
assert len(nodes) == 32 and all(
    r["error"] == 0 and r["frames"] == length for r in nodes.values()
)
ids = [24, *range(16, 24), *range(25, 47), 1]
assert [p["node"] for p in roles] == ids[:9]
first = min(audit["first"])
spread = max(audit["first"]) - first
epoch = audit["first"][0] / 1e6
packets = [
    (int(t) + 0.2 - epoch, int(n))
    for t, n in re.findall(r"^(\d+)s (\d+) packets", (b / "take.log").read_text(), re.M)
]
assert len(packets) == 22
cuts = [round(float(t) * 5) for t, _, _ in shots]
offset = round(epoch * 22050)
hits = np.zeros((9, length), int)
notes = np.full((9, length), "---", object)
levels = []
for i, p in enumerate(roles):
    x = np.fromfile(b / f"{i}.f32", "<f4")[offset : offset + 4410 * length].reshape(
        -1, 4410
    )
    levels.append(
        np.clip(1 + 20 * np.log10(np.sqrt(np.mean(x * x, axis=1)) + 1e-8) / 60, 0, 1)
    )
    for tick, sub, gate, key, vel in struct.iter_unpack(
        "<HHHBB", (b / f"p{i}").read_bytes()
    ):
        if tick == 65535:
            break
        k = (tick * 320 + sub) // 1280
        hits[i, k] += 1
        notes[i, k] = (
            "D" + str(key)
            if i in (6, 7)
            else "C C# D D# E F F# G G# A A# B".split()[key % 12] + str(key // 12 - 1)
        )
    assert sum(hits[i]) == nodes[str(i)]["notes"] == p["events"]
total = hits.sum(axis=0).cumsum()
ops = []
for i in range(32):
    row = []
    for file in sorted(b.glob(f"d{i}x?")):
        blob = file.read_bytes()
        pos = 0
        while pos < len(blob):
            n = struct.unpack_from("<H", blob, pos)[0]
            pos += 2
            if n == 65535:
                break
            row.append(n)
            pos += 6 * n
        assert pos == len(blob)
    assert len(row) == length
    ops.append(row)
ops = np.array(ops)
navy = "#071424"
mid = "#102943"
ice = "#edf7ff"
dim = "#91b5ce"
gold = "#ffc55a"
mint = "#62e9c2"
blue = "#62bcff"
salmon = "#ff9371"


def stamp(f):
    return f"{f // 300:02}:{f // 5 % 60:02}.{2 * (f % 5)}"


@lru_cache(None)
def font(n, bold):
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", n, index=bold)


@lru_cache(None)
def tile(phase, i):
    h = 10 if phase == "launch" else 240
    im = Image.frombytes(
        "RGBA", (640, h), (b / f"startup/{phase}-{i}.rgba").read_bytes()
    ).convert("RGB")
    if h == 10:
        bg = im.getpixel((639, 0))
        col = np.flatnonzero(np.any(np.asarray(im) != bg, axis=(0, 2)))
        assert len(col) and col[-1] < 310, (phase, i, col[-1:])
        page = Image.new("RGB", (240, 180), bg)
        page.paste(im.crop((0, 0, 232, 10)).resize((232, 20), 0), (4, 80))
        return page
    if phase == "boot5":
        im = im.crop((160, 60, 480, 180))
    return im.resize((240, 180), 0)


def phase(f, i):
    if f >= 40 + i // 4:
        return "launch"
    if i == 31 or f >= 19 + i // 3:
        return "login"
    if f >= 1 + i // 2:
        return "boot5"
    return ""


def opening(f):
    im = Image.new("RGB", (1920, 720), "#020712")
    for i in range(32):
        p = phase(f, i)
        if p:
            im.paste(tile(p, i), (240 * (i % 8), 180 * (i // 8)))
    d = ImageDraw.Draw(im)
    for x in range(0, 1920, 240):
        d.line((x, 0, x, 719), fill="#01070f", width=2)
    for y in range(0, 720, 180):
        d.line((0, y, 1919, y), fill="#01070f", width=2)
    return im


events = []


def log(f, src, msg):
    events.append((f, src, msg))


log(0, "BOOT", "LEXICON 01  /  fileserver ready")
log(1, "ROM", "24 leads the network boot")
log(6, "ICON2", "Video boards  /  16 colours each")
log(12, "LAN", "Loading QNX from node 01")
for node, trial in re.findall(
    r"boot retry (\d+) (\d+)", (b / "startup.log").read_text()
):
    log(17, "RETRY", f"Node {node}  /  boot attempt {int(trial) + 1}")
log(19, "LOGIN", "First workstation at login")
log(29, "LOGIN", "31 workstations at login")
log(34, "TTY", "Authentication omitted")
log(37, "SHELL", "stty -edit")
log(40, "EXEC", "/blue/show /blue/r0 0")
log(47, "EXEC", "/blue/show /blue/r31 31")
log(52, "QNX", "QSBBAND  /  node 24 + 8 peers")
log(56, "CUE", "LEXICON joins as the last client")
log(60, "SYNC", f"{nodes['0']['probes']} probes  /  DAC spread {spread} us")
log(65, "PLAY", "9 synthesizers  /  6,400 Hz")
log(73, "WALL", "22 silent DMA clocks + 1 server")
for j, (t, end, name) in enumerate(shots):
    k = cuts[j]
    log(
        k + intro,
        "SHOT",
        f"{j + 1:02}  {name.upper():<9}   {ops[:, k].sum():,} rectangles",
    )
    if j:
        lo = cuts[j - 1]
        strongest = int(hits[:, lo:k].sum(axis=1).argmax())
        log(
            k + intro - 7,
            "SCORE",
            f"{roles[strongest]['name']}  +{hits[strongest, lo:k].sum()} attacks this shot",
        )
for t, n in packets[1:]:
    log(int(np.ceil(t * 5)) + intro, "ARCNET", f"{n:,} packets  /  whole LAN")
events.sort()
# Explanations follow the motifs and stay up long enough to read.
tips = [
    (
        0,
        "COLD BOOT",
        "Separate emulator take. Startup condensed to 12 seconds. The LEXICON is the bottom-right display.",
    ),
    (
        4,
        "QNX LOGIN",
        "The prompt belongs to each guest. Credentials and console history are omitted.",
    ),
    (
        8,
        "SHELL",
        "/blue/show takes a results path and a tile number. The last command targets tile 31 on the LEXICON.",
    ),
    (
        12,
        "COUNT-IN",
        "Node 24 probes eight peers four times each. The fastest round trip estimates the shared start.",
    ),
    (
        20,
        "ARCNET",
        "Eight players each release two or three display clients. After the cue, each ICON2 follows its DMA clock.",
    ),
    (
        29,
        "PANORAMA",
        "Five bits address 32 screen positions. Each ICON2 draws 16 colours. The LEXICON draws four.",
    ),
    (
        37,
        "INSTRUMENTS",
        "Four beavers on stage, nine synthesizers underneath. The MIDI lane called Vocals carries the chip lead.",
    ),
    (
        47,
        "SYNTHESIS",
        "Each ICON2 musician builds its own oscillator tables. Every note keeps its own phase, level and decay.",
    ),
    (
        56,
        "TIMING",
        "A score event carries a 50 ms tick and a sample offset inside that tick. The instruments play between frames.",
    ),
    (
        65,
        "POLYPHONY",
        "Each player has 24 voice slots. Chords share one DAC. The right-hand column shows the latest attack per part.",
    ),
    (
        73,
        "TAPE DECK",
        "The reels are scenery. The sound comes from nine guest DACs. No source recording plays underneath.",
    ),
    (
        81,
        "DIRTY RECTANGLES",
        "Only changed regions are painted. A quiet tile may need zero commands while the rest of the wall moves.",
    ),
    (
        91,
        "BRIDGE",
        "The eight-by-four picture is continuous. Even the reflection in the creek crosses machine boundaries.",
    ),
    (
        101,
        "BANKS",
        "Each drawing command stores an address, width, height and colour. The 8086-family blitter fills the rows.",
    ),
    (
        111,
        "LEVELS",
        "Bars follow the captured DACs before stereo mixing. The animation follows envelopes calculated from the score.",
    ),
    (
        121,
        "DOUBLE BUFFER",
        "The ICON2 draws into the hidden page, then changes the display header. The other page holds the previous frame.",
    ),
    (
        132,
        "SILENT CLOCKS",
        "22 ICON2s play silent DMA rings for timing. They paint the landscape while the nine players make the music.",
    ),
    (
        144,
        "THE GRID",
        "The map counts drawing commands per tile. Gold marks musicians, blue marks scenery and coral marks the server.",
    ),
    (
        153,
        "BASS",
        "A phase accumulator steps through the bass waveform. The note keeps ringing while the other nodes keep picking.",
    ),
    (
        162,
        "PERCUSSION",
        "A fixed seed gives the drum noise a repeatable texture. A falling pitch supplies the kick.",
    ),
    (
        171,
        "NETWORK",
        "Packet totals include all ARCNET traffic. The music and pictures are generated locally after the count-in.",
    ),
    (
        182,
        "FRAME CLOCK",
        "Each display aims for five frames per second. A single sampling clock captures the wall, including late flips.",
    ),
    (
        193,
        "LEXICON",
        "The server uses its own QNX ticks. Its corner runs about a frame ahead near the end. No tile was shifted.",
    ),
    (
        204,
        "MONITOR",
        "The graphics above come from the guests. This panel reconstructs the session from scores, logs and recordings.",
    ),
    (
        214,
        "LAST LIGHT",
        "When the song ends, every guest writes its own result file and gives its screen back to QNX.",
    ),
    (
        222,
        "POST-RUN",
        f"{sum(q[0] for q in pictures):,} of {32 * length:,} captured tiles matched the exact design frame. The last complete wall holds for 200 ms.",
    ),
]


def panel(f):
    im = Image.new("RGB", (1920, 360), navy)
    d = ImageDraw.Draw(im)

    def label(x, y, text, color=ice, n=20, bold=0, right=1900):
        while n > 16 and font(n, bold).getlength(text) > right - x:
            n -= 1
        assert font(n, bold).getlength(text) <= right - x, text
        d.text((x, y), text, font=font(n, bold), fill=color, anchor="lt")

    def box(x, y, w, h, c):
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=c)

    box(0, 0, 1920, 4, gold)
    box(0, 302, 1920, 58, mid)
    for x in (738, 1332):
        box(x, 17, 2, 271, mid)
    k = f - intro
    label(24, 21, "QSB / SYSLOG", gold, 24, 1)
    label(254, 24, "RECONSTRUCTED", dim, 18)
    label(591, 22, stamp(f), mint, 23, 1)
    if f < 1110:
        for j, (frame, src, msg) in enumerate([r for r in events if r[0] <= f][-7:]):
            y = 62 + j * 33
            label(24, y, stamp(frame), dim, 18)
            label(132, y, src, blue if src in ("SHOT", "SCORE") else mint, 19, 1)
            label(229, y, msg, ice if f - frame < 14 else dim, 20, 0, 720)
    else:
        label(24, 68, "POST-RUN  /  32 QNX RECEIPTS", mint, 26, 1)
        for j, line in enumerate(
            [
                f"{total[-1]:,} notes    {spread} us start spread",
                f"{length:,} frames per guest    0 guest errors",
                f"{sum(map(len, audit['windows']))} active audio windows checked",
                "Final console return omitted",
            ]
        ):
            label(24, 118 + 42 * j, line, ice, 22)
    if k < 0:
        label(766, 21, "QUANTIZE SOMETHING BLUE", ice, 27, 1)
        label(766, 68, "5-BIT ICON VIDEO WALL", gold, 23, 1)
        states = [phase(f, i) for i in range(32)]
        for j, (name, p, col) in enumerate(
            [
                ("BOOT ROM", "boot5", blue),
                ("LOGIN", "login", mint),
                ("COMMAND", "launch", gold),
            ]
        ):
            y = 120 + j * 40
            label(766, y, name, dim, 20)
            box(900, y, 342, 17, mid)
            if states.count(p):
                box(900, y, round(342 * states.count(p) / 32), 17, col)
            label(1261, y, str(states.count(p)).rjust(2), ice, 20, 1)
        label(766, 258, "STARTUP TAKE  /  TIME COMPRESSED", mint, 21)
    else:
        label(762, 21, "DAC LEVELS", mint, 23, 1)
        label(1000, 25, "RAW  /  -60 TO 0 dBFS", dim, 17)
        label(1248, 25, "NOTE", gold, 17, 1)
        for j, p in enumerate(roles):
            y = 58 + j * 26
            label(762, y, f"{ids[j]:02}", gold, 18)
            label(806, y, p["name"].upper(), ice, 18, 1)
            for i in range(28):
                box(
                    933 + i * 10,
                    y + 2,
                    8,
                    12,
                    (mint if i < 19 else gold if i < 25 else salmon)
                    if levels[j][k] * 28 > i + 0.5
                    else mid,
                )
            label(1248, y, notes[j, k], gold if hits[j, k] else dim, 18, 1)
    label(1357, 21, "TILE ACTIVITY" if k >= 0 else "COLD START", blue, 23, 1)
    label(1660, 24, "RECTANGLES / FRAME" if k >= 0 else "QNX NODE ID", dim, 18)
    for i in range(32):
        x = 1358 + i % 8 * 67
        y = 60 + i // 8 * 44
        c = salmon if i == 31 else gold if i < 9 else blue
        if k < 0:
            c = {"boot5": blue, "login": mint, "launch": gold, "": mid}[states[i]]
            txt = f"{ids[i]:02}" if states[i] else ""
        else:
            txt = str(ops[i, k])
        box(x, y, 61, 37, mid)
        box(
            x,
            y + 33,
            61 if k < 0 else min(61, 2 + round(59 * np.sqrt(ops[i, k] / 220))),
            4,
            c,
        )
        label(x + 30 - len(txt) * 6, y + 8, txt, c, 19, 1)
    if k < 0:
        label(1357, 258, "31 ICON2  +  1 LEXICON", ice, 22, 1)
    else:
        j = bisect.bisect_right(cuts, k)
        label(1357, 247, f"{j:02}/57  {shots[j - 1][2].upper()}", ice, 19, 1)
        label(1682, 247, f"{total[k]:6,} ATTACKS", gold, 19, 1)
        label(
            1357,
            275,
            f"FRAME {k + 1:04}   /   {ops[:, k].sum():,} DRAW COMMANDS",
            dim,
            17,
        )
    _, title, msg = next(r for r in reversed(tips) if f >= r[0] * 5)
    label(24, 322, title, gold, 20, 1, 252)
    label(270, 322, msg, ice, 21)
    return im


def export():
    # Decode the approved concert at its original cadence. Copy the AAC packets
    # with a presentation offset so startup is silent and the mix stays intact.
    ff = ["ffmpeg", "-v", "error", "-y"]
    dec = ff + [
        "-i",
        master,
        "-an",
        "-vf",
        "scale=1920:720:flags=lanczos",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    enc = ff + [
        "-f",
        "rawvideo",
        "-s",
        "1920x1080",
        "-r",
        "5",
        "-pix_fmt",
        "rgb24",
        "-i",
        "-",
        "-itsoffset",
        "12",
        "-i",
        master,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-crf",
        "13",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "10",
        "-movflags",
        "+faststart",
        movie,
    ]
    with sp.Popen(enc, stdin=sp.PIPE) as out, sp.Popen(dec, stdout=sp.PIPE) as src:
        for f in range(intro + length):
            raw = opening(f).tobytes() if f < intro else src.stdout.read(1920 * 720 * 3)
            assert len(raw) == 1920 * 720 * 3
            out.stdin.write(raw)
            out.stdin.write(panel(f).tobytes())
        assert not src.stdout.read(1)
        out.stdin.close()
        assert src.wait() == out.wait() == 0
    lines = [
        "QSB   /   RECONSTRUCTED SYSLOG",
        "Movie time. Condensed separate boot take. Original concert starts at 00:12.0.",
        "LAN samples include all traffic. Score totals are per shot.",
        "",
    ]
    lines += [f"{stamp(t)}  {src:<8} {msg}" for t, src, msg in events]
    lines += [
        "",
        "POST-RUN / QNX RECEIPTS",
        *[(b / f"r{i}").read_bytes().decode().strip() for i in range(32)],
    ]
    (b / "QSB-Syslog.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        for f in [12, 60, 380, 1115]:
            panel(f).resize((1152, 216)).save(b / f"p{f}.png")
        for f in range(intro + length):
            panel(f)
    else:
        export()
