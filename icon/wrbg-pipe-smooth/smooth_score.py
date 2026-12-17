#!/usr/bin/env python3
"""Shape chorus note lengths and bass register on the native 50 ms grid."""
import csv
from itertools import groupby
import json
import re
from hashlib import sha256

from add_bass import BUILD, ROOT, CHORUS, LOCKED_HOOK, native_slot, export_midi, main as prepare_bass


def runs(data):
    at = 0
    for pitch, group in groupby(data):
        end = at + sum(1 for _ in group)
        yield at, end, pitch
        at = end


def main():
    prepare_bass()
    original = (BUILD / "score").read_bytes()
    provenance = json.loads((ROOT / "assets/bass-provenance.json").read_text())
    assert sha256(original).hexdigest() == provenance["bass_score_sha256"]
    with (ROOT / "assets/vocal-reference.tsv").open() as table:
        reference = list(csv.DictReader(table, delimiter="\t"))
    assert len(reference) == len(original)
    anchors = {i: int(row["yin_midi"]) for i, row in enumerate(reference) if row["consensus"] == "1"}
    locked = range(*map(native_slot, LOCKED_HOOK))
    bass = {i for fill in provenance["fills"] for i in range(*fill["slots"])}
    score = bytearray(original)
    changes = []

    def update(start, end, applied, kind):
        before = list(score[start:end])
        if before == [applied] * (end - start):
            return
        if any(i in locked or (i in anchors and anchors[i] != applied) for i in range(start, end)):
            return
        score[start:end] = bytes([applied]) * (end - start)
        changes.append({"kind": kind, "slots": [start, end], "before": before, "pitch": applied})

    for start, end in CHORUS:
        left, right = map(native_slot, (start, end))
        phrases = list(runs(original))
        for j in range(1, len(phrases) - 1):
            a, b, pitch = phrases[j]
            if a < left or b > right or b - a != 1 or not pitch or a in bass:
                continue
            # Remove isolated octave spikes only where the surrounding scored
            # pitches support folding to their register and the vocal probe
            # does not protect the attack.
            neighbours = [event[2] for event in phrases[max(0, j-3):j]
                          + phrases[j+1:j+4] if event[2] and abs(event[0] - a) <= 10]
            if len(neighbours) < 2:
                continue
            center = sorted(neighbours)[len(neighbours) // 2]
            if abs(pitch - center) >= 10:
                folded = min((pitch - 12, pitch + 12), key=lambda n: abs(center - n))
                if abs(folded - center) <= 4:
                    update(a, b, folded, "tame-octave-spike")

        phrases = list(runs(score))
        for j in range(1, len(phrases) - 1):
            a, b, pitch = phrases[j]
            if a < left or b > right or pitch:
                continue
            previous = phrases[j - 1]
            following = phrases[j + 1]
            if previous[1]-1 in bass or following[0] in bass or previous[2] < 49:
                continue
            if previous[2] == following[2] and b - a <= 4:
                update(a, b, previous[2], "tie-repeated-pitch")
            elif b - a >= 3 and previous[1] - previous[0] >= 3:
                update(a, a + min(2, b - a - 2), previous[2], "sustain-lead-tail")

    for fill in provenance["fills"]:
        a, b = fill["slots"]
        previous = next((n for n in reversed(original[max(0, a-8):a]) if n), 0)
        after = next((n for n in original[b:b+8] if n), 0)
        neighbours = [n for n in (previous, after) if n]
        up = fill["pitch"] + 12
        if fill["pitch"] <= 39 and neighbours and up <= min(neighbours) - 5:
            update(a, b, up, "raise-deep-bass-octave")

    allowed = [range(*map(native_slot, section)) for section in CHORUS]
    assert all((any(i in section for section in allowed) and i not in locked) or old == new
               for i, (old, new) in enumerate(zip(original, score)))
    assert all(original[i] != pitch or score[i] == pitch for i, pitch in anchors.items())
    assert any(change["kind"] == "tie-repeated-pitch" for change in changes)
    hz = [round(440 * 2 ** ((p - 69) / 12)) if p and p in score else 0 for p in range(128)]
    header, count = re.subn(r"static unsigned pitch_hz\[128\] = \{[0-9,]+\};",
                           "static unsigned pitch_hz[128] = {" + ",".join(map(str,hz)) + "};",
                           (BUILD / "score.h").read_text())
    assert count == 1 and max(hz) <= 4400
    (BUILD / "score").write_bytes(score)
    (BUILD / "score.h").write_text(header)
    export_midi(score, BUILD / "smooth.mid")
    report = {
        "previous_score_sha256": sha256(original).hexdigest(),
        "smooth_score_sha256": sha256(score).hexdigest(),
        "edition": "Smoother chorus phrasing",
        "slot_ms": 50,
        "changes": changes,
        "counts": {kind: sum(c["kind"] == kind for c in changes)
                   for kind in sorted({c["kind"] for c in changes})},
        "rest_slots_filled": sum(a == 0 and b != 0 for a, b in zip(original, score)),
    }
    (BUILD / "smoothing.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["counts"], report["rest_slots_filled"])


if __name__ == "__main__":
    main()
