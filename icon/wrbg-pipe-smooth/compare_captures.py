#!/usr/bin/env python3
"""Compare the smoother score with the previous actual native capture."""
from importlib.util import spec_from_file_location, module_from_spec
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.with_name("wrbg-pipe-bass")
OUT = ROOT / "dist/chorus-comparison"

spec = spec_from_file_location("bass_capture_tools", BASE / "compare_captures.py")
tools = module_from_spec(spec)
spec.loader.exec_module(tools)


def transitions(score):
    return int(np.count_nonzero((score != 0) & (score != np.r_[0, score[:-1]])))


def main():
    OUT.mkdir(exist_ok=True)
    before, after = tools.read_capture(BASE), tools.read_capture(ROOT)
    reference = np.genfromtxt(ROOT / "assets/vocal-reference.tsv", delimiter="\t", names=True)
    assert np.allclose(reference["source_seconds"], tools.CLOCK, atol=.0005)
    choruses = []
    for n, bounds in enumerate(tools.CHORUS, 1):
        section = (tools.CLOCK >= bounds[0]) & (tools.CLOCK < bounds[1])
        confirmed = section & (reference["consensus"] == 1)
        actual = reference["yin_midi"][confirmed]
        row = {
            "chorus": n,
            "reference_slots": int(confirmed.sum()),
            "previous_match": int(np.sum(before["pitches"][confirmed] == actual)),
            "smoother_match": int(np.sum(after["pitches"][confirmed] == actual)),
            "previous_note_attacks": transitions(before["score"][section]),
            "smoother_note_attacks": transitions(after["score"][section]),
        }
        choruses.append(row)
        tools.audition(before, after, bounds, OUT / f"chorus-{n}-bass-then-smoother.wav")
    tools.audition(before, after, (82.60, 85.90), OUT / "second-chorus-quick-comparison.wav")
    tools.audition(before, after, (141.80, 147.85), OUT / "final-chorus-quick-comparison.wav")
    report = {
        "order": ["Chorus Bass", "Smoother choruses"],
        "previous_capture_sha256": before["sha256"],
        "smoother_capture_sha256": after["sha256"],
        "capture_midrange_agreement": [before["midrange_score_agreement"], after["midrange_score_agreement"]],
        "choruses": choruses,
        "interpretation": "Note attacks are estimated from the score. The captured pitch comparison uses estimated source vocal pitches.",
    }
    (OUT / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
