"""Suno MIDI input and the ICON2 6.4 kHz event ABI."""

import io
import re
import struct
import subprocess
import zipfile
from collections import defaultdict, deque
from pathlib import Path

import mido
import numpy as np

PATCHES = [
    "reed",
    "choir",
    "pulse",
    "tine",
    "horn",
    "bass",
    "drums",
    "percussion",
    "guitar",
    "bell",
]
NODES = [24, 16, 17, 18, 19, 20, 21, 22, 23, 25]
RATE, SLOT = 6400, 320
MAX_BYTES = 8 << 20


def stems(source):
    """Index MIDI only. Never extract user-supplied paths or open audio members."""
    files = {}

    def add(name, size, read):
        base = Path(name).name
        if base.startswith("._") or Path(base).suffix.lower() not in (".mid", ".midi"):
            return
        stem = Path(base).stem
        match = re.search(r"\(([^()]+)\)$", stem)
        label = (match[1] if match else stem).strip()
        if not label or label in files:
            raise ValueError(f"Missing or ambiguous stem name: {label}")
        if size > MAX_BYTES or len(files) >= 64:
            raise ValueError("MIDI archive too large")
        files[label] = read()

    if source.is_dir():
        for f in sorted(source.iterdir()):
            if f.is_file() and not f.is_symlink():
                add(f.name, f.stat().st_size, f.read_bytes)
    else:
        with zipfile.ZipFile(source) as z:
            for f in z.infolist():
                if not f.is_dir():
                    add(f.filename, f.file_size, lambda f=f: z.read(f))
    if not files:
        raise ValueError("No MIDI files found")
    return files


def notes(raw, patch, lead):
    held = defaultdict(deque)
    events = []
    at = 0
    for e in mido.MidiFile(file=io.BytesIO(raw)):
        at += e.time
        if e.type not in ("note_on", "note_off"):
            continue
        q = held[e.channel, e.note]
        if e.type == "note_on" and e.velocity:
            q.append((at, e.velocity))
        elif q:
            start, v = q.popleft()
            length = 1120 if patch in (6, 7) else max(100, round((at - start) * RATE))
            if length >= 32768:
                raise ValueError("Note too long for QNX engine")
            events.append((round((start + lead) * RATE), length, e.note, v))
    if any(held.values()) or not events:
        raise ValueError("Unreleased notes or empty part")
    return sorted(events)


def pitch_table(pipe):
    freq = []
    for k in range(128):
        step = round(65536 * 440 * 2 ** ((k - 69) / 12) / RATE)
        while step >= 32000:
            step //= 2
        freq.append(0 if pipe and k >= 96 else step)
    return (
        "static unsigned pitch[]={\n"
        + ",\n".join(",".join(map(str, freq[i : i + 12])) for i in range(0, 128, 12))
        + "};\n"
    )


def compile_part(out, i, part, events, ticks, pipe, limit=27499):
    size = 24576 if pipe else 40016
    if len(events) >= (3072 if pipe else 5000):
        raise ValueError("Too many notes for one bank")
    if events[-1][0] >= ticks * SLOT or any(
        a + n > ticks * SLOT for a, n, _, _ in events
    ):
        raise ValueError("Part exceeds performance duration")
    if pipe and any(k >= 96 for _, _, k, _ in events):
        raise ValueError("Key exceeds Pipe pitch table")
    patch = PATCHES.index(part["patch"])
    gain = 1.0
    for _ in range(5):
        data = (
            b"".join(
                struct.pack(
                    "<HHHBB",
                    a // SLOT,
                    a % SLOT,
                    n,
                    k,
                    min(127, max(1, round(v * gain))),
                )
                for a, n, k, v in events
            )
            + b"\xff" * 8
        )
        r = subprocess.run(
            [out / "ref", str(patch)], input=data, capture_output=True, check=False
        )
        if r.returncode:
            raise ValueError(
                f"Renderer rejected score (check 24-lane polyphony): {r.returncode}"
            )
        peak, count = map(int, r.stderr.split())
        if count != len(events) or len(r.stdout) != ticks * SLOT * 2:
            raise ValueError("Incomplete reference render")
        if peak <= limit:
            break
        gain *= min(25000, limit * 0.92) / peak
    if not 0 < peak <= limit:
        raise ValueError("Silent or overloaded part")
    (out / f"p{i}").write_bytes(data.ljust(size, b"\0"))
    (out / f"oracle{i}.pcm").write_bytes(r.stdout)
    pcm = np.frombuffer(r.stdout, "<i2").astype(float)
    rms = np.sqrt(np.mean(pcm.reshape(-1, 1280) ** 2, axis=1))
    ref = np.sort(rms)[-min(10, len(rms))] or rms.max()
    if not ref:
        raise ValueError("Silent part")
    level = np.minimum(15, np.rint(15 * (rms / ref) ** 0.7)).astype(int)
    active = np.percentile(rms[rms > 5], 86) if np.any(rms > 5) else ref
    row = {
        "name": part["stem"],
        "node": part["node"],
        "events": count,
        "scale": float(active / part.get("weight", 1)),
        "peak": peak,
    }
    if pipe:
        row["source"] = "MIDI / native DDS"
    return row, level
