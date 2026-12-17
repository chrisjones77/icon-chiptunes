#!/usr/bin/env python3
"""Separate lead extraction, native PCM timing, and ChipTune Hero audition."""
from collections import Counter
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import argparse
import json
import subprocess

import mido
import numpy as np
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build/melody-review"
OUT = ROOT / "dist/melody-review"
TRACK = "49994749-b70b-4972-8c36-e62ab2c917e1"
RATE = 16000
CREPE_SEED = 49994749
TICK = .05
CHORUSES = [(38.56, 51.30), (72.42, 85.92), (131.98, 147.88)]
ALARM = (108.6, 113.85)
TITLE_HOOK = (47.64, 48.70)
CLOCK = np.arange(3304) * TICK + TICK / 2


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pcm(path):
    return np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
        "-ar", str(RATE), "-ac", "1", "-",
    ]), dtype="<f4").copy()


def midi_pitch(hz):
    return np.rint(69 + 12 * np.log2(np.maximum(hz, 1) / 440)).astype(int)


def yin(audio):
    # Independent YIN-like period estimates for frames centered on the ICON tick.
    # Use the first sufficiently deep valley to discourage subharmonics.
    low_lag, high_lag, window = 19, 156, 1024
    padded = np.pad(audio, (window // 2, window))
    offsets = np.rint(CLOCK * RATE).astype(int)
    frames = np.lib.stride_tricks.sliding_window_view(padded, window)[offsets]
    energy = np.sqrt(np.mean(frames ** 2, axis=1))
    baseline = frames[:, :window - high_lag]
    errors = np.column_stack([
        np.mean((baseline - frames[:, lag:lag + baseline.shape[1]]) ** 2, axis=1)
        for lag in range(1, high_lag + 1)
    ])
    df = errors * np.arange(1, high_lag + 1) / (np.cumsum(errors, axis=1) + 1e-8)
    pitches = np.zeros(len(CLOCK), int)
    quality = np.zeros(len(CLOCK))
    for i, curve in enumerate(df):
        valleys = signal.find_peaks(-curve)[0]
        valleys = valleys[(valleys >= low_lag - 1) & (curve[valleys] < .38)]
        if not valleys.size:
            continue
        j = valleys[0]
        lhs, center, rhs = curve[j-1:j+2]
        offset = (lhs - rhs) / max(2 * (lhs - 2 * center + rhs), 1e-6)
        pitches[i] = midi_pitch(RATE / (j + 1 + offset))
        quality[i] = 1 - curve[j]
    return pitches, quality, energy


def crepe(audio):
    import torch
    import torchcrepe

    np.random.seed(CREPE_SEED)  # TorchCREPE dithers pitch estimates through SciPy.
    torch.set_num_threads(4)
    f0, probability = torchcrepe.predict(
        torch.from_numpy(audio[round(TICK * RATE / 2):]).unsqueeze(0),
        RATE, round(TICK * RATE), fmin=110, fmax=830, model="tiny", batch_size=24,
        decoder=torchcrepe.decode.weighted_argmax, return_periodicity=True,
    )
    # Center on the middle of each 50 ms slot.
    positions = np.arange(len(CLOCK))
    return midi_pitch(f0.numpy()[0, positions]), probability.numpy()[0, positions]


def tone_at(audio, times):
    """Estimate one-bit speaker pitch from rising crossings close to slot centers."""
    width = 264
    center = np.rint(times * RATE).astype(int)
    indices = center[:, None] + np.arange(-width, width)
    window = audio[np.clip(indices, 0, audio.size - 1)]
    up = (window[:, 1:] > 0) & (window[:, :-1] <= 0)
    result = np.zeros(len(times), int)
    for i, wave in enumerate(window):
        if np.sqrt(np.mean(wave ** 2)) < .035:
            continue
        at = np.flatnonzero(up[i])
        if len(at) >= 2:
            x = wave[at]
            y = wave[at + 1]
            crossing = at - x / (y - x)
            distance = np.diff(crossing)
            result[i] = midi_pitch(RATE / np.median(distance))
    return result


def fit_capture(audio, old):
    # Match sparse anchors from the known ROM score by pitch and local time.
    anchors = np.flatnonzero((old >= 52) & (old <= 80)
                            & ~((CLOCK > 107) & (CLOCK < 116)))[::37]
    grid = [(offset, rate) for offset in np.arange(2.15, 3.15, .05)
            for rate in np.arange(.993, 1.009, .0005)]
    def fit(pair):
        offset, rate = pair
        seen = tone_at(audio, offset + CLOCK[anchors] * rate)
        return np.mean(seen == old[anchors])
    first = max(grid, key=fit)
    grid = [(first[0] + dx, first[1] + dy) for dx in np.arange(-.045, .05, .01)
            for dy in np.arange(-.00045, .00046, .0001)]
    offset, rate = max(grid, key=fit)
    return float(offset), float(rate)


def smooth(notes, minimum):
    result = notes.copy()
    at = 0
    for value, items in groupby(notes):
        end = at + sum(1 for _ in items)
        if end - at < minimum:
            p = notes[at - 1] if at else 0
            q = notes[end] if end < len(notes) else 0
            if value and p != q:
                result[at:end] = p if p and abs(p - value) <= 2 else 0
            elif p == q:
                result[at:end] = p
        at = end
    return result


def run_score(values):
    for pitch, items in groupby(values):
        slots = sum(1 for _ in items)
        while slots:
            count = min(slots, 32)  # 32 slots × .125 beats = 4 beats.
            yield {"note": int(pitch) if pitch else None, "beats": count / 8}
            slots -= count


def prepare_hero(values, base, prefix, preview):
    # Hero uses 150 BPM as an exact 50 ms grid at 1/8 beat; this is a timebase.
    # Partition only at run boundaries and check export against the slot grid.
    fixtures, notes, source_notes = [], [], []
    begin = 0
    slots = 0
    for event in run_score(values):
        ticks = round(event["beats"] * 8)
        if notes and (len(notes) >= 30 or slots + ticks > 248):
            fixtures.append((notes, source_notes, begin, slots))
            begin += slots
            slots = 0
            notes, source_notes = [], []
        notes.append(event)
        source_notes = [{"note": None, "beats": .125}]  # replaced below for phrase A/B
        slots += ticks
    if notes:
        fixtures.append((notes, source_notes, begin, slots))
    result = []
    for i, (candidate, source_notes, start, count) in enumerate(fixtures):
        if preview:
            reference = list(run_score(base[start:start + count]))
            if len(reference) <= 32:
                source_notes = reference
        result.append({
            "name": f"{prefix}-{i+1:02d}", "preview": preview, "slot_count": count, "slot_start": start,
            "fixture": {
                "schema": "wrbg-word-fixture", "version": 1,
                "id": "CH-PIPE-DEMO", "word": "OVERFLOW", "revision": 1, "bpm": 150,
                "notes": source_notes,
                "candidate": {"id": "CH-PIPE-LEAD", "word": "LEAD", "notes": candidate},
                "credit": f"WRBG {TRACK}, lead contour inferred from source recording",
            },
        })
    return result


def stitch_midi(fixtures, folder, target):
    output = mido.MidiFile(type=0, ticks_per_beat=480)
    data = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=400000)])
    output.tracks.append(data)
    rest = 0
    for item in fixtures:
        midi = mido.MidiFile(folder / (item["name"] + ".mid"))
        for message in midi.tracks[0]:
            if message.type == "end_of_track":
                rest += message.time
            elif message.type != "set_tempo":
                data.append(message.copy(time=message.time + rest))
                rest = 0
    data.append(mido.MetaMessage("end_of_track", time=rest))
    output.save(target)


def read_midi_slots(path, size):
    slots = np.zeros(size, dtype=np.uint8)
    pos, active, begin = 0, None, 0
    for msg in mido.MidiFile(path).tracks[0]:
        pos += msg.time
        if pos % 60:
            raise ValueError("MIDI timing does not match native 50 ms ticks")
        if msg.type == "note_on" and msg.velocity:
            if active is not None:
                raise ValueError("MIDI must be monophonic")
            begin, active = pos // 60, msg.note
        elif msg.type == "note_off":
            assert active == msg.note
            slots[begin:pos // 60] = active
            active = None
    assert active is None and pos == size * 60
    return slots


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("vocals", type=Path)
    parser.add_argument("hero", type=Path)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    source = json.loads((ROOT / "assets/source.json").read_text())
    assert digest(args.original) == source["sourceSha256"]
    shipped_path = ROOT / "build/score"
    verification = json.loads((ROOT / "build/verification.json").read_text())
    assert digest(shipped_path) == verification["artifacts"]["score"]["sha256"]
    old = np.frombuffer(shipped_path.read_bytes(), dtype=np.uint8).astype(int)
    original, vocal = pcm(args.original), pcm(args.vocals)
    icon_path = ROOT / "dist/WRBG-The-Pipe-Says-Who-ICON-QNX-Demo.mp4"
    assert digest(icon_path) == verification["artifacts"][icon_path.name]["sha256"]
    icon = pcm(icon_path)
    offset, slope = fit_capture(icon, old)
    recorded = tone_at(icon, offset + CLOCK * slope)
    print(f"Capture alignment: {offset:.3f}s start, {slope:.5f} slope", flush=True)
    a, aq = crepe(vocal)
    print("CREPE contour complete", flush=True)
    b, bq, energy = yin(vocal)
    anchor = (a == b) & (aq >= .68) & (bq >= .77) & (energy > .012)
    chorus = [(CLOCK >= start) & (CLOCK < end) for start, end in CHORUSES]
    hook_slots = (CLOCK >= TITLE_HOOK[0]) & (CLOCK < TITLE_HOOK[1])
    grouped = []
    trials = []
    for threshold in (.48, .58, .68, .78):
        for minimum in (2, 3, 4):
            voiced = (aq >= threshold) & (energy >= .012) & (a >= 50) & (a <= 82)
            contour = smooth(np.where(voiced, a, 0), minimum)
            fallback = smooth(np.where(old >= 36, old, 0), 2)
            # Avoid hopping to accompaniment on breaths inside a phrase.
            near = ndimage.maximum_filter1d(contour != 0, size=9)
            candidate = np.where(contour > 0, contour, np.where(near, 0, fallback))
            mask = (CLOCK >= ALARM[0]) & (CLOCK < ALARM[1])
            candidate[mask] = 0
            # Protect the sparse, source-supported title phrase deliberately.
            candidate[hook_slots] = old[hook_slots]
            train = (chorus[0] | chorus[1]) & anchor
            agreement = float(np.mean(candidate[train] == b[train]))
            ch = candidate[chorus[0] | chorus[1]]
            onset = int(np.count_nonzero((ch != 0) & (ch != np.r_[0, ch[:-1]])))
            # Prefer fewer transitions among equally well-matched candidates.
            merit = agreement - .001 * onset
            trials.append({"periodicity": threshold, "minimum_ticks": minimum,
                           "training_agreement": agreement, "training_onsets": onset, "merit": merit})
            grouped.append(candidate)
    winner = max(range(len(trials)), key=lambda i: trials[i]["merit"])
    candidate = grouped[winner]

    full = prepare_hero(candidate, old, "full", False)
    previews = []
    ranges = []
    for number, (start, end) in enumerate(CHORUSES, 1):
        first, last = round(start / TICK), round(end / TICK)
        ranges.append((first, last))
        previews.extend(prepare_hero(candidate[first:last], old[first:last], f"chorus-{number}", True))
    fixture_path = WORK / "hero-fixtures.json"
    fixture_path.write_text(json.dumps({"fixtures": full + previews}, indent=2) + "\n")
    rendered = WORK / "hero"
    subprocess.run(["node", str(Path(__file__).with_name("render-hero.mjs")),
                    str(args.hero), str(fixture_path), str(rendered)], check=True)
    midi = OUT / "Pipe-Says-Who-lead-first.mid"
    stitch_midi(full, rendered, midi)
    derived = read_midi_slots(midi, candidate.size)
    np.testing.assert_array_equal(derived, candidate)
    (OUT / "Pipe-Says-Who-lead-first.score").write_bytes(derived.tobytes())

    from scipy.io import wavfile
    report = []
    for n, ((first, last), mask) in enumerate(zip(ranges, chorus), 1):
        probe = mask & anchor
        yin_probe = mask & (bq >= .83) & (energy > .012) & (b >= 50) & (b <= 82)
        hook = hook_slots & anchor if n == 1 else None
        info = {
            "chorus": n, "source_range_seconds": list(CHORUSES[n-1]),
            "consensus_slots": int(probe.sum()), "total_slots": int(mask.sum()),
            "yin_only_check": {
                "slots": int(yin_probe.sum()),
                "icon_exact": float(np.mean(recorded[yin_probe] == b[yin_probe])),
                "candidate_exact": float(np.mean(candidate[yin_probe] == b[yin_probe])),
            },
            "icon_capture_exact": float(np.mean(recorded[probe] == b[probe])),
            "shipped_score_exact": float(np.mean(old[probe] == b[probe])),
            "candidate_exact": float(np.mean(candidate[probe] == b[probe])),
            "icon_capture_octave_agnostic": float(np.mean(
                (recorded[probe] > 0) & (recorded[probe] % 12 == b[probe] % 12))),
            "shipped_score_octave_agnostic": float(np.mean(
                (old[probe] > 0) & (old[probe] % 12 == b[probe] % 12))),
            "candidate_octave_agnostic": float(np.mean(
                (candidate[probe] > 0) & (candidate[probe] % 12 == b[probe] % 12))),
        }
        if hook is not None:
            info["title_hook"] = {
                "consensus_slots": int(hook.sum()), "range_seconds": list(TITLE_HOOK),
                "icon_capture_exact": int(np.count_nonzero(recorded[hook] == b[hook])),
                "shipped_score_exact": int(np.count_nonzero(old[hook] == b[hook])),
                "candidate_exact": int(np.count_nonzero(candidate[hook] == b[hook])),
                "pitch_counts": dict(Counter(b[hook].tolist())),
            }
        report.append(info)

        start, end = first * TICK, last * TICK
        excerpt = original[round(start * RATE):round(end * RATE)]
        shipped = icon[round((offset + start * slope) * RATE):round((offset + end * slope) * RATE)]
        clips = []
        for item in previews:
            if item["name"].startswith(f"chorus-{n}-"):
                audio = pcm(rendered / (item["name"] + ".wav"))
                clips.append(audio[:round(item["slot_count"] * TICK * RATE)])
        pause = np.zeros(round(RATE * .75))
        segments = [excerpt, shipped, np.concatenate(clips)]
        mono = np.concatenate([x for segment in segments
                               for x in (segment * (.79 / max(np.max(np.abs(segment)), .01)), pause)])
        wavfile.write(OUT / f"chorus-{n}-original-icon-hero.wav", RATE, np.rint(mono*32767).astype("<i2"))

    header = "source_seconds\tcrepe_midi\tyin_midi\tconsensus\tshipped_score\ticon_capture\tcandidate"
    np.savetxt(OUT / "pitch-comparison.tsv",
               np.column_stack((CLOCK, a, b, anchor, old, recorded, candidate)),
               delimiter="\t", fmt=["%.3f"] + ["%d"] * 6, header=header, comments="")
    match_mask = ((old >= 52) & (old <= 80) & ~((CLOCK > 107) & (CLOCK < 116)))
    details = {
        "source_sha256": digest(args.original),
        "estimated_vocal_stem_sha256": digest(args.vocals),
        "icon_capture_sha256": digest(icon_path),
        "midi_sha256": digest(midi),
        "alignment": {"capture_seconds_at_score_zero": offset, "capture_seconds_per_score_second": slope,
                      "expected_pitch_match_on_midrange_ticks": float(np.mean(recorded[match_mask] == old[match_mask]))},
        "crepe_seed": CREPE_SEED,
        "reference": "htdemucs vocal estimate; CREPE tiny and YIN-like period estimator exact-pitch consensus",
        "comparison_caveat": "CREPE contributes to candidate generation and to the consensus; agreement is diagnostic only.",
        "search": {"trials": trials, "selected": trials[winner],
                   "fit": "Choruses 1 and 2 only; chorus 3 retained for checking the selected parameters."},
        "all_choruses": report,
        "guarded_source_phrase": {"seconds": list(TITLE_HOOK), "policy": "Retain exact shipped slots across the first title hook due to sparse agreement and supported shipped pitches"},
        "hero_revision": subprocess.check_output(["git", "-C", str(args.hero), "rev-parse", "HEAD"], text=True).strip(),
        "hero_fixture_count": len(full),
        "export_timebase_bpm": 150,
        "native_score_slots": len(candidate),
        "native_score_note_changes": int(np.count_nonzero(
            (candidate > 0) & (candidate != np.r_[0, candidate[:-1]]))),
    }
    (OUT / "comparison.json").write_text(json.dumps(details, indent=2) + "\n")
    print(json.dumps({k: v for k, v in details.items() if k != "search"}, indent=2))


if __name__ == "__main__":
    main()
