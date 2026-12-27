"""Audit the delivered media, including embedded lyrics and stereo channels."""

import json
import re
import subprocess as sp
import sys
from pathlib import Path

import numpy as np

take = Path(__file__).resolve().parents[1] / "build/choir"
opening = "--opening" in sys.argv
offset = 26 if opening else 0
out = take.parent / "encore" if opening else take

movie = out / "Pipe-Choir.mp4"
ff = ["ffmpeg", "-v", "error", "-i", movie]
streams = json.loads(
    sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie])
)["streams"]
assert [s["codec_name"] for s in streams] == ["h264", "aac", "mov_text"]
assert (streams[0]["width"], streams[0]["height"], int(streams[0]["nb_frames"])) == (
    2560,
    960,
    845 + 5 * offset,
)
for s in streams[:2]:
    assert abs(float(s["duration"]) - (169 + offset)) < 0.01


def lines(s):
    return [
        x for x in s.splitlines() if x.strip() and not x.isdigit() and " --> " not in x
    ]


captions = lines(sp.check_output([*ff, "-map", "0:s", "-f", "srt", "-"]).decode())
assert captions == lines((out / "lyrics.srt").read_text()) and len(captions) == 72
# Compare all physical cells across the performance, independent of the UI.
frames = np.frombuffer(
    sp.check_output(
        [
            *ff,
            "-an",
            "-vf",
            "fps=1,scale=640:240",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    ),
    np.uint8,
).reshape(-1, 4, 60, 8, 80)
change = np.ptp(frames[offset:], axis=0)
dynamic = (change > 32).sum(axis=(1, 3))
print("Pixels with luma change >32 by cell", dynamic)
assert dynamic.shape == (4, 8)
# A static nameplate and network map are expected. All remaining screens animate.
assert np.all(np.delete(dynamic.ravel(), [2, 4]) > 15)
stereo = np.frombuffer(
    sp.check_output([*ff, "-vn", "-f", "f32le", "-"]), "<f4"
).reshape(-1, 2)
assert (
    np.isfinite(stereo).all()
    and np.max(np.abs(stereo)) < 1
    and np.min(stereo.std(axis=0)) > 0.03
)
print(
    "Decoded mix peak and RMS by channel",
    np.max(abs(stereo), axis=0),
    stereo.std(axis=0),
)
# Spot-check no reintroduction of speech-chip idle ringing in verse two.
for i in range(1, 4):
    x = np.fromfile(take / f"{i}.f32", "<f4")[53 * 22050 : 64 * 22050]
    print("Rest", i, float(x.std()))
    assert x.std() < 0.0001
report = json.loads((take / "audit.json").read_text())["nodes"]
roles = json.loads((out.parent / "synth/score.json").read_text())
for part in roles:
    actual = int(re.search(r"notes=(\d+)", report[str(part["node"])])[1])
    assert actual == part["events"]
for n in (26, 27):
    assert "frames=826 " in report[str(n)]
print("All 72 lines, both video guest records and MIDI event counts verified.")


if opening:
    rate = 22050
    assert np.max(abs(stereo[: 11 * rate])) < 0.001
    assert stereo[13 * rate : 23 * rate].std() > 0.02
    assert np.max(abs(stereo[25 * rate : 26 * rate])) < 0.001

    # Lossless mixer channels should reproduce every concert sample.
    def decode(path):
        return np.frombuffer(
            sp.check_output(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-"]),
            "<i2",
        )

    for i in range(12):
        track = decode(out / f"{i}.flac")
        song = decode(take / f"{i}.flac")
        assert np.array_equal(track[offset * rate :], song)
        assert (
            not track[: 12 * rate].any() and not track[24 * rate : offset * rate].any()
        )
        if i < 4:
            assert not track[12 * rate : 24 * rate].any()
        else:
            # The percussionist has a written rest in this passage.
            reference = song[40 * rate : 50 * rate]
            section = track[13 * rate : 23 * rate]
            if reference.any():
                assert np.corrcoef(reference, section)[0, 1] > 0.9999
            else:
                assert not section.any()
    print(
        "All twelve concert recordings unchanged. Instrumental reprise matches its source."
    )

    def frame_hashes(path):
        digest = sp.check_output(
            ["ffmpeg", "-v", "error", "-i", path, "-map", "0:v", "-f", "framemd5", "-"],
            text=True,
        )
        return [s.split(",")[-1] for s in digest.splitlines() if not s.startswith("#")]

    assert frame_hashes(movie) == frame_hashes(out / "opening.mp4") + frame_hashes(
        take / "concert.mp4"
    )
    print("All 975 decoded video frames match the two source takes.")
