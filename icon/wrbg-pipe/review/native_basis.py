#!/usr/bin/env python3
"""Pair the round-tripped MIDI slots with a compatible native pitch table."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/melody-review"
score = (OUT / "Pipe-Says-Who-lead-first.score").read_bytes()
assert len(score) == 3304 and all(36 <= n <= 96 for n in score if n)
assert score[2172:2277] == bytes(105)
pitches = set(score) - {0}
hz = [round(440 * 2 ** ((p - 69) / 12)) if p in pitches else 0 for p in range(128)]
header, replacements = re.subn(
    r"static unsigned pitch_hz\[128\] = \{[0-9,]+\};",
    "static unsigned pitch_hz[128] = {" + ",".join(map(str, hz)) + "};",
    (ROOT / "build/score.h").read_text(),
)
assert replacements == 1 and max(hz) <= 4400
instructions = """Pipe Says Who? Lead-first native build inputs

score       3304 bytes, one MIDI pitch (or zero rest) per 50 ms tick
score.h     Original cue and alarm declarations with the new pitch lookup
lead.mid    ChipTune Hero export stitched and checked against score

In a separate ICON demo build, run the existing voice asset generator, then
put score and score.h in its build folder. Build the Quantum C player and
prepare a separate playback disk. These candidate inputs are machine-checked
and have a ChipTune Hero speaker preview. No candidate guest run is included.
"""
with ZipFile(OUT / "Pipe-Says-Who-lead-first-native-basis.zip", "w", ZIP_DEFLATED) as archive:
    archive.writestr("score", score)
    archive.writestr("score.h", header)
    archive.writestr("README.txt", instructions)
    archive.write(OUT / "Pipe-Says-Who-lead-first.mid", "lead.mid")
    archive.write(OUT / "comparison.json", "comparison.json")
