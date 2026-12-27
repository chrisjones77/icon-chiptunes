"""Score the title question for four independent TI chips. No sampled phonemes."""

import json
import struct
import subprocess as sp

import numpy as np
from scipy.signal import resample_poly
from tract import out, pitch, root, shapes, synth, tube, widths

cap = synth / "stage/build/capture"


def sing(singer, notes, ticks):
    bits = []

    def put(value, width):
        bits.extend(map(int, format(value, f"0{width}b")))

    for i, note in enumerate(notes):
        n = ticks[i + 1] - ticks[i]
        phones = [
            [("th", 2, 6), ("uh", n - 3, 10), ("", 1, 0)],
            [("p", 1, 7), ("ah", n - 5, 11), ("ih", 2, 11), ("", 1, 0), ("p", 1, 7)],
            [("s", 2, 5), ("eh", n - 3, 11), ("s", 1, 5)],
            [("h", 2, 4), ("w", 2, 7), ("oo", n - 7, 5), ("oo", 2, 4), ("oo", 1, 3)],
        ][i]
        hz = 440 * 2 ** ((note - 69) / 12)
        idx = 1 + int(np.argmin(abs(np.log2(8000 / np.array(pitch[1:]) / hz))))
        for phone, count, energy in phones:
            assert count > 0
            for _ in range(count):
                put(energy, 4)
                if phone:
                    put(0, 1)
                    put(idx if len(shapes[phone]) == 4 else 0, 6)
                    for value, width in zip(tube(phone, singer), widths):
                        put(value, width)
    put(15, 4)
    data = np.packbits(bits + [0] * 8, bitorder="little").tobytes()
    (out / f"{singer}.lpc").write_bytes(data)
    pcm = sp.check_output([root / "target/release/choir"], input=data)
    x = np.frombuffer(pcm, "<i2").astype(float) / 32768
    print(
        singer,
        notes,
        len(x) - 200 * ticks[-1],
        np.argmax(abs(x) > 0.003),
        np.round(
            [abs(a).max() for a in np.split(x, np.array(ticks[1:-1]) * 200 + 400)], 3
        ),
        sum(abs(x) > 0.99),
    )
    return x


events = list(struct.iter_unpack("<HHHBB", (synth / "p0").read_bytes()))
line = [
    (t * 0.05 + a / 6400, key)
    for t, a, n, key, v in events
    if 47.85 < t * 0.05 + a / 6400 < 48.55 and v >= 47
]
starts, keys = zip(*line)
assert keys == (47, 49, 51, 64)
ticks = [round((s - starts[0]) * 40) for s in starts] + [49]
print(starts, ticks)
# Fold the final E into the lead's register. The trio resolves onto E major.
parts = [
    [*keys[:3], keys[3] - 12],
    [54, 56, 59, 59],
    [59, 61, 63, 64],
    [63, 64, 66, 68],
]
voices = [sing(i, notes, ticks) for i, notes in enumerate(parts)]

rate = 22050
pans = np.array([[1, 1], [0.53, 0.15], [0.32, 0.32], [0.15, 0.53]])
tracks = []
for x, pan, notes in zip(voices, pans, parts):
    assert len(x) == 200 * ticks[-1] + 401 and abs(x).max() < 0.99
    # Check periodicity of the sustained vowel against the expected note.
    vowel = x[33 * 200 : 47 * 200]
    lag = round(8000 / (440 * 2 ** ((notes[-1] - 69) / 12)))
    assert np.corrcoef(vowel[lag:], vowel[:-lag])[0, 1] > 0.8
    tracks.append(resample_poly(x[400:], 441, 160)[:, None] * pan)
solo = tracks[0]
trio = sum(tracks[1:])
quartet = solo + trio
mix = json.loads((cap / "mix.json").read_text())
onset = starts[0] + mix["first_us"][0] / 1e6
offset = round(rate * onset)
band = np.zeros((4 * rate, 2))
for i in range(2, 10):
    raw = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            cap / f"{i}.flac",
            "-ar",
            str(rate),
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ]
    )
    band += (
        np.frombuffer(raw, "<f4")[offset - rate : offset + 3 * rate, None]
        * mix["roles"][i]["pair"]
    )
rms = lambda x: np.sqrt(np.mean(x * x))
band *= 0.78 * rms(quartet) / rms(band[rate : rate + len(quartet)])
band[rate : rate + len(quartet)] += quartet
fade = np.linspace(0, 1, rate // 4)[:, None]
band[: len(fade)] *= fade
band[-len(fade) :] *= fade[::-1]
gap = np.zeros((rate // 2, 2))
demo = np.vstack([gap, solo, gap, trio, gap, quartet, gap, band])
sp.run(
    [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "f32le",
        "-ar",
        str(rate),
        "-ac",
        "2",
        "-i",
        "-",
        "-b:a",
        "160k",
        out / "Question.mp3",
    ],
    input=(demo * 0.82 / abs(demo).max()).astype("<f4").tobytes(),
    check=True,
)
