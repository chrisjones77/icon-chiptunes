import os
from config import recording
import ctypes as c, numpy as np, struct, subprocess as sp
from pathlib import Path
from PIL import Image

lib = c.CDLL(os.environ.get("LZ4_LIB", "/opt/homebrew/lib/liblz4.dylib"))


def pack(img):
    im = img.convert("RGB").quantize(16, method=Image.Quantize.MEDIANCUT, dither=0)
    p = np.array((im.getpalette() + [0] * 48)[:48]).reshape(16, 3)
    p[1] = [100, 222, 200] if not np.any(np.array(im) == 1) else p[1]
    hdr = (((p + 8) // 17) @ [16, 256, 4096]).astype("<u2")
    a = np.asarray(im)
    raw = hdr.tobytes() + (a[:, ::2] + 16 * a[:, 1::2]).tobytes()
    assert len(raw) == 9632
    buf = c.create_string_buffer(10000)
    n = lib.LZ4_compress_HC(raw, buf, len(raw), 10000, 9)
    assert n
    return buf.raw[:n]


def word(n):
    return struct.pack("<H", n)


def pcm():
    x = np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(recording()),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "6400",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "f",
    )
    assert len(x) >= 960000 and np.max(abs(x[:960000])) > 0
    x = x[:960000]
    return np.pad(x * (29000 / abs(x).max()), 320)


def save(j, frames, idx, x):
    if not 0 <= j < 12 or len(x) != 960640:
        raise ValueError("Expected a station index and a padded 150 second recording")
    if len(idx) != 1500 or not 0 <= min(idx) <= max(idx) < len(frames) <= 320:
        raise ValueError("Invalid frame references")
    banks = [b""]
    info = np.zeros((3, 320), "<u2")
    for n, v in enumerate(frames):
        if len(banks[-1]) + len(v) > 56000:
            banks.append(b"")
        info[:, n] = len(banks) - 1, len(banks[-1]), len(v)
        banks[-1] += v
    snd = x[j * 80000 : j * 80000 + 80640].copy()
    snd[:640] *= np.linspace(0, 1, 640)
    snd[-640:] *= np.linspace(1, 0, 640)
    chunks = [a.tobytes() for a in np.split(snd.astype("<i2"), 3)] + banks
    meter = np.minimum(159, x[320:-320].reshape(1500, 640).std(1) * 0.023).astype("<u2")
    if len(banks) > 10:
        raise ValueError("Guest page capacity exceeded")
    data = (
        np.array(idx, "<u2").tobytes()
        + meter.tobytes()
        + info.tobytes()
        + word(len(banks))
        + b"".join(word(len(b)) + b for b in chunks)
    )
    Path(f"p{j}").write_bytes(data)
    print(j, len(data), len(frames), flush=True)
