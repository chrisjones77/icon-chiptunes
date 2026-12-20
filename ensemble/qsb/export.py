"""One common in-point for the entire rig. No time stretching or track offsets."""

from pathlib import Path
import base64, json, subprocess as sp
import numpy as np

root = Path(__file__).resolve().parents[1]
b = root / "build/qsb"
roles = json.loads((b / "score.json").read_text())
cuts = json.loads((b / "cuts.json").read_text())
audit = json.loads((b / "audit.json").read_text())
starts = audit["first"]
if len(starts) != 9 or min(starts) <= 0 or max(starts) > 3_300_000:
    raise ValueError("Missing or late DAC start")
first = audit["first"][0] / 1e6
rate = 22050
count = 1083
length = count * (rate // 5)
offset = round(first * rate)
raw = np.stack(
    [np.fromfile(b / f"{i}.f32", "<f4")[offset : offset + length] for i in range(9)]
)
if raw.shape != (9, length):
    raise ValueError("Incomplete guest recording")
pan = np.array([0, -0.54, 0.31, -0.32, 0.58, 0, -0.08, 0.47, -0.52])
levels = np.array([32768 / p["scale"] for p in roles])
matrix = levels[:, None] * np.sqrt(np.column_stack((1 - pan, 1 + pan)))
mix = raw.T @ matrix
gain = 0.84 / max(np.max(abs(mix)), np.max(abs(raw) * matrix.max(axis=1)[:, None]))
print("Peak, RMS", np.max(abs(mix)) * gain, mix.std() * gain, flush=True)
ff = ["ffmpeg", "-v", "error", "-y"]
pcm = ["-f", "f32le", "-ar", str(rate)]
# One raw frame for every 200ms of emulation. Sample the middle of each
# native 4x4 dot. The only additional picture element is the monitor bezel.
frame = int(first * 5)
wall = np.memmap(b / "wall.rgb", "u1", "r", shape=(1100, 240, 640, 3))
stills = wall[frame : frame + count - 1]
assert len(stills) == count - 1
from PIL import Image

Image.fromarray(np.vstack([stills[i] for i in [8, 55, 312, 417, 1070]])).save(
    b / "QSB-Wall.png"
)
filters = "scale=2560:960:flags=neighbor,drawgrid=w=320:h=240:t=3:color=0x01070f,drawbox=x=0:y=0:w=iw:h=ih:t=3:color=0x01070f,tpad=stop_mode=clone:stop=1"
with sp.Popen(
    ff
    + [
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "640x240",
        "-r",
        "5",
        "-i",
        "-",
        "-vf",
        filters,
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-crf",
        "13",
        "-preset",
        "veryfast",
        "-g",
        "10",
        "-movflags",
        "+faststart",
        b / "screen.mp4",
    ],
    stdin=sp.PIPE,
) as p:
    for row in stills:
        p.stdin.write(row.tobytes())
    p.stdin.close()
    assert p.wait() == 0
sp.run(
    ff
    + [
        "-i",
        b / "screen.mp4",
        *pcm,
        "-ac",
        "2",
        "-i",
        "-",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-ar",
        "44100",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        b / "QSB-5-Bit.mp4",
    ],
    input=(mix * gain).astype("<f4").tobytes(),
    check=True,
)


def encode(buf):
    return base64.b64encode(buf).decode()


for i, part in enumerate(roles):
    g = max(matrix[i])
    part["pair"] = (matrix[i] / g).tolist()
    part["audio"] = encode(
        sp.check_output(
            ff + [*pcm, "-ac", "1", "-i", "-", "-sample_fmt", "s16", "-f", "flac", "-"],
            input=(raw[i] * g * gain).astype("<f4").tobytes(),
        )
    )
payload = dict(parts=roles, cuts=cuts, movie=encode((b / "screen.mp4").read_bytes()))
(b / "QSB-Mixer.html").write_text(
    (root / "qsb/mixer.html")
    .read_text()
    .replace("__PAYLOAD__", json.dumps(payload).replace("<", "\\u003c"))
)
