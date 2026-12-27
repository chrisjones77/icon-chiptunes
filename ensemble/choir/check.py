"""Compare guest recordings to independent device runs. Never move an audio channel."""

import json
import re
import struct
import subprocess as sp
from pathlib import Path

import numpy as np
from scipy.signal import correlate, lfilter, resample_poly

root = Path(__file__).resolve().parents[1]
out = root / "build/choir"
synth = root / "build/synth"
log = (out / "take.log").read_text()
first = json.loads(re.search(r"10s \d+ packets (\[.*?\])", log)[1])
assert min(first) > 0 and np.ptp(first) < 2000
ids = [24, 16, 17, 18, 19, 20, 21, 22, 23, 25]
report = {}
for node in [1, *range(16, 47)]:
    path = out / f"r{node}"
    sp.run(
        [
            root.parents[1] / "icon-emu/target/release/icon-cli",
            "disk",
            out / "results.img",
            "get",
            "/pipe/" + path.name,
            path,
        ],
        check=True,
        stdout=sp.DEVNULL,
    )
    report[node] = path.read_bytes().replace(b"\x1e", b"\n").decode().strip()
    print(report[node])
    assert "error=0" in report[node]
assert report[1] == "TOP reports=415 reads=8260 error=0"
for i in range(4):
    assert report[28 + i] == f"VOICE {i} error=0"
for i, n in enumerate(ids):
    assert "ticks=3304" in report[n] and "sent=826" in report[n]
for i in range(5):
    checks = ",".join(report[n].split("check=")[1] for n in ids[i * 2 : i * 2 + 2])
    for j in range(3):
        assert f"pairs=826 rx=826,826 checks={checks} " in report[32 + i + 5 * j]
rate = 22050
metrics = []
libretto = json.loads((out / "lines.json").read_text())
assert len(libretto) == 72 and all(cast for _, _, _, cast in libretto)
for i in range(12):
    x = np.fromfile(out / f"{i}.f32", "<f4")
    assert 168.99 < len(x) / rate < 169.01 and np.isfinite(x).all()
    if i < 4:
        b = (out / f"v{i}").read_bytes()
        end = 2 + 14 * int.from_bytes(b[:2], "little")
        words = [
            s.rstrip(b"\0").decode()
            for _, s in struct.iter_unpack("<H12s", b[2:end])
            if s[0]
        ]
        expected = [
            w
            for _, _, t, cast in libretto
            if i in cast
            for w in re.findall("[A-Z']+", t.upper().replace("’", "'"))
        ]
        assert words == expected
        raw = sp.check_output(
            [root / "target/release/choir"],
            input=b[end:],
        )
        y = np.frombuffer(raw, "<i2")[400:-1]
        assert len(y) == 6608 * 200
        ref = y[np.arange(165 * rate) * 8000 // rate].astype(float)
    else:
        y = np.fromfile(synth / f"oracle{i - 2}.pcm", "<i2").astype(float)
        ref = lfilter([1, -1], [1, -0.995], resample_poly(y, 441, 128))
    a = round(first[0] * rate / 1e6)
    windows = []
    for start in range(0, 165, 5):
        # During long rests the quantized lattice can settle into a periodic
        # limit cycle. It has no unique onset and cannot establish a delay.
        if i < 4 and not any(
            i in cast and a < start + 5 and b > start for a, b, _, cast in libretto
        ):
            continue
        lo = start * rate
        seg = ref[lo : lo + 5 * rate]
        if seg.std() < ref.std() * 0.05:
            continue
        radius = 2205
        region = x[a + lo - radius : a + lo + len(seg) + radius].astype(float)
        # Estimate lyric timing from the amplitude envelope, independent of
        # vibrato or the spacing of the individual glottal pulses.
        if i < 4:
            kernel = np.ones(110) / 110
            env = lambda signal, kernel=kernel: np.convolve(abs(signal), kernel, "same")
            timing = correlate(env(region), env(seg), mode="valid", method="fft")
            delay = int(timing.argmax())
        cc = correlate(region, seg, mode="valid", method="fft")
        shift = int(cc.argmax())
        if i >= 4:
            delay = shift
        score = cc[shift] / np.sqrt(
            np.sum(seg**2) * np.sum(region[shift : shift + len(seg)] ** 2)
        )
        windows.append(
            [start, round(float(score), 4), round((delay - radius) * 1000 / rate, 2)]
        )
    print(
        i,
        "window count",
        len(windows),
        "correlation / lag ms",
        np.round(np.percentile(windows, [0, 50, 100], axis=0)[:, 1:], 3).tolist(),
    )
    metrics.append(windows)
(out / "audit.json").write_text(
    json.dumps({"first_us": first, "nodes": report, "windows": metrics}, indent=2)
)
for w in metrics:
    assert w and min(v[1] for v in w) > 0.6 and max(abs(v[2]) for v in w) < 45
