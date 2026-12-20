"""Verify receipts, guest start spread and waveform timing without moving any track."""

from pathlib import Path
import json, subprocess as sp, re
import numpy as np
from scipy.signal import correlate, lfilter, resample_poly

root = Path(__file__).resolve().parents[1]
b = root / "build/qsb"
roles = json.loads((b / "score.json").read_text())
first = json.loads(
    re.search(r"10s \d+ packets (\[.*?\])", (b / "take.log").read_text())[1]
)
print("Start us", first, "spread", np.ptp(first))
report = {}
for i in range(32):
    p = b / f"r{i}"
    sp.run(
        [
            root.parents[1] / "icon-emu/target/release/icon-cli",
            "disk",
            b / "results.img",
            "get",
            "/blue/" + p.name,
            p,
        ],
        check=True,
        stdout=sp.DEVNULL,
    )
    line = p.read_bytes().replace(b"\x1e", b"\n").decode().strip()
    print(line)
    report[i] = dict((k, int(v)) for k, v in re.findall(r"(\w+)=(-?\d+)", line))
for i, r in report.items():
    assert (
        r["tile"] == i
        and r["error"] == 0
        and r["frames"] == 1083
        and r["ticks"] == 4332
    ), (i, r)
    assert r["notes"] == (roles[i]["events"] if i < 9 else 0)
assert (
    len(first) == 9
    and 0 < min(first) <= max(first) <= 3_300_000
    and np.ptp(first) < 2000
)
rate = 22050
windows = []
for i, part in enumerate(roles):
    x = np.fromfile(b / f"{i}.f32", "<f4")
    assert abs(len(x) / rate - 220) < 0.01 and np.isfinite(x).all()
    y = np.fromfile(b / f"oracle{i}.pcm", "<i2").astype(float)
    ref = lfilter([1, -1], [1, -0.995], resample_poly(y, 441, 128))
    threshold = ref.std() * 0.05
    a = round(first[0] * rate / 1e6)
    assert a + len(ref) + 2205 <= len(x), "Missing concert tail or comparison margin"
    rows = []
    for start in range(0, 216, 5):
        lo = start * rate
        seg = ref[lo : lo + 5 * rate]
        if seg.std() < threshold:
            continue
        radius = 2205
        region = x[a + lo - radius : a + lo + len(seg) + radius].astype(float)
        cc = correlate(region, seg, mode="valid", method="fft")
        j = int(cc.argmax())
        corr = cc[j] / np.sqrt(np.sum(seg**2) * np.sum(region[j : j + len(seg)] ** 2))
        # Repeating pitched notes can give a higher maximum a whole period
        # away. Also require waveform agreement within 1 ms of the DAC edge.
        near = radius - 22 + int(cc[radius - 22 : radius + 23].argmax())
        local = cc[near] / np.sqrt(
            np.sum(seg**2) * np.sum(region[near : near + len(seg)] ** 2)
        )
        rows.append(
            [
                start,
                round(float(corr), 4),
                round((j - radius) * 1000 / rate, 2),
                round(float(local), 4),
            ]
        )
    print(
        part["name"],
        len(rows),
        "min corr",
        min(r[1] for r in rows),
        "min near-edge correlation",
        min(r[3] for r in rows),
        "max unrestricted lag ms",
        max(abs(r[2]) for r in rows),
    )
    windows.append(rows)
(b / "audit.json").write_text(
    json.dumps(dict(first=first, report=report, windows=windows), indent=2)
)
assert all(
    w and min(r[3] for r in w) > 0.8 and np.median([abs(r[2]) for r in w]) < 1
    for w in windows
)
