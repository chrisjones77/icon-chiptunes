"""Mixed wall commentary. Interpret saved scores, receipts and audio without retiming."""

import bisect
import json
import re
import struct
import subprocess as sp
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tract import pitch, widths

root = Path(__file__).resolve().parents[1]
show = root / "build/encore"
take = root / "build/choir"
score = root / "build/synth"
audit = json.loads((take / "audit.json").read_text())
nodes = audit["nodes"]
starts = audit["first_us"]
epoch = starts[0] / 1e6
delay = [float(np.median([v[2] for v in windows])) for windows in audit["windows"][:4]]
spread = max(starts) - min(starts)
voices = ["LEAD", "ALTO", "MEZZO", "HIGH"]
roles = json.loads((score / "score.json").read_text())[2:]
clock = np.loadtxt(show / "title.clock")
assert "32 restored" in (show / "take.log").read_text()
assert len(nodes) == 32 and all("error=0" in s for s in nodes.values())
assert clock.shape == (260, 3)
samples = [
    (int(s), int(p))
    for s, p in re.findall(
        r"^(\d+)s (\d+) packets", (take / "take.log").read_text(), re.MULTILINE
    )
]
assert [s for s, _ in samples] == list(range(0, 161, 10))
assert [p for _, p in samples] == sorted(p for _, p in samples)
assert len(starts) == 12 and "probes=33 " in nodes["24"]
slots = [
    8,
    16,
    9,
    17,
    13,
    21,
    14,
    22,
    15,
    23,
    10,
    11,
    25,
    26,
    27,
    28,
    29,
    0,
    1,
    5,
    6,
    7,
    2,
    4,
    24,
    30,
    31,
    3,
    12,
    18,
    19,
    20,
]
ids = [
    24,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    23,
    25,
    26,
    27,
    *range(32, 47),
    1,
    28,
    29,
    30,
    31,
]
assert sorted(slots) == list(range(32)) and set(map(str, ids)) == set(nodes)


def speech(i):
    # The guest word index points nine bytes ahead for the hardware FIFO.
    data = (take / f"v{i}").read_bytes()
    end = 2 + 14 * int.from_bytes(data[:2], "little")
    cues = [
        (pos - 9, w.rstrip(b"\0").decode())
        for pos, w in struct.iter_unpack("<H12s", data[2:end])
    ]
    bits = np.unpackbits(np.frombuffer(data[end:], dtype="u1"), bitorder="little")
    pos = 0

    def read(n):
        nonlocal pos
        a = 0
        for _ in range(n):
            a = a * 2 + int(bits[pos])
            pos += 1
        return a

    frames = []
    word = ""
    cue = 0
    while True:
        while cue < len(cues) and cues[cue][0] <= pos // 8:
            word = cues[cue][1]
            cue += 1
        energy = read(4)
        if energy == 15:
            break
        index = 0
        if energy:
            repeat = read(1)
            index = read(6)
            if not repeat:
                pos += sum(widths if index else widths[:4])
        frames.append((word, energy, index))
    assert len(frames) == 6608 and cue == len(cues)
    return frames


def events(i):
    part = roles[i]
    start = starts[i + 2] / 1e6
    attacks = []
    for tick, at, _, key, vel in struct.iter_unpack(
        "<HHHBB", (score / f"p{i + 2}").read_bytes()
    ):
        if tick == 65535:
            break
        attacks.append((start + tick * 0.05 + at / 6400, key, vel))
    assert (
        len(attacks) == part["events"]
        and f"notes={len(attacks)} " in nodes[str(part["node"])]
    )
    return [a[0] for a in attacks], attacks


chips = [speech(i) for i in range(4)]
parts = [events(i) for i in range(8)]
attacks = sum(len(p[0]) for p in parts)


def level(i):
    x = np.frombuffer(
        sp.check_output(
            ["ffmpeg", "-v", "error", "-i", show / f"{i}.flac", "-f", "f32le", "-"]
        ),
        "<f4",
    )
    assert abs(len(x) - 195 * 22050) <= 2
    return np.pad(x, (0, 195 * 22050 - len(x))).reshape(975, 4410)


audio = [level(i) for i in range(12)]
rms = np.array([np.sqrt(np.mean(x * x, axis=1)) for x in audio])
assert (
    not rms[:, :60].any() and not rms[:4, :130].any() and rms[4:, 60:120].max() > 0.01
)

# All event times are movie positions. The counters are discrete snapshots.
events_at = {}


def add(frame, src, msg):
    events_at.setdefault(frame, []).append((src, msg))


add(0, "BOOT", "LEXICON 01 serves the QNX system disk")
add(4, "LINK", "27 ICON2s request network boot")
add(14, "ICON1", "Nodes 28-31 run ROM diagnostics")
add(18, "LOGIN", "Waiting for the QNX login prompt")
add(32, "BOOT", "31 workstations share one server")
add(36, "SHELL", "Credentials omitted from this edit")
add(44, "EXEC", "/pipe/marq takes a screen position")
add(53, "READY", "32 guest programs wait for Return")
add(60, "TITLE", "Return starts 32 local QNX clocks")
for j in (0, 12, 30, 47, 55):
    _, t, p = clock[4 * j]
    add(60 + j, "CLOCK", f"Frame {j + 1:02}  +{t:05.2f}s  {int(p):,} packets")
add(67, "VIDEO", "5 four-colour cells + 27 in 16 colours")
add(81, "AUDIO", "Reprise from the guest instruments")
add(95, "CHECK", "60 frames x 32 cells matched exactly")
add(120, "SHELL", "Guest consoles restored")
add(123, "EXEC", "/pipe/band   /pipe/sing   /pipe/top")
add(130, "TAKE", "Concert capture begins on a new clock")
add(130, "QNX", "Node 24 holds 15 ready requests")
add(132, "SYNC", "11 peers x 3 round trips over ARCNET")
add(133, "VOICE", "Singers cued 50 ms early for chip start")
add(134, "START", f"12 DMA clocks within {spread} us")
for i, (s, p) in enumerate(samples):
    delta = f"+{p - samples[i - 1][1]:,} in 10s" if i else "first sample"
    add(131 + s * 5, "NET", f"{p:,} packets   {delta}")
for t, src, msg in [
    (2, "CLOCK", "Node 24 counts samples at 6,400 Hz"),
    (4, "MIDI", "Each guest synthesizes its own notes"),
    (6, "FIFO", "Port FA01 feeds the TI speech chip"),
    (8, "VOICE", "28 sings the telemetry introduction"),
    (12, "PITCH", "Pulse period sets the sung pitch"),
    (15, "VOICE", "Filter coefficients shape the vowels"),
    (18, "LPC", "40 speech frames per second per chip"),
    (22, "QNX", "Send blocks until the peer replies"),
    (25, "LINK", "Nodes 24 and 16 send vocal cue levels"),
    (29, "VOICE", "Three independent answers coming up"),
    (32, "TRIO", "29 alto / 30 mezzo / 31 high"),
    (36, "PITCH", "Each TI uses its own pitch sequence"),
    (40, "CHORUS", "Four chips sing the same words"),
    (44, "DDS", "Eight DACs play the instrumental parts"),
    (48, "HOOK", "The quartet resolves to E major"),
    (52, "REST", "A flat filter clears residual ringing"),
    (55, "CHECK", "Trio silent from take 53 to 64 s"),
    (59, "RING", "28 blocks primed before playback"),
    (63, "MIDI", "24 oscillator slots per instrument"),
    (67, "TRIO", "Backing voices answer the lead"),
    (71, "LINK", "Node 32 receives two cue levels"),
    (74, "CHORUS", "Lead and all three harmonies"),
    (78, "FLOW", "Five plant lanes relay meter readings"),
    (82, "VOICE", "The chips run freely after launch"),
    (86, "NOISE", "Drum noise uses a fixed seed"),
    (89, "BREAK", "Short phrases over the glitch break"),
    (93, "BRIDGE", "Four voices return to the bridge"),
    (97, "SYNC", "No host nudges to individual parts"),
    (101, "CLOCK", "Offsets measured in 5 s windows"),
    (105, "PITCH", "MIDI notes fold into vocal registers"),
    (109, "ALARM", "Lead announces the queue warning"),
    (113, "REST", "Quiet chips keep consuming frames"),
    (116, "LEAD", "Verse three returns to node 28"),
    (120, "ARCNET", "Receivers 32-36 feed nodes 37-41"),
    (124, "ARCNET", "Nodes 42-46 report to LEXICON 01"),
    (128, "SCOPE", "The wall shows the guest meters"),
    (132, "CHORUS", "All four chips join the final chorus"),
    (137, "SYNC", "One start cue, four local TI clocks"),
    (141, "HOOK", "Watch the four pitches on WHO"),
    (145, "QNX", "Receipts record notes and errors"),
    (149, "TRIO", "The queue is clear"),
    (153, "ALL", "New reading received"),
    (157, "TAIL", "Instruments carry the ending"),
    (161, "CHECK", "Final results follow the disk flush"),
]:
    add(130 + 5 * t, src, msg)

# Rotating field guide. These explain the protocol, not a trace of port writes.
tips = [
    (
        0,
        "BOOT",
        "One LEXICON boots 31 workstations over ARCNET. The opening condenses the recorded startup.",
    ),
    (
        6,
        "SCREEN MAP",
        "The numbers below identify network nodes. The title program instead takes a five-bit screen position.",
    ),
    (
        12,
        "TITLE",
        "One Return cue starts the animation. Each QNX guest draws its own part of the beavers and river.",
    ),
    (
        18,
        "REPRISE",
        "The title reuses twelve seconds of the concert instruments. The four speech channels are silent.",
    ),
    (
        24,
        "LAUNCH",
        "The next cut switches from the marquee session to the synchronized concert.",
    ),
    (
        26,
        "SYNC",
        "11 followers estimate the start from their fastest round trip. The 4 singers get separate early replies.",
    ),
    (
        32,
        "SPEECH",
        "A chirp excites the vocal filter for voiced sounds. Noise produces consonants such as S and F.",
    ),
    (
        40,
        "PITCH",
        "The TI chip runs at 8,000 samples per second. A pulse every 48 samples produces about 167 Hz.",
    ),
    (
        48,
        "MUSIC",
        "MIDI tells each ICON2 when and what to play. Its phase accumulator sets the speed of a repeating waveform.",
    ),
    (
        56,
        "TRIO",
        "Three ICON1s sing separate pitches. The coloured strips show the last second of speech energy codes.",
    ),
    (
        64,
        "READOUT",
        "Word and pitch come from the score. The white meters measure recorded audio in 200 ms blocks.",
    ),
    (
        72,
        "HARMONY",
        "Listen for four pitches on the same word. The parts use separate vocal filters and pulse periods.",
    ),
    (
        80,
        "REST",
        "The choir is quiet. A low-energy frame resets the vocal filters so they do not keep ringing.",
    ),
    (
        88,
        "BUFFER",
        "The players prepare 28 blocks of 320 samples. That gives the graphics and network tasks 1.4 seconds of headroom.",
    ),
    (
        96,
        "NETWORK",
        "Each packet count covers the entire emulated network. The recorder samples it every ten seconds.",
    ),
    (
        104,
        "FIFO",
        "The guest checks the speech chip’s buffer-low flag and writes more compressed bytes to port FA01.",
    ),
    (
        112,
        "PERCUSSION",
        "The drum and percussion guests mix a repeatable noise pattern with pitched oscillators.",
    ),
    (
        120,
        "TIMING",
        "Signed offsets compare each voice with the conductor’s score. Minus means early. Plus means late.",
    ),
    (
        128,
        "PITCH",
        "The pitch display shows a programmed target. The chip interpolates between successive speech frames.",
    ),
    (
        136,
        "ALARM",
        "The same speech chip handles the warning and the sung lead. No recorded voice samples are loaded.",
    ),
    (
        144,
        "METERS",
        "Two silent ICON2s send the vocal cues to the intake. Eight playing ICON2s feed the other four units.",
    ),
    (
        152,
        "RELAY",
        "Each plant unit receives two readings, updates its display and passes the pair to the next workstation.",
    ),
    (
        160,
        "BAND",
        "The note column shows recent MIDI attacks. A meter can stay active while an earlier note rings out.",
    ),
    (
        168,
        "CLOCK",
        "The singers start from a QNX reply and then follow the local speech clocks. No tracks were shifted in the mix.",
    ),
    (
        176,
        "OUTRO",
        "The lead asks the questions. Nodes 29, 30 and 31 answer together, then all four share the last line.",
    ),
    (
        184,
        "TAIL",
        "End checks compare the recorded audio against independent chip and instrument renders.",
    ),
    (
        191,
        "RECEIPTS",
        "These totals come from the guest result files read after the run. They include the final network reports.",
    ),
]

mint = "#64f2cf"
gold = "#ffd77c"
ice = "#e9f4ff"
blue = "#9cbad6"
pink = "#ffacd2"
bg = "#081320"
grid = "#28415a"
fonts = {
    (n, b): ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", n, index=b)
    for n in (17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28)
    for b in (0, 1)
}
history = []
transcript = []


def stamp(f):
    return f"{f // 300:02}:{f // 5 % 60:02}.{f % 5 * 2}"


def note(p):
    return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][
        p % 12
    ] + str(p // 12 - 1)


def panel(f):
    img = Image.new("RGB", (1920, 360), bg)
    d = ImageDraw.Draw(img)

    def label(x, y, s, c=ice, size=20, b=0, limit=1900):
        while size > 17 and fonts[size, b].getlength(s) > limit - x:
            size -= 1
        assert fonts[size, b].getlength(s) <= limit - x, (x, s, limit)
        d.text((x, y), s, font=fonts[size, b], fill=c, anchor="lt")

    def bar(x, y, w, i):
        v = np.clip(1 + 20 * np.log10(rms[i, f] + 1e-7) / 60, 0, 1)
        d.rectangle((x, y, x + w, y + 8), fill=grid)
        if v > 0:
            d.rectangle((x, y, x + round(w * v), y + 8), fill=ice)

    d.rectangle((0, 0, 1919, 3), fill=mint)
    d.rectangle((0, 302, 1919, 359), fill="#132940")
    d.line((755, 14, 755, 291), fill=grid, width=2)
    label(24, 18, "SYSLOG", mint, 25, 1)
    label(136, 22, "RECONSTRUCTED", blue, 18)
    label(626, 19, stamp(f), mint, 22, 1)
    for src, msg in events_at.get(f, []):
        transcript.append(f"{stamp(f)}  {src:<7}  {msg}")
        history.append((f, src, msg))
    if f < 955:
        for j, (frame, src, msg) in enumerate(history[-7:]):
            y = 61 + j * 34
            label(24, y, stamp(frame), blue, 19)
            label(
                134,
                y,
                src,
                gold if src in ("NET", "LINK", "SYNC", "ARCNET", "START") else mint,
                19,
                1,
                237,
            )
            label(238, y, msg, ice if frame == history[-1][0] else blue, 20, 0, 739)
    else:
        label(24, 65, "POST-RUN  /  QNX RESULT FILES", gold, 23, 1)
        label(
            24,
            111,
            f"{len(nodes)} nodes   0 errors   {attacks:,} instrument notes",
            ice,
            23,
        )
        label(24, 158, nodes["1"], mint, 22)
        label(24, 205, f"Clock spread   {spread} us across 12 ICON2s", ice, 22)
        label(24, 252, "All four speech streams completed", ice, 22)

    t = f / 5
    if f < 60 or 120 <= f < 130:
        label(780, 18, "ARCNET  /  NODE MAP", gold, 24, 1)
        label(1160, 22, "01  LEXICON", gold, 19, 1)
        label(1370, 22, "28-31  ICON1", pink, 19, 1)
        label(1600, 22, "27  ICON2 CLIENTS", mint, 19, 1)
        for k, slot in enumerate(slots):
            x = 780 + 140 * (slot % 8)
            y = 58 + 59 * (slot // 8)
            if k != 27 and f < 1 + k // 2:
                continue
            c = mint if k < 27 else gold if k == 27 else pink
            state = (
                "EXEC"
                if f >= 120
                else "MARQ"
                if f >= 44 + k // 4
                else "LOGIN"
                if k == 27 or f >= 18 + k // 2
                else "BOOT"
            )
            d.rectangle((x, y, x + 129, y + 48), fill="#10263a")
            label(x + 8, y + 13, f"{ids[k]:02}", c, 22, 1)
            label(x + 48, y + 16, state, ice, 18)
    else:
        d.line((1340, 14, 1340, 291), fill=grid, width=2)
        if f < 120:
            label(780, 18, "MARQUEE  /  FIVE-BIT ADDRESSES", pink, 23, 1)
            for n in range(32):
                x = 780 + (n % 8) * 68
                y = 68 + (n // 8) * 50
                c = gold if n == 3 else pink if n in (12, 18, 19, 20) else mint
                label(x, y, f"{n:05b}", c if n <= 3 * (f - 60) else grid, 19, 1)
            label(780, 267, f"FRAME {f - 59:02}/60    5 Hz    640 x 240 dots", blue, 20)
            local = 39 + t - 12
        else:
            local = t - 26
            label(780, 18, "ICON1  /  TMS5220C", pink, 24, 1)
            label(1084, 22, "MEDIAN OFFSET", blue, 18)
            for i, name in enumerate(voices):
                y = 62 + i * 60
                a = round((local - epoch - delay[i] / 1000) * 40)
                block = chips[i][max(0, a) : max(0, a + 8)]
                word, e, p = block[len(block) // 2] if block else ("", 0, 0)
                target = (
                    f"{round(8000 / pitch[p]):3} Hz"
                    if p
                    else "NOISE"
                    if e > 1
                    else "REST"
                )
                label(780, y, f"{28 + i} {name}", pink, 21, 1)
                label(900, y, word or "·", ice if word else blue, 21, 1, 1049)
                label(1053, y, target, gold if p else blue, 20)
                label(1190, y, f"{delay[i]:+5.2f} ms", blue, 20)
                for j in range(40):
                    k = a + j - 32
                    if 0 <= k < len(chips[i]):
                        _, e, p = chips[i][k]
                        x = 780 + j * 8
                        d.rectangle(
                            (x, y + 42 - e, x + 5, y + 42),
                            fill=(mint if p else gold) if e else grid,
                        )
                bar(1111, y + 33, 198, i)
        label(1362, 18, "ICON2  /  MIDI", mint, 24, 1)
        label(1590, 22, "ATTACKS", blue, 18)
        label(1760, 22, "RMS dBFS", blue, 18)
        for i, (times, notes) in enumerate(parts):
            y = 59 + i * 30
            a = bisect.bisect_left(times, local)
            b = bisect.bisect_left(times, local + 0.2)
            keys = " ".join(note(key) for _, key, _ in notes[a : min(a + 3, b)])
            if b - a > 3:
                keys += f" +{b - a - 3}"
            label(1362, y, f"{roles[i]['node']} {roles[i]['name'].upper()}", ice, 19, 1)
            label(1535, y, keys or "·", mint if keys else grid, 18, 0, 1703)
            bar(1710, y + 5, 125, i + 4)
            db = 20 * np.log10(rms[i + 4, f] + 1e-7)
            label(1845, y, f"{db:3.0f}" if db > -60 else "  —", blue, 18)
    _, tag, tip = next(row for row in reversed(tips) if row[0] <= t)
    label(24, 319, tag, gold, 22, 1, 175)
    label(183, 319, tip, ice, 23)
    return img


movie = show / "Pipe-Choir-Syslog.mp4"
if "--preview" in sys.argv:
    for f in (15, 93, 165, 334, 375, 960):
        panel(f).save(show / f"panel{f}.png")
else:
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-i",
        show / "Pipe-Choir.mp4",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1920x360",
        "-r",
        "5",
        "-i",
        "-",
        "-filter_complex",
        "[0:v]scale=1920:720[v];[v][1:v]vstack=inputs=2:shortest=1[all]",
        "-map",
        "[all]",
        "-map",
        "0:a",
        "-map",
        "0:s",
        "-c:a",
        "copy",
        "-c:s",
        "copy",
        "-disposition:s:0",
        "0",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "13",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        movie,
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as enc:
        for f in range(975):
            enc.stdin.write(panel(f).tobytes())
        enc.stdin.close()
        assert enc.wait() == 0
    (show / "syslog.txt").write_text(
        "Reconstructed events / movie times\n"
        + "\n".join(transcript)
        + "\n\nPost-run QNX receipts\n"
        + "\n".join(nodes.values())
        + "\n"
    )

    # Check the actual muxed media and compare the wall before/after scaling.
    master = show / "Pipe-Choir.mp4"

    def inspect(path):
        return json.loads(
            sp.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
            )
        )["streams"]

    v, a, s = inspect(movie)
    assert (v["width"], v["height"], v["nb_frames"]) == (1920, 1080, "975")
    assert abs(float(a["duration"]) - 195) < 0.001

    def extract(path, stream, options):
        return sp.check_output(
            ["ffmpeg", "-v", "error", "-i", path, "-map", stream, *options, "-"]
        )

    for stream, options in [
        ("0:a", ["-c", "copy", "-f", "hash"]),
        ("0:s", ["-f", "srt"]),
    ]:
        assert extract(master, stream, options) == extract(movie, stream, options)

    def sampled(path, crop):
        raw = extract(
            path,
            "0:v",
            ["-vf", crop + "fps=1,scale=320:120", "-pix_fmt", "gray", "-f", "rawvideo"],
        )
        return np.frombuffer(raw, "u1").reshape(195, 120 * 320).astype(float)

    x = sampled(master, "")
    y = sampled(movie, "crop=1920:720:0:0,")
    x -= x.mean(axis=1, keepdims=True)
    y -= y.mean(axis=1, keepdims=True)
    similarity = (x * y).mean(axis=1) / (x.std(axis=1) * y.std(axis=1))
    assert similarity.min() > 0.96
    print(
        f"975 frames, audio and subtitles match, minimum wall correlation {similarity.min():.4f}"
    )
