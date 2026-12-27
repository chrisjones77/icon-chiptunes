"""Map analytic vocal tract shapes to TI reflection coefficient indices."""

import ast
import re
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / "build/choir"
out.mkdir(exist_ok=True, parents=True)
synth = root / "build/synth"
source = (
    root.parents[1] / "icon-emu/crates/icon-core/src/devices/tms5220.rs"
).read_text()


def table(name):
    expr = source.split("const " + name + ":", 1)[1].split("=", 1)[1].split(";", 1)[0]
    return ast.literal_eval(re.sub("//.*", "", expr.replace("&", "")).strip())


pitch, ks, widths = map(table, ("PITCH", "K", "KBITS"))
# Resonance targets in Hz. Two-pole pairs for noise, four for vowels.
shapes = {
    "th": (1450, 3150),
    "uh": (500, 1450, 2480, 3400),
    "p": (720, 1980),
    "ah": (790, 1210, 2550, 3350),
    "ih": (380, 2100, 2710, 3450),
    "s": (2620, 3550),
    "eh": (575, 1830, 2540, 3410),
    "h": (460, 1120),
    "oo": (325, 850, 2240, 3290),
    "w": (390, 1080, 2300, 3350),
}


def tube(phone, singer):
    freqs = shapes[phone]
    a = np.array([1.0])
    for f, bw in zip(freqs, [550, 700] if len(freqs) == 2 else [95, 135, 190, 270]):
        f = min(3840, f * [1.0, 1.055, 1.105, 1.15][singer])
        r = np.exp(-np.pi * bw / 8000)
        a = np.convolve(a, [1, -2 * r * np.cos(np.pi * f / 4000), r * r])
    # Step down the all-pole vocal tract into the chip's lattice filter.
    coeff = []
    while len(a) > 1:
        k = a[-1]
        coeff.insert(0, k)
        a = (a[:-1] - k * a[:0:-1]) / (1 - k * k)
    return [
        int(np.argmin(abs(np.array(row) - 512 * k)))
        for row, k in zip(ks, coeff + [0, 0] * (len(freqs) == 4))
    ]
