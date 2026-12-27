"""Guest audio only. Fixed gains and pans, no alignment shifts."""

import base64
import json
import subprocess as sp
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
take = root / "build/choir"
opening = "--opening" in sys.argv
offset = 26 if opening else 0
out = take.parent / "encore" if opening else take

meta = json.loads((take / "audit.json").read_text())
audit = meta["windows"]
assert len(audit) == 12 and all(
    w and min(v[1] for v in w) > 0.6 and max(abs(v[2]) for v in w) < 45 for w in audit
)
epoch = offset + meta["first_us"][0] / 1e6
lines = json.loads((take / "lines.json").read_text())
for line in lines:
    line[0] += epoch
    line[1] += epoch


def stamp(t):
    n = round(t * 1000)
    return f"00:{n // 60000:02d}:{n // 1000 % 60:02d},{n % 1000:03d}"


(out / "lyrics.srt").write_text(
    "".join(
        f"{i + 1}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n"
        for i, (a, b, text, _) in enumerate(lines)
    )
)
band = json.loads((root / "build/synth/score.json").read_text())[2:]
parts = [
    {"name": n, "node": 28 + i} for i, n in enumerate(("Lead", "Alto", "Mezzo", "High"))
] + band
rate = 22050


def encode(p):
    return base64.b64encode(p.read_bytes()).decode()


ff = ["ffmpeg", "-v", "error", "-y"]
if not opening:
    # Hold the last complete wall while the audio ends. Keep the return to
    # private shell consoles out of both the movie and the standalone mixer.
    sp.run(
        ff
        + [
            "-i",
            out / "wall.mp4",
            "-vf",
            "trim=end_frame=826,tpad=stop_mode=clone:stop=19",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "13",
            "-g",
            "10",
            "-movflags",
            "+faststart",
            out / "concert.mp4",
        ],
        check=True,
    )
pcm = ["-f", "f32le", "-ar", str(rate)]
tracks = [np.fromfile(take / f"{i}.f32", "<f4") for i in range(12)]
length = min(map(len, tracks))
assert max(map(len, tracks)) - length < 10
raw = np.array([x[:length] for x in tracks])
# The original board's beeper DC blocker settles from a step at audio_restart.
# Silence the common preroll before any score event. Keep every sample index.
raw[:, : rate // 4] = 0
pan = np.array([0, -0.6, 0.03, 0.6, 0.27, -0.34, 0.48, 0, 0.02, 0.38, -0.48, -0.15])
levels = np.array([4.1, 1.95, 1.54, 1.48] + [32768 / b["scale"] for b in band])
matrix = levels[:, None] * np.sqrt(np.column_stack((1 - pan, 1 + pan)))
mix = raw.T @ matrix
gain = 0.84 / max(np.max(abs(mix)), np.max(abs(raw) * matrix.max(axis=1)[:, None]))
if opening:
    # Only the eight live guest DAC recordings play under the marquee.
    # Use one fade on all instruments and leave the original concert untouched.
    leadin = np.zeros((12, offset * rate), dtype=raw.dtype)
    reprise = leadin[4:, 12 * rate : 24 * rate]
    reprise[:] = raw[4:, 39 * rate : 51 * rate]
    reprise[:, :2205] *= np.linspace(0, 1, 2205)
    reprise[:, -13230:] *= np.linspace(1, 0, 13230)
    peak = np.max(abs(reprise.T @ matrix[4:])) * gain
    assert peak > 0.05
    reprise *= min(1, 0.8 / peak)
    raw = np.concatenate((leadin, raw), axis=1)
    mix = raw.T @ matrix
    length = raw.shape[1]
print("mix", length / rate, "rms", gain * mix.std(), "peak", gain * np.max(abs(mix)))
sp.run(
    ff
    + [
        "-i",
        out / "concert.mp4",
        *pcm,
        "-ac",
        "2",
        "-i",
        "-",
        "-i",
        out / "lyrics.srt",
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-map",
        "2:s",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-c:s",
        "mov_text",
        "-metadata:s:s:0",
        "language=eng",
        "-disposition:s:0",
        "0",
        "-movflags",
        "+faststart",
        out / "Pipe-Choir.mp4",
    ],
    input=(mix * gain).astype("<f4").tobytes(),
    check=True,
)
for i, part in enumerate(parts):
    g = max(matrix[i])
    part["pair"] = (matrix[i] / g).tolist()
    path = out / f"{i}.flac"
    sp.run(
        ff + [*pcm, "-ac", "1", "-i", "-", "-sample_fmt", "s16", path],
        input=(raw[i] * g * gain).astype("<f4").tobytes(),
        check=True,
    )
    part["audio"] = encode(path)
payload = {
    "intro": offset,
    "parts": parts,
    "movie": encode(out / "concert.mp4"),
    "lines": lines,
}
(out / "Pipe-Choir.html").write_text(
    (root / "choir/mix.html")
    .read_text()
    .replace("__PAYLOAD__", json.dumps(payload).replace("<", "\\u003c"))
)
