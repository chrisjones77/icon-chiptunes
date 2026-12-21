"""Package audited captures as a portable, common-clock A/B listening test."""

import base64
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from arrange import sha


def encode(x):
    raw = x.astype("<i2").tobytes()
    proc = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-f",
            "s16le",
            "-ar",
            "22050",
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-af",
            "ebur128",
            "-f",
            "null",
            "-",
        ],
        input=raw,
        capture_output=True,
        check=True,
    )
    loudness = float(proc.stderr.decode().rsplit("I:", 1)[1].split()[0])
    if not math.isfinite(loudness) or loudness <= -70:
        raise ValueError("No measurable programme audio")
    # Lossless FLAC keeps frame zero exact. The browser decodes only selected takes.
    audio = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "s16le",
            "-ar",
            "22050",
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-f",
            "flac",
            "-",
        ],
        input=raw,
    )
    return base64.b64encode(audio).decode("ascii"), loudness


def package(recipe, dest, verify):
    songs = {}
    for item in json.loads(recipe.read_text()):
        build = recipe.parent / item["build"]
        take = recipe.parent / item["take"]
        plan = verify(build)
        audit = json.loads((take / "audit.json").read_text())
        wav = take / "concert.wav"
        if (
            audit.get("build_sha256") != sha((build / "hashes.json").read_bytes())
            or audit.get("plan_sha256") != sha((build / "plan.json").read_bytes())
            or audit.get("mix_sha256") != sha(wav.read_bytes())
        ):
            raise ValueError(f"Rerun audit for {take}")
        players = plan["players"]
        parts = plan.get("parts", players)
        midi = sorted((p["stem"], p["midi_sha256"]) for p in parts)
        n = round(plan["ticks"] * 22050 / 20)
        song = songs.setdefault(
            plan["title"],
            {
                "title": plan["title"],
                "duration": plan["ticks"] / 20,
                "chapters": plan["chapters"],
                "midi": midi,
                "lead": plan["lead_ms"],
                "takes": [],
            },
        )
        if (song["midi"], song["duration"], song["lead"]) != (
            midi,
            plan["ticks"] / 20,
            plan["lead_ms"],
        ):
            raise ValueError("Different source scores or durations")
        starts = audit["dac_starts_us"]
        # One trim for the entire network. Speaker-only takes retain the cue origin.
        start = round(starts[0] * 0.02205) if starts else 0
        with wave.open(str(wav), "rb") as f:
            if f.getparams()[:3] != (1, 2, 22050):
                raise ValueError("Wrong mix format")
            f.setpos(start)
            x = np.frombuffer(f.readframes(n), "<i2")
        if len(x) != n:
            raise ValueError("Truncated mix")
        audio, lufs = encode(x)
        peak = float(abs(x.astype(float)).max() / 32768)
        envelope = [
            int(np.max(np.abs(chunk.astype(int)))) for chunk in np.array_split(x, 550)
        ]
        routing = []
        for p in parts:
            ids = [
                r["node"]
                for r in players
                if p["stem"] in (r["parts"] if "parts" in r else [r["stem"]])
            ]
            routing.append([p["stem"], p.get("mode", "synth"), ids])
        song["takes"].append(
            {
                "name": item["name"],
                "routing": routing,
                "icon1": len(players) - len(starts),
                "icon2": len(starts),
                "spread": audit["spread_us"],
                "lufs": lufs,
                "peak": peak,
                "wave": envelope,
                "audio": audio,
            }
        )
    if not songs:
        raise ValueError("No performances")
    for song in songs.values():
        takes = song["takes"]
        if len(takes) < 2:
            raise ValueError("Need at least two performances per song")
        song["target"] = min(
            [-18] + [t["lufs"] - 20 * math.log10(t["peak"]) - 1 for t in takes]
        )
    clips = []
    for song in songs.values():
        for t in song["takes"]:
            clips.append(t["audio"])
            t["audio"] = "clip" + str(len(clips))
    payload = json.dumps(
        list(songs.values()), separators=(",", ":"), allow_nan=False
    ).replace("<", "\\u003c")
    html = (
        Path(__file__)
        .with_name("compare.html")
        .read_text()
        .replace("/*DATA*/[]", payload)
    )
    before, after = html.split("<!--AUDIO-->")
    with dest.open("x") as f:
        f.write(before)
        for i, audio in enumerate(clips, 1):
            f.write(f'<script type="audio/flac" id="clip{i}">{audio}</script>')
        f.write(after)
    print(dest)
