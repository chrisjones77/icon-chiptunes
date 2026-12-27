"""Full libretto to compressed TI frames, from text and two MIDI event streams."""

import functools
import json
import re
import struct
import sys
from pathlib import Path

import cmudict
import numpy as np
from tract import out, pitch, shapes, synth, tube, widths

# Line numbers follow the retained R02 lyrics-source.txt (skip headings).
# Entries are phrase starts in seconds. Tuples override section end.
times = [
    (6.44, 8.97),
    (9, 11.7),
    17.5,
    19.25,
    21.35,
    22.87,
    24.58,
    26.1,
    27.73,
    29.28,
    31,
    32.74,
    33.86,
    (35.6, 37.16),
    38.55,
    40.15,
    41.79,
    43.37,
    45,
    (46.62, 49.1),
    51.28,
    52.96,
    54.57,
    56.21,
    57.8,
    59.46,
    61.18,
    (63.1, 65.18),
    65.68,
    67.87,
    69.42,
    71.39,
    72.49,
    74.24,
    75.94,
    77.6,
    79.27,
    (80.9, 84.58),
    85.95,
    87.5,
    88.95,
    90.41,
    91.91,
    93.61,
    95.32,
    97.01,
    98.8,
    100.46,
    (102.1, 104.34),
    (105.05, 107.69),
    (108.59, 112.64),
    115.21,
    117,
    118.89,
    120.51,
    122.09,
    123.72,
    125.4,
    (127.3, 130.6),
    131.96,
    133.49,
    135.1,
    136.74,
    138.36,
    (139.99, 143.4),
    143.48,
    146.24,
    147.93,
    148.94,
    149.98,
    150.83,
    (151.76, 154.68),
]
lines = [
    s.strip()
    for s in Path(sys.argv[1]).read_text().splitlines()
    if s.strip() and not s.startswith("[")
]
assert len(lines) == len(times) == 72
starts = [t[0] if isinstance(t, tuple) else t for t in times]
pron = cmudict.dict()
shapes.update(
    aa=(750, 1150, 2500, 3380),
    ae=(700, 1790, 2520, 3400),
    aw=(555, 920, 2420, 3300),
    er=(475, 1350, 1690, 3350),
    iy=(300, 2280, 2990, 3520),
    oh=(472, 897, 2410, 3400),
    m=(265, 1080, 2110, 3320),
    n=(300, 1720, 2360, 3350),
    l=(360, 1160, 2670, 3370),
    r=(405, 1260, 1700, 3400),
    sh=(1850, 2850),
    f=(1250, 3300),
    t=(1930, 3520),
    k=(1420, 2400),
)
tube = functools.lru_cache(None)(tube)
vowels = {
    "AA": "aa",
    "AE": "ae",
    "AH": "uh",
    "AO": "aw",
    "AW": "ah oo",
    "AY": "ah ih",
    "EH": "eh",
    "ER": "er",
    "EY": "eh iy",
    "IH": "ih",
    "IY": "iy",
    "OW": "oh oo",
    "OY": "aw ih",
    "UH": "w",
    "UW": "oo",
}
cons = {
    "B": "p",
    "CH": "sh",
    "D": "t",
    "DH": "th",
    "F": "f",
    "G": "k",
    "HH": "h",
    "JH": "sh",
    "K": "k",
    "L": "l",
    "M": "m",
    "N": "n",
    "NG": "n",
    "P": "p",
    "R": "r",
    "S": "s",
    "SH": "sh",
    "T": "t",
    "TH": "th",
    "V": "f",
    "W": "w",
    "Y": "iy",
    "Z": "s",
    "ZH": "sh",
}
energy = {
    "m": 6,
    "n": 7,
    "r": 8,
    "l": 8,
    "s": 5,
    "sh": 6,
    "f": 6,
    "th": 6,
    "p": 7,
    "k": 7,
    "t": 6,
    "h": 4,
    "oo": 5,
    "w": 7,
    "oh": 7,
    "aw": 8,
    "ah": 11,
    "ae": 11,
    "eh": 11,
    "iy": 9,
    "ih": 10,
    "er": 8,
    "aa": 10,
    "uh": 10,
}


def syllables(word):
    groups = []
    part = []
    for p in pron[word][0]:
        if p[0:2] in vowels:
            groups.append([part, vowels[p[:2]].split(), []])
            part = []
        else:
            part.append(cons[p])
    groups[-1][2] = part
    return groups


def phones(group, n):
    before, v, after = group
    before = before.copy()
    after = after.copy()
    while len(before) + len(after) > n - 2:
        if len(after) >= len(before):
            after.pop()
        else:
            before.pop(0)
    length = n - len(before) - len(after)
    tail = length // 3 if len(v) > 1 else 0
    return before + [v[0]] * (length - tail) + [v[-1]] * tail + after


def midi(i):
    rows = []
    for t, a, n, p, v in struct.iter_unpack("<HHHBB", (synth / f"p{i}").read_bytes()):
        if t == 65535:
            break
        rows.append((t * 0.05 + a / 6400 - 0.2, n / 6400, p, v))
    return rows


mel, harm = midi(0), midi(1)


def notes(t):
    _, _, p, _ = min(
        mel, key=lambda a: abs(t - a[0]) - 0.001 * a[3] - 0.08 * min(0.4, a[1])
    )
    base = 46 + (p - 46) % 12
    chord = sorted({k for start, d, k, v in harm if start - 0.055 <= t < start + d})
    if len(chord) >= 3:
        trio = [chord[0], chord[len(chord) // 2], chord[-1]]
    else:
        scale = [k for k in range(42, 80) if k % 12 in (4, 6, 8, 9, 11, 1, 3)]
        trio = [min(scale, key=lambda x: abs(x - base - d)) for d in (7, 12, 16)]
    return [base] + [low + (k - low) % 12 for low, k in zip((53, 58, 61), trio)]


frames = [[None] * 6608 for _ in range(4)]
captions = []
for i, (start, line) in enumerate(zip(starts, lines), 1):
    end = times[i - 1][1] if isinstance(times[i - 1], tuple) else starts[i]
    cast = [0]
    if i in (11, 29, 69, 71):
        cast = [1, 2, 3]
    if (
        i in (13, 31, 72)
        or 15 <= i <= 20
        or 33 <= i <= 38
        or 43 <= i <= 50
        or 60 <= i <= 67
    ):
        cast = range(4)
    words = re.findall("[a-z']+", line.lower().replace("’", "'"))
    groups = [
        (w if j == 0 else "", s) for w in words for j, s in enumerate(syllables(w))
    ]
    a, b = round(start * 40), round(end * 40) - 1
    edges = np.rint(np.linspace(a, b, len(groups) + 1)).astype(int)
    if i in (20, 38, 65):
        anchor = {20: 47.69, 38: 81.96, 65: 141.11}[i]
        edges[:5] = np.rint(np.linspace(a, anchor * 40, 5))
        edges[4:8] = np.rint((anchor + np.arange(4) * 0.204) * 40)
    if i == 72:
        edges[:] = [6070, 6089, 6100, 6116, 6155, 6186]
    assert np.min(np.diff(edges)) >= 3, (i, edges)
    for j, ((word, group), f, g) in enumerate(zip(groups, edges, edges[1:])):
        keys = notes(f / 40)
        if i in (20, 38, 65) and j >= 4:
            keys = [
                [47, 54, 59, 63],
                [49, 56, 61, 64],
                [51, 59, 63, 66],
                [52, 59, 64, 68],
            ][j - 4]
        for singer in cast:
            for x, phone in enumerate(phones(group, g - f)):
                frames[singer][f + 8 + x] = (phone, keys[singer], word if not x else "")
    captions.append([start + 0.2, end + 0.2, line, list(cast)])
(out / "lines.json").write_text(json.dumps(captions))
meters = []
for singer, score in enumerate(frames):
    bits = []
    cues = []
    levels = []

    def put(val, width, bits=bits):
        bits.extend(map(int, format(val, f"0{width}b")))

    for j, event in enumerate(score):
        if not event:
            if j and score[j - 1]:
                cues.append((len(bits) // 8 + 9, ""))
            # Discharge the lattice before extended rests. A silence frame
            # alone retains the old coefficients and can sustain a limit cycle.
            if (
                j >= 2
                and score[j - 2]
                and not score[j - 1]
                and not any(score[j : j + 6])
            ):
                put(1, 4)
                put(0, 1)
                put(0, 6)
                for code, width in zip((23, 9, 8, 6), widths):
                    put(code, width)
            else:
                put(0, 4)
            levels.append(0)
            continue
        phone, key, word = event
        if word:
            cues.append((len(bits) // 8 + 9, word.upper()))
        e = energy[phone]
        if not score[j + 1]:
            e = max(3, e - 2)
        levels.append(e)
        put(e, 4)
        put(0, 1)
        idx = int(
            np.argmin(abs(np.array(pitch) - 8000 / (440 * 2 ** ((key - 69) / 12))))
        )
        put(idx if len(shapes[phone]) == 4 else 0, 6)
        for v, w in zip(tube(phone, singer), widths):
            put(v, w)
    put(15, 4)
    data = np.packbits(bits + [0] * 8, bitorder="little").tobytes()
    assert len(data) < 31000 and len(cues) < 600
    assert all(len(w) < 12 for _, w in cues)
    (out / f"v{singer}").write_bytes(
        struct.pack("<H", len(cues))
        + b"".join(struct.pack("<H12s", p, w.encode()) for p, w in cues)
        + data
    )
    meters.append(np.array(levels).reshape(-1, 8).mean(axis=1))
    print(singer, len(data), len(cues), sum(bool(x) for x in score))
(out / "cue").write_bytes(np.round(np.array(meters[:2]) * 9).astype("u1").tobytes())
