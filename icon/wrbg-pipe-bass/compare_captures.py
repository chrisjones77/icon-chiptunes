#!/usr/bin/env python3
"""Measure the added bass in the actual emulator capture and prepare auditions."""
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from scipy.io import wavfile

from add_bass import CHORUS, TICK

ROOT = Path(__file__).resolve().parent
LEAD = ROOT.with_name("wrbg-pipe-lead")
FIRST = ROOT.with_name("wrbg-pipe")
OUT = ROOT / "dist/chorus-comparison"
sys.path.insert(0, str(FIRST / "review"))
from compare import CLOCK, RATE, fit_capture, midi_pitch, pcm, tone_at


def digest(path):
    with path.open("rb") as stream:
        return sha256(stream.read()).hexdigest()


def read_capture(root):
    report = json.loads((root / "build/verification.json").read_text())
    media, = root.glob("dist/*-Demo.mp4")
    score_path = root / "build/score"
    assert digest(media) == report["artifacts"][media.name]["sha256"]
    assert digest(score_path) == report["artifacts"]["score"]["sha256"]
    score = np.frombuffer(score_path.read_bytes(), dtype=np.uint8).astype(int)
    audio = pcm(media)
    offset, rate = fit_capture(audio, score)
    pitches = tone_at(audio, offset + CLOCK * rate)
    # AAC attack ringing can report frequencies above any possible app note.
    # Retry later within the same 50 ms slot before counting it as a mismatch.
    for shift in (.002, .004, .006):
        invalid = (score != 0) & (pitches > 96)
        if not np.any(invalid):
            break
        pitches[invalid] = tone_at(audio, offset + (CLOCK[invalid] + shift) * rate)
    anchors = (score >= 52) & (score <= 80) & ~((CLOCK > 107) & (CLOCK < 116))
    agreement = float(np.mean(pitches[anchors] == score[anchors]))
    assert agreement > .99
    return {
        "audio": audio, "score": score, "pitches": pitches, "offset": offset, "rate": rate,
        "sha256": digest(media), "midrange_score_agreement": agreement,
    }


def excerpt(capture, start, end):
    times = start + np.arange(round((end - start) * RATE)) / RATE
    index = (capture["offset"] + times * capture["rate"]) * RATE
    return np.interp(index, np.arange(len(capture["audio"])), capture["audio"])


def measured_note(audio):
    x = audio - np.mean(audio)
    idx = np.flatnonzero((x[1:] > 0) & (x[:-1] <= 0))
    assert len(idx) >= 3, "Too few periods inside the fill"
    crossing = idx - x[idx] / (x[idx + 1] - x[idx])
    frequency = RATE / np.median(np.diff(crossing))
    return int(midi_pitch(frequency))


def rms(audio):
    return float(np.sqrt(np.mean(audio ** 2)))


def audition(before, after, source_range, path):
    a, b = (excerpt(c, *source_range) for c in (before, after))
    gap = np.zeros(round(.75 * RATE))
    gain = .79 / max(np.max(np.abs(a)), np.max(np.abs(b)))
    samples = np.concatenate((a, gap, b)) * gain
    wavfile.write(path, RATE, np.rint(samples * 32767).astype("<i2"))


def main():
    OUT.mkdir(exist_ok=True)
    lead, bass = read_capture(LEAD), read_capture(ROOT)
    provenance = json.loads((ROOT / "build/bass-provenance.json").read_text())
    assert digest(LEAD / "build/score") == provenance["lead_score_sha256"]
    assert np.array_equal(bass["score"][lead["score"] != 0], lead["score"][lead["score"] != 0])
    measured_fills = []
    for event in provenance["fills"]:
        first, last = event["slots"]
        span = (first * TICK + .012, last * TICK - .012)
        before, after = (excerpt(c, *span) for c in (lead, bass))
        measured = measured_note(after)
        assert measured == event["pitch"], (event, measured)
        assert rms(before) < .018 and rms(after) > .1
        measured_fills.append({
            "chorus": event["chorus"], "source_seconds": [first * TICK, last * TICK],
            "treatment": event["treatment"], "expected_midi": event["pitch"], "captured_midi": measured,
            "lead_first_rms": rms(before), "bass_edition_rms": rms(after),
        })

    reference = np.genfromtxt(FIRST / "dist/melody-review/pitch-comparison.tsv", delimiter="\t", names=True)
    assert np.allclose(reference["source_seconds"], CLOCK, atol=.0005)
    assert np.array_equal(reference["candidate"], lead["score"])
    rows = []
    for number, bounds in enumerate(CHORUS, 1):
        section = (CLOCK >= bounds[0]) & (CLOCK < bounds[1])
        anchor = section & (reference["consensus"] == 1)
        lead_pass = int(np.sum(lead["pitches"][anchor] == reference["yin_midi"][anchor]))
        bass_pass = int(np.sum(bass["pitches"][anchor] == reference["yin_midi"][anchor]))
        assert bass_pass >= lead_pass
        rows.append({"chorus": number, "agreed_vocal_pitch_slots": int(anchor.sum()),
                     "lead_first_exact": lead_pass, "bass_edition_exact": bass_pass,
                     "bass_fills": sum(f["chorus"] == number for f in measured_fills)})
        audition(lead, bass, bounds, OUT / f"chorus-{number}-lead-first-then-bass.wav")
    audition(lead, bass, (144.4, 147.85), OUT / "final-chorus-quick-comparison.wav")

    report = {
        "order": ["Lead-first native ICON capture", "Chorus-bass native ICON capture"],
        "audio_preparation": "mono, aligned to source time, shared gain for each pair, 0.75 s separation",
        "lead_first_capture_sha256": lead["sha256"], "bass_capture_sha256": bass["sha256"],
        "lead_first_midrange_agreement_with_score": lead["midrange_score_agreement"],
        "bass_edition_midrange_agreement_with_score": bass["midrange_score_agreement"],
        "lead_slots_changed": 0,
        "pitch_probe": "Mid-slot rising-crossing period; out-of-range captures retried within the same slot to reject attack ringing.",
        "captured_bass_fills": measured_fills,
        "original_vocal_pitch_agreement": rows,
        "limits": "Pitch agreement is a machine comparison against an estimated source vocal, not listening acceptance.",
    }
    (OUT / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
