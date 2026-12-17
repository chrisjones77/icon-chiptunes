#!/usr/bin/env python3
"""Fold the source-bound, polyphonic Basic Pitch MIDI into one speaker lane."""
from collections import defaultdict, deque
from hashlib import sha256
from pathlib import Path
import json
import math
import unicodedata

import mido

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ROOT / "build"
TICK = 0.05
ALARM = "CAPACITY ALARM"


def midi_notes(path):
    midi = mido.MidiFile(path)
    active = defaultdict(deque)
    notes = []
    now = 0.0
    for message in midi:
        now += message.time
        if message.type == "note_on" and message.velocity:
            key = message.channel, message.note
            active[key].append((now, message.velocity))
        elif message.type in {"note_off", "note_on"}:
            key = message.channel, message.note
            start, velocity = active[key].popleft()
            if not active[key]:
                del active[key]
            notes.append((start, now, message.note, velocity))
    if active:
        raise ValueError(f"Incomplete MIDI notes {active}")
    return notes


def monoscore(notes, ticks):
    # Each output slot can only select a pitch actually present in this slice.
    # Dynamic programming rewards sustained and relatively strong upper-mid
    # notes, discounts likely octave duplicates, and penalizes abrupt jumps.
    slots = [defaultdict(float) for _ in range(ticks)]
    for start, end, pitch, velocity in notes:
        for i in range(int(start / TICK), min(ticks, math.ceil(end / TICK))):
            overlap = min(end, (i + 1) * TICK) - max(start, i * TICK)
            if overlap < 0.014:
                continue
            register = max(-0.6, 0.28 - 0.042 * abs(pitch - 68))
            duration = min(0.32, (end - start) * 1.2)
            strength = 0.38 + overlap / TICK * 0.33 + velocity / 110
            slots[i][pitch] = max(slots[i][pitch], strength + register + duration)

    previous = {0: 0.0}
    edges = []
    for pitches in slots:
        weights = {0: 0.34}
        for p, weight in pitches.items():
            octave = pitches.get(p - 12, 0)
            weights[p] = weight - (0.22 if octave > weight - 0.08 else 0)

        def transition(old, new):
            if old == new:
                return 0.13 if new else 0
            if not old or not new:
                return -0.21
            return -0.18 - min(abs(new - old), 21) * 0.036

        parents = {
            new: max(previous, key=lambda old: previous[old] + transition(old, new))
            for new in weights
        }
        previous = {
            new: weights[new] + previous[old] + transition(old, new)
            for new, old in parents.items()
        }
        edges.append(parents)

    pitch = max(previous, key=previous.get)
    result = []
    for parents in reversed(edges):
        result.append(pitch)
        pitch = parents[pitch]
    return bytearray(reversed(result))


def c_string(value):
    value = value.replace("’", "'").replace("“", '"').replace("”", '"').replace("—", "-")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return json.dumps(value.upper())


def main():
    OUT.mkdir(exist_ok=True)
    source = json.loads((ASSETS / "source.json").read_text())
    path = ASSETS / "pipe.mid"
    if sha256(path.read_bytes()).hexdigest() != source["midiSha256"]:
        raise ValueError("Source MIDI digest mismatch. Bind any new edition in assets/source.json.")
    timeline = json.loads((ASSETS / "timeline.json").read_text())
    if timeline["trackId"] != source["trackId"]:
        raise ValueError("Timeline belongs to another recording")
    ticks = round(timeline["durationSeconds"] / TICK)
    notes = midi_notes(path)
    score = monoscore(notes, ticks)
    alarm_start = next(round(c["start"] / TICK) for c in timeline["chapters"] if c["scene"] == ALARM)
    alarm_end = alarm_start + 105  # 5.25 s for LPC, reset, and a silence guard
    score[alarm_start:alarm_end] = bytes(alarm_end - alarm_start)

    quote_cues = [
        (35.70, "SELF CHECK", "THE METER CHECKED ITSELF"),
        (47.64, "PIPE RESPONSE", "THE PIPE SAYS WHO?"),
        (71.36, "CHART RESPONSE", "PLEASE RESTART"),
        (146.20, "FINAL CHORUS", "CHECK THE PERSON, CHECK THE GAUGE!"),
    ]
    cues = sorted([(c["start"], c["scene"], c["headline"]) for c in timeline["chapters"]] + quote_cues)
    pitches = sorted(set(score) - {0})
    # Use MIDI bytes in the score and a 128-entry Hz table in the guest.
    hz = [round(440 * 2 ** ((p - 69) / 12)) if p in pitches else 0 for p in range(128)]
    if max(hz) > 4400:
        raise ValueError("Score exceeds the speaker ISR's tested timer range")
    header = [
        f"#define SCORE_TICKS {ticks}",
        f"#define ALARM_START {alarm_start}",
        f"#define ALARM_END {alarm_end}",
        f"#define CUE_COUNT {len(cues)}",
        "static unsigned pitch_hz[128] = {"
        + ",".join(map(str, hz)) + "};",
        "static unsigned cue_tick[CUE_COUNT] = {"
        + ",".join(str(round(t / TICK)) for t, _, _ in cues) + "};",
        "static char *cue_scene[CUE_COUNT] = {"
        + ",\n".join(c_string(scene) for _, scene, _ in cues) + "};",
        "static char *cue_line[CUE_COUNT] = {"
        + ",\n".join(c_string(line) for _, _, line in cues) + "};",
    ]
    (OUT / "score.h").write_text("\n".join(header) + "\n")
    (OUT / "score").write_bytes(score)
    (OUT / "score-review.tsv").write_text("seconds\tmidi\thz\n" + "".join(
        f"{i*TICK:.2f}\t{p}\t{hz[p]}\n" for i, p in enumerate(score)
    ))
    print(f"{len(notes)} source notes, {ticks} ticks, {sum(bool(p) for p in score)} sounding, "
          f"MIDI {pitches[0]}–{pitches[-1]}, {len(cues)} visual cues")


if __name__ == "__main__":
    main()
