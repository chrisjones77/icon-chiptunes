#!/usr/bin/env python3
"""Validate fresh guest evidence and package the disk, source and capture."""
from array import array
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"
NAME = "WRBG-The-Pipe-Says-Who-Smooth-ICON-QNX"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def measure(pcm):
    floats = array("f")
    floats.frombytes(pcm)
    return {
        "peak": max(map(abs, floats)),
        "overrange_samples": sum(abs(sample) > 1 for sample in floats),
        "samples": len(floats),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--capture", type=Path, required=True)
    args = parser.parse_args()
    capture = args.capture

    console = (capture / "console.txt").read_text()
    controls = (BUILD / "controls.txt").read_text()
    score = (BUILD / "score").read_bytes()
    alarms = (BUILD / "alarm").stat().st_size // 12
    onsets = sum(bool(n) and p != n for p, n in zip(bytes(1) + score, score))
    assert f"PIPE ticks={len(score)}/{len(score)} passes=1 notes={onsets} missed=0 gap=1" in console
    assert f"PIPE alarms=1 frames={alarms} joined=1 speech=1 faults=0 control=0" in console
    assert re.search(r"PIPE play=1/1 mute=2 seek=2 reset=1 ball=[1-9]\d* action=2", controls)
    assert "joined=1 speech=1 faults=0 control=0" in controls

    disk_check = (BUILD / "disk-check.txt").read_text()
    assert "; clean" in disk_check and f"New image SHA-256 {sha(args.image)}" in disk_check
    raw = measure((capture / "speaker.f32le").read_bytes())
    assert 0.7 < raw["peak"] < 1.0 and raw["overrange_samples"] == 0
    capture_meta = json.loads((capture / "capture.json").read_text())
    assert abs(capture_meta["audio_seconds"] - capture_meta["video_seconds"]) < 0.04

    DIST.mkdir(exist_ok=True)
    pending = BUILD / "native-mux.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-i", str(capture / "capture-video.mp4"),
        "-f", "f32le", "-ar", "22050", "-ac", "1", "-i", str(capture / "speaker.f32le"),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
        "-movflags", "+faststart", "-shortest", str(pending),
    ], check=True)
    decoded = measure(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(pending), "-f", "f32le", "-ac", "1", "-",
    ]))
    assert 0.1 < decoded["peak"] < 1.0 and decoded["overrange_samples"] == 0

    preview = BUILD / "performance.png"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", "113", "-i", str(pending),
        "-frames:v", "1", str(preview),
    ], check=True)
    disk = DIST / (NAME + ".img")
    video = DIST / (NAME + "-Demo.mp4")
    shutil.copyfile(args.image, disk)
    shutil.copyfile(pending, video)
    report = {
        "target": "ICON1, 1024 KiB, QNX 2.05b / SSW 4.10.05, ROM Rel 2.11, Quantum C",
        "music_source": json.loads((ROOT / "assets/source.json").read_text()),
        "lead_arrangement": json.loads((BUILD / "lead-provenance.json").read_text()),
        "bass_fills": json.loads((BUILD / "bass-provenance.json").read_text()),
        "smoothing": json.loads((BUILD / "smoothing.json").read_text()),
        "guest_receipt": [line for line in console.splitlines() if line.startswith("PIPE ")],
        "control_receipt": [line for line in controls.splitlines() if line.startswith("PIPE ")],
        "filesystem_and_base": disk_check.strip(),
        "capture": capture_meta,
        "audio": {
            "raw_pcm": raw,
            "decoded_aac": decoded,
            "mux_gain": 1.0,
            "host_soundtrack": False,
            "source_separation": "Speaker quiet throughout the 5.25 s spoken alarm window and until LPC clears",
        },
        "limits": [
            "Chorus phrasing edits inferred from the bass edition and source pitch probes.",
            "Captions follow archival ASR/editorial cues, quantized to QNX ticks.",
            "No separate listening acceptance or physical hardware verification.",
        ],
        "artifacts": {path.name: {"sha256": sha(path), "bytes": path.stat().st_size} for path in (
            disk, video, BUILD / "pipe", BUILD / "score", BUILD / "alarm", BUILD / "lead.mid", BUILD / "chorus-bass.mid", BUILD / "smooth.mid",
        )},
    }
    verification = BUILD / "verification.json"
    verification.write_text(json.dumps(report, indent=2) + "\n")
    archive = DIST / (NAME + "-Source.zip")
    files = [ROOT / name for name in (
        "README.md", "requirements.txt", "prepare_lead.py", "add_bass.py", "smooth_score.py", "voice.py",
        "build_native.py", "make_disk.py", "verify_controls.py", "package.py", "compare_captures.py",
    )]
    for directory in ("assets", "qnx", "vendor"):
        files.extend(path for path in (ROOT / directory).rglob("*") if path.is_file())
    files.extend(BUILD / name for name in (
        "pipe", "score", "score.h", "alarm", "alarm.h", "lead.mid", "chorus-bass.mid", "lead-provenance.json", "bass-provenance.json", "smoothing.json", "smooth.mid",
        "native-link.txt", "disk-check.txt", "controls.txt", "verification.json", "performance.png",
        "baseline-hashes.txt",
    ))
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        for path in sorted(files):
            bundle.write(path, path.relative_to(ROOT))
        bundle.write(capture / "console.txt", "build/capture-console.txt")
        bundle.write(capture / "capture.json", "build/capture.json")
    with ZipFile(archive) as bundle:
        assert bundle.testzip() is None
    print(json.dumps({"audio": report["audio"], "disk": str(disk), "source": str(archive),
                      "demo": str(video)}, indent=2))


if __name__ == "__main__":
    main()
