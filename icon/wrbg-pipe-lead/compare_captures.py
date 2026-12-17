#!/usr/bin/env python3
"""Align both actual ICON captures to the source and compare chorus pitches."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
FIRST = ROOT.with_name("wrbg-pipe")
NAME = "WRBG-The-Pipe-Says-Who-Lead-First-ICON-QNX"
OUT = ROOT / "dist/chorus-comparison"

# Use the prior review's same pitch detector, timing grid and alignment method.
sys.path.insert(0, str(FIRST / "review"))
from compare import CHORUSES, CLOCK, RATE, TITLE_HOOK, fit_capture, pcm, tone_at, yin


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture(root, score, name):
    path = root / "dist" / (name + "-Demo.mp4")
    report = json.loads((root / "build/verification.json").read_text())
    assert digest(path) == report["artifacts"][path.name]["sha256"]
    audio = pcm(path)
    offset, slope = fit_capture(audio, score)
    measured = tone_at(audio, offset + CLOCK * slope)
    check = ((score >= 52) & (score <= 80) & ~((CLOCK > 107) & (CLOCK < 116)))
    agreement = float(np.mean(measured[check] == score[check]))
    assert agreement > .99, f"Pitch alignment requires review: {agreement:.3%}"
    return audio, measured, {
        "sha256": digest(path), "origin": offset, "scale": slope,
        "midrange_pitch_check_slots": int(check.sum()), "within_score_exact_agreement": agreement,
    }


def synchronized(audio, positions):
    return np.interp(positions * RATE, np.arange(audio.size), audio)


def match(reference, measured, mask):
    actual, target = measured[mask], reference[mask]
    return {
        "slots": int(mask.sum()),
        "exact": int(np.sum(actual == target)),
        "pitch_class": int(np.sum((actual > 0) & ((actual - target) % 12 == 0))),
    }


def draw(data, sections):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(3, 2, figsize=(11.5, 8), sharey=True, layout="constrained")
    for i, (start, end) in enumerate(CHORUSES):
        mask, consensus = sections[i]
        clock = CLOCK[mask]
        known = consensus[mask]
        for j, (label, field, colour) in enumerate(
            (("First ICON capture", "first", "#a95725"), ("Lead-first ICON capture", "lead", "#087066"))
        ):
            ax = axes[i, j]
            notes = data[field][mask].astype(float)
            notes[(notes < 42) | (notes > 88)] = np.nan
            ax.step(clock, notes, where="mid", color=colour, linewidth=1.3)
            ax.scatter(clock[known], data["reference"][mask][known], c="#24272d", s=9, zorder=3)
            if i == 0:
                ax.axvspan(*TITLE_HOOK, color="#dbca68", alpha=.25)
            ax.set(title=f"Chorus {i+1} · {label}", xlim=(start, end), ylim=(42, 88))
            ax.grid(alpha=.2)
            if j == 0:
                ax.set_ylabel("MIDI pitch")
            if i == 2:
                ax.set_xlabel("Original recording time (seconds)")
    fig.suptitle("The Pipe Says Who? — actual ICON chorus captures\n"
                 "Dots show where both estimators agreed on the source vocal pitch. Shading marks the title hook.")
    fig.savefig(OUT / "chorus-pitches.png", dpi=160)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("estimated_vocals", type=Path)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    prior_path = FIRST / "dist/melody-review"
    prior = json.loads((prior_path / "comparison.json").read_text())
    assert digest(args.original) == prior["source_sha256"]
    assert digest(args.estimated_vocals) == prior["estimated_vocal_stem_sha256"]
    first_score = np.frombuffer((FIRST / "build/score").read_bytes(), dtype=np.uint8).astype(int)
    lead_score = np.frombuffer((ROOT / "build/score").read_bytes(), dtype=np.uint8).astype(int)
    data = np.genfromtxt(prior_path / "pitch-comparison.tsv", delimiter="\t", names=True)
    np.testing.assert_allclose(data["source_seconds"], CLOCK, atol=.0005)
    np.testing.assert_array_equal(data["shipped_score"], first_score)
    np.testing.assert_array_equal(data["candidate"], lead_score)
    original = pcm(args.original)
    first, first_pitches, first_meta = capture(FIRST, first_score, "WRBG-The-Pipe-Says-Who-ICON-QNX")
    lead, lead_pitches, lead_meta = capture(ROOT, lead_score, NAME)
    assert first_meta["sha256"] == prior["icon_capture_sha256"]

    consensus = data["consensus"] == 1
    reference = data["yin_midi"].astype(int)
    yin_pitch, yin_q, energy = yin(pcm(args.estimated_vocals))
    np.testing.assert_array_equal(yin_pitch, reference)
    yin_only = (yin_q >= .83) & (energy > .012) & (yin_pitch >= 50) & (yin_pitch <= 82)
    result = []
    sections = []
    for n, (start, end) in enumerate(CHORUSES, 1):
        section = (CLOCK >= start) & (CLOCK < end)
        test = section & consensus
        sections.append((section, test))
        yin_test = section & yin_only
        entry = {
            "chorus": n, "source_seconds": [start, end],
            "consensus": {"first_icon": match(reference, first_pitches, test),
                          "lead_first_icon": match(reference, lead_pitches, test)},
            "yin_only": {"first_icon": match(reference, first_pitches, yin_test),
                         "lead_first_icon": match(reference, lead_pitches, yin_test)},
            "score_sounding_slots": {"first_icon": int(np.sum(first_score[section] != 0)),
                                     "lead_first_icon": int(np.sum(lead_score[section] != 0)),
                                     "total": int(section.sum())},
        }
        if n == 1:
            hook = test & (CLOCK >= TITLE_HOOK[0]) & (CLOCK < TITLE_HOOK[1])
            entry["title_hook"] = {"source_seconds": list(TITLE_HOOK),
                                   "first_icon": match(reference, first_pitches, hook),
                                   "lead_first_icon": match(reference, lead_pitches, hook)}
        result.append(entry)

        # Interpolate the two emulator timebases back onto the actual source time.
        times = start + np.arange(round((end - start) * RATE)) / RATE
        audio = [synchronized(original, times)]
        for capture_audio, meta in ((first, first_meta), (lead, lead_meta)):
            audio.append(synchronized(capture_audio, meta["origin"] + times * meta["scale"]))
        gap = np.zeros(round(.75 * RATE))
        audition = np.concatenate([chunk for item in audio
                                   for chunk in (item * (.79 / max(np.max(np.abs(item)), .01)), gap)])
        wavfile.write(OUT / f"chorus-{n}-original-first-icon-lead-icon.wav",
                      RATE, np.rint(audition * 32767).astype("<i2"))

    report = {
        "source_sha256": prior["source_sha256"],
        "lead_midi_sha256": prior["midi_sha256"],
        "capture_alignment": {"first_icon": first_meta, "lead_first_icon": lead_meta},
        "method": "Actual captured speaker pitch versus agreeing CREPE Tiny / YIN estimates from a vocal stem, with a separate YIN-only comparison",
        "listening_order": ["Original recording", "First native ICON capture", "Lead-first native ICON capture"],
        "audition_adjustments": "mono, source time alignment, per-excerpt peak match, 0.75 s silence between excerpts",
        "scope": "pitch agreement only; estimated vocal pitches, sparse first-chorus reference, no independent listener assessment",
        "choruses": result,
    }
    (OUT / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    draw({"first": first_pitches, "lead": lead_pitches, "reference": reference}, sections)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
