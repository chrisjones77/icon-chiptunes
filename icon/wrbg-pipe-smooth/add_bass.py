#!/usr/bin/env python3
"""Use source MIDI bass notes to fill long, unguarded chorus rests."""
from collections import defaultdict, deque
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import json
import math
import re

import mido

from prepare_lead import main as prepare_lead

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
TICK = .05
MIN_GAP = 6
MIN_FILL = 2
CARRY_SLOTS = 3
MAX_CARRY_FROM_RELEASE = .12
LEFT_GUARD = 1
RIGHT_GUARD = 2
BASS_LOW, BASS_HIGH = 33, 53
MIN_SEPARATION = 5
MIN_OVERLAP = .030
CHORUS = ((38.56, 51.30), (72.42, 85.92), (131.98, 147.88))
LOCKED_HOOK = (47.64, 48.70)


def sha(data):
    return sha256(data).hexdigest()


def native_slot(time):
    return math.ceil(time / TICK - .5)


def source_notes(path):
    now = 0.0
    active = defaultdict(deque)
    notes = []
    for msg in mido.MidiFile(path):
        now += msg.time
        if msg.type not in {"note_on", "note_off"}:
            continue
        if not BASS_LOW <= msg.note <= BASS_HIGH:
            continue
        key = (msg.channel, msg.note)
        if msg.type == "note_on" and msg.velocity:
            active[key].append((now, msg.velocity))
        else:
            start, velocity = active[key].popleft()
            notes.append((start, now, msg.note, velocity, msg.channel))
    assert all(not queue for queue in active.values())
    return sorted(notes)


def fits(event, slot):
    return min(event[1], (slot + 1) * TICK) - max(event[0], slot * TICK) >= MIN_OVERLAP


def candidates(notes, start, end, ceiling):
    for event in notes:
        onset, release, pitch, velocity, channel = event
        if pitch > ceiling or release <= start * TICK or onset >= end * TICK:
            continue
        first = max(start, math.floor(onset / TICK))
        last = min(end, math.ceil(release / TICK))
        while first < last and not fits(event, first):
            first += 1
        while first < last and not fits(event, last - 1):
            last -= 1
        if last - first >= MIN_FILL:
            yield first, last, event


def add_fills(lead, notes):
    arrangement = bytearray(lead)
    fills, reports = [], []
    hook_start, hook_end = map(native_slot, LOCKED_HOOK)
    locked = range(hook_start, hook_end)
    for number, (start, end) in enumerate(CHORUS, 1):
        first, last = map(native_slot, (start, end))
        position = first
        eligible = filled = 0
        for pitch, items in groupby(lead[first:last]):
            length = sum(1 for _ in items)
            left, right = position, position + length
            position = right
            if pitch or length < MIN_GAP:
                continue
            eligible += 1
            ceiling = BASS_HIGH
            for adjacent in (lead[left-1], lead[right] if right < len(lead) else 0):
                if adjacent:
                    ceiling = min(ceiling, adjacent - MIN_SEPARATION)
            cursor, limit = left + LEFT_GUARD, right - RIGHT_GUARD
            if cursor < locked.stop and limit > locked.start:
                # Leave the title hook and its crossing breath as authored.
                continue
            added = False
            while limit - cursor >= MIN_FILL:
                available = list(candidates(notes, cursor, limit, ceiling))
                if available:
                    earliest = min(item[0] for item in available)
                    a, b, event = max(
                        (item for item in available if item[0] <= earliest + 1),
                        key=lambda item: (item[1] - item[0], item[2][3], -item[2][2], -item[0]),
                    )
                    treatment = "source-time"
                elif not added:
                    # Carry the last local bass tone across the breath when
                    # the transcription released it just before the rest.
                    recent = [
                        e for e in notes if e[2] <= ceiling and e[1] - e[0] >= .075
                        and 0 <= cursor * TICK - e[1] <= MAX_CARRY_FROM_RELEASE
                    ]
                    if not recent:
                        break
                    event = max(recent, key=lambda e: (e[1], e[3], -e[2]))
                    a, b = cursor, min(limit, cursor + CARRY_SLOTS)
                    treatment = "carry"
                else:
                    break
                bass = event[2]
                arrangement[a:b] = bytes([bass]) * (b - a)
                fills.append({
                    "chorus": number, "rest_slots": [left, right], "slots": [a, b],
                    "pitch": bass, "treatment": treatment, "midi_source_time": [event[0], event[1]],
                    "source_channel": event[4], "source_velocity": event[3],
                })
                cursor = b + 1  # Articulate successive bass notes with a tick of silence.
                added = True
            filled += added
        reports.append({
            "chorus": number, "eligible_rests": eligible, "filled_rests": filled,
            "bass_slots": sum(f["slots"][1] - f["slots"][0] for f in fills if f["chorus"] == number),
        })

    windows = [range(*map(native_slot, bounds)) for bounds in CHORUS]
    changed = [i for i, (a, b) in enumerate(zip(lead, arrangement)) if a != b]
    assert changed and len(changed) == sum(row["bass_slots"] for row in reports)
    for i in changed:
        assert not lead[i] and i not in locked and any(i in window for window in windows)
    for f in fills:
        a, b = f["slots"]
        l, r = f["rest_slots"]
        assert a >= l + LEFT_GUARD and b <= r - RIGHT_GUARD
        event = (*f["midi_source_time"], f["pitch"], f["source_velocity"], f["source_channel"])
        assert event in notes
        if f["treatment"] == "source-time":
            assert all(fits(event, slot) for slot in range(a, b))
        else:
            assert 0 <= a * TICK - event[1] <= MAX_CARRY_FROM_RELEASE and b - a <= CARRY_SLOTS
    return arrangement, fills, reports


def export_midi(score, path):
    midi = mido.MidiFile(type=0, ticks_per_beat=480)
    track = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=400000)])
    midi.tracks.append(track)
    delay = 0
    for note, items in groupby(score):
        ticks = 60 * sum(1 for _ in items)
        if note:
            track.append(mido.Message("note_on", note=note, velocity=80, time=delay))
            track.append(mido.Message("note_off", note=note, velocity=0, time=ticks))
            delay = 0
        else:
            delay += ticks
    track.append(mido.MetaMessage("end_of_track", time=delay))
    midi.save(path)
    found = bytearray()
    active = 0
    elapsed = 0
    for msg in mido.MidiFile(path).tracks[0]:
        assert msg.time % 60 == 0
        elapsed += msg.time
        found.extend(bytes([active]) * (msg.time // 60))
        if msg.type == "note_on":
            assert not active
            active = msg.note
        elif msg.type == "note_off":
            assert active == msg.note
            active = 0
    assert elapsed == len(score) * 60 and active == 0 and found == score


def main():
    prepare_lead()
    source = ROOT / "assets/source.mid"
    source_hash = sha(source.read_bytes())
    assert source_hash == json.loads((ROOT / "assets/source.json").read_text())["midiSha256"]
    lead = (BUILD / "score").read_bytes()
    score, fills, choruses = add_fills(lead, source_notes(source))
    pitches = set(score) - {0}
    hz = [round(440 * 2 ** ((p - 69) / 12)) if p in pitches else 0 for p in range(128)]
    header, n = re.subn(r"static unsigned pitch_hz\[128\] = \{[0-9,]+\};",
                        "static unsigned pitch_hz[128] = {" + ",".join(map(str, hz)) + "};",
                        (BUILD / "score.h").read_text())
    assert n == 1 and max(hz) <= 4400
    midi = BUILD / "chorus-bass.mid"
    export_midi(score, midi)
    (BUILD / "score").write_bytes(score)
    (BUILD / "score.h").write_text(header)
    (BUILD / "bass-provenance.json").write_text(json.dumps({
        "original_prepared_midi_sha256": source_hash, "lead_score_sha256": sha(lead),
        "bass_score_sha256": sha(score), "bass_midi_sha256": sha(midi.read_bytes()),
        "slot_seconds": TICK, "minimum_rest_slots": MIN_GAP, "guards": [LEFT_GUARD, RIGHT_GUARD],
        "minimum_pitch_separation": MIN_SEPARATION, "bass_midi_range": [BASS_LOW, BASS_HIGH],
        "max_carry_from_release_seconds": MAX_CARRY_FROM_RELEASE, "max_carry_slots": CARRY_SLOTS,
        "chorus_ranges_seconds": CHORUS, "guarded_title_hook_seconds": LOCKED_HOOK,
        "changed_lead_notes": 0, "choruses": choruses, "fills": fills,
    }, indent=2) + "\n")
    print(json.dumps(choruses, indent=2))


if __name__ == "__main__":
    main()
