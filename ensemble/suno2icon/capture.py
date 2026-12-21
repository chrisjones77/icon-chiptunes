"""Run the native band and validate device recordings on one shared timeline."""

import hashlib
import json
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from deploy import TOOLS, assets
from scipy.signal import correlate, lfilter, resample_poly

ROOT = Path(__file__).resolve().parents[1]
RATE = 22050


def capture(out, plan, rom, image, take):
    if not all(os.environ.get(k) for k in ("QNX_USER", "QNX_PASS")):
        raise ValueError("Set QNX_USER and QNX_PASS for the private guest")
    if not rom.is_file() or not image.is_file():
        raise ValueError("Missing ROM or performance disk")
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "--offline", "--bin", "suno"],
        cwd=ROOT,
        check=True,
    )
    take.mkdir(parents=True)
    check_banks(out, plan, image)
    subprocess.run(
        [
            ROOT / "target/release/suno",
            rom.resolve(),
            image.resolve(),
            str(plan["ticks"]),
            *[
                ("old" if p.get("model") == "icon1" else "") + str(p["node"])
                for p in plan["players"]
            ],
        ],
        cwd=take,
        check=True,
    )
    audit(out, plan, take)


def disk_get(image, name, target):
    subprocess.run(
        [TOOLS / "icon-cli", "disk", image, "get", "/suno/" + name, target],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def check_banks(out, plan, image):
    # Receipts identify stations and progress, not the score they played.
    with tempfile.TemporaryDirectory() as tmp:
        for name in assets(plan):
            readback = Path(tmp) / "readback"
            disk_get(image, name, readback)
            if readback.read_bytes() != (out / name).read_bytes():
                raise ValueError(f"Disk/score mismatch: {name}")
            readback.unlink()


def compare(x, y, start):
    ref = lfilter([1, -1], [1, -0.995], resample_poly(y, 441, 128))
    if start + len(ref) + 2205 > len(x) or start < 22 or not np.isfinite(x).all():
        raise ValueError("Incomplete audio take")
    threshold = ref.std() * 0.05
    scores = []
    for lo in range(0, len(ref), 5 * RATE):
        seg = ref[lo : lo + 5 * RATE]
        if seg.std() <= threshold:
            continue
        region = x[start + lo - 22 : start + lo + len(seg) + 22].astype(float)
        cc = correlate(region, seg, mode="valid", method="fft")
        j = int(cc.argmax())
        norm = np.linalg.norm(seg) * np.linalg.norm(region[j : j + len(seg)])
        scores.append(float(cc[j] / norm) if norm else 0.0)
    if not scores or min(scores) <= 0.8:
        raise ValueError(
            f"Waveform mismatch at shared epoch: {min(scores, default=0):.3f}"
        )
    return scores


def audit(out, plan, take):
    check_banks(out, plan, take / "results.img")
    first = json.loads((take / "starts.json").read_text())
    dacs = sum(p.get("model") != "icon1" for p in plan["players"])
    if len(first) != dacs or (
        first
        and (len(first) != dacs or min(first) <= 0 or max(first) - min(first) >= 2000)
    ):
        raise ValueError(f"Invalid DAC starts (us): {first}")
    start = round(first[0] * RATE / 1e6) if first else 0
    report = []
    mix = None
    rows = json.loads((out / "score.json").read_text())
    for i, p in enumerate(plan["players"]):
        receipt = take / f"r{i}"
        disk_get(take / "results.img", receipt.name, receipt)
        line = receipt.read_bytes().replace(b"\x1e", b"\n").decode().strip()
        fields = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", line)}
        x = np.fromfile(take / f"{i}.f32", "<f4")
        if (
            abs(len(x) / RATE - plan["ticks"] / 20 - 4) > 0.01
            or not np.isfinite(x).all()
        ):
            raise ValueError(f"Wrong or invalid channel: {i}")
        if mix is None:
            mix = np.zeros(len(x))
        if len(x) != len(mix):
            raise ValueError("Unequal channels")
        if p.get("model") == "icon1":
            used = fields.get("used", 0)
            if (
                not line.startswith(f"NODE {p['node']} ")
                or fields.get("error") != 0
                or not 0 < used <= p["bytes"]
            ):
                raise ValueError("Original ICON receipt failed: " + line)
            if p["mode"] == "speech" and used != p["bytes"]:
                raise ValueError("Incomplete speech")
            if p["mode"] == "speaker" and used < 0.98 * p["bytes"]:
                raise ValueError("Missing timer frames")
            # Exclude the DC settling transient from level checks.
            levels = np.std(x[: len(x) // 441 * 441].reshape(-1, 441), axis=1)[4:]
            active = levels[levels > 0.001]
            if not len(active):
                raise ValueError("No device signal on " + str(p["node"]))
            weight = (
                0.46
                if p["mode"] == "speaker"
                else (1.45 if "Vocals" in p["parts"] else 0.42)
            )
            mix += x * weight / (float(np.percentile(active, 85)) * 131072)
            print(line, p["mode"], len(active), "active frames")
            report.append(
                dict(
                    node=p["node"], **fields, active_frames=len(active), mode=p["mode"]
                )
            )
            continue
        expected = {
            "error": 0,
            "ticks": plan["ticks"],
            "notes": p["events"],
            "probes": 4 if i else 4 * (len(first) - 1),
        }
        if (
            not line.startswith(f"NODE {p['node']} ")
            or not expected.items() <= fields.items()
        ):
            raise ValueError(f"Unexpected receipt: {line}")
        y = np.fromfile(out / f"oracle{i}.pcm", "<i2").astype(float)
        if len(y) != 320 * plan["ticks"]:
            raise ValueError("Wrong reference length")
        mix += x / rows[i]["scale"]
        scores = compare(x, y, start)
        report.append(
            dict(
                node=p["node"],
                **fields,
                windows=len(scores),
                min_correlation=min(scores),
            )
        )
        print(line, f"min correlation {min(scores):.3f}")
    if not np.max(np.abs(mix)):
        raise ValueError("Silent mix")
    with wave.open(str(take / "concert.wav"), "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", ""))
        f.writeframes(
            np.rint(mix * (30000 / np.max(np.abs(mix)))).astype("<i2").tobytes()
        )
    spread = max(first) - min(first) if len(first) > 1 else None
    (take / "audit.json").write_text(
        json.dumps(
            {
                "spread_us": spread,
                "players": report,
                "dac_starts_us": first,
                "build_sha256": hashlib.sha256(
                    (out / "hashes.json").read_bytes()
                ).hexdigest(),
                "plan_sha256": hashlib.sha256(
                    (out / "plan.json").read_bytes()
                ).hexdigest(),
                "mix_sha256": hashlib.sha256(
                    (take / "concert.wav").read_bytes()
                ).hexdigest(),
            },
            indent=2,
        )
    )
    timing = f"{spread} us" if spread is not None else "n/a"
    print(f"DAC start spread: {timing}. Guest mix: {take / 'concert.wav'}")
