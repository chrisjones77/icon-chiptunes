#!/usr/bin/env python3
"""Verify the reviewed ChipTune Hero MIDI and install its native build inputs."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import mido

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build"
TICKS_PER_SLOT = 60
SLOTS = 3304


def main():
    OUT.mkdir(exist_ok=True)
    with ZipFile(ROOT / "assets/lead-basis.zip") as bundle:
        report = json.loads(bundle.read("comparison.json"))
        raw = bundle.read("lead.mid")
        score = bundle.read("score")
        header = bundle.read("score.h")
    if sha256(raw).hexdigest() != report["midi_sha256"]:
        raise ValueError("Lead-first MIDI digest mismatch")

    import io
    midi = mido.MidiFile(file=io.BytesIO(raw))
    tempo = [msg.tempo for msg in midi.tracks[0] if msg.type == "set_tempo"]
    if midi.type != 0 or midi.ticks_per_beat != 480 or tempo != [400000]:
        raise ValueError("Expected the reviewed 50 ms MIDI timebase")
    derived = bytearray(SLOTS)
    pos, start, pitch = 0, 0, 0
    for msg in midi.tracks[0]:
        pos += msg.time
        if pos % TICKS_PER_SLOT or pos > SLOTS * TICKS_PER_SLOT:
            raise ValueError("MIDI event outside the native slot grid")
        slot = pos // TICKS_PER_SLOT
        if msg.type == "note_on" and msg.velocity:
            if pitch or not 36 <= msg.note <= 96:
                raise ValueError("Expected one speaker pitch at a time")
            start, pitch = slot, msg.note
        elif msg.type == "note_off" or msg.type == "note_on":
            if not pitch or msg.note != pitch or slot <= start:
                raise ValueError("MIDI note-off without a matching note-on")
            derived[start:slot] = bytes([pitch]) * (slot - start)
            pitch = 0
    if pitch or pos != SLOTS * TICKS_PER_SLOT or derived != score:
        raise ValueError("Native score differs from the reviewed MIDI export")
    if any(score[2172:2277]):
        raise ValueError("Speaker pitches collide with the spoken alarm window")
    for name, data in (("score", score), ("score.h", header), ("lead.mid", raw)):
        (OUT / name).write_bytes(data)
    (OUT / "lead-provenance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {len(score)} MIDI-derived slots over {midi.length:.2f} s")


if __name__ == "__main__":
    main()
