"""Check encoded soundtrack, presentation offset, boot edits and complete wall."""

import subprocess as sp, json
import numpy as np
from syslog_cut import b, master, movie, opening, length, intro, events


def streams(path):
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"]


def get(path, *args):
    return sp.check_output(["ffmpeg", "-v", "error", "-i", path, *args, "-"])


v, a = streams(movie)
assert (v["width"], v["height"], int(v["nb_frames"])) == (1920, 1080, intro + length)
assert abs(float(v["duration"]) - 228.6) < 0.001
assert abs(float(a["start_time"]) + float(a["duration"]) - 228.6) < 0.002


def audio(p):
    return get(p, "-map", "0:a", "-c", "copy", "-f", "hash")


assert audio(movie) == audio(master)
print("Same AAC packets", audio(movie).decode().strip())


def times(path):
    return json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a",
                "-show_entries",
                "packet=pts_time",
                "-of",
                "json",
                path,
            ]
        )
    )["packets"]


def pts(path):
    return np.array([float(p["pts_time"]) for p in times(path)])


error = np.max(np.abs(pts(movie) - pts(master) - intro / 5))
print("Maximum audio timestamp error in ms", error * 1000)
assert error < 0.001


def images(p, crop):
    return (
        np.frombuffer(
            get(
                p,
                "-an",
                "-vf",
                crop + "scale=320:120",
                "-pix_fmt",
                "gray",
                "-f",
                "rawvideo",
            ),
            "u1",
        )
        .reshape(-1, 320 * 120)
        .astype("f")
    )


x = images(master, "")
all_frames = images(movie, "crop=1920:720:0:0,")
y = all_frames[intro:]
assert len(x) == len(y) == length
x -= x.mean(1, keepdims=True)
y -= y.mean(1, keepdims=True)
corr = (x * y).mean(1) / (x.std(1) * y.std(1))
print("Lowest picture correlation", corr.min())
assert corr.min() > 0.96
for f in [15, 32, 55]:
    src = np.asarray(opening(f).convert("L").resize((320, 120))).ravel()
    assert np.corrcoef(src, all_frames[f])[0, 1] > 0.96
assert sum(s == "SHOT" for _, s, _ in events) == 57
assert all(
    (b / "startup" / f"launch-{i}.rgba").stat().st_size == 640 * 10 * 4
    for i in range(32)
)
print(
    "Startup, 32 command strips, 57 shots, 1083 performance frames and 12 second audio offset verified"
)
