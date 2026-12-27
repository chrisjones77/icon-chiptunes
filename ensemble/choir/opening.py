"""Verify a single sampling phase for the mixed marquee, then cut the prologue."""

import subprocess as sp
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
out = root / "build/encore"
# Recorder order is 27 ICON2s, LEXICON, then the four original workstations.
slots = [
    8,
    16,
    9,
    17,
    13,
    21,
    14,
    22,
    15,
    23,
    10,
    11,
    25,
    26,
    27,
    28,
    29,
    0,
    1,
    5,
    6,
    7,
    2,
    4,
    24,
    30,
    31,
    3,
    12,
    18,
    19,
    20,
]


def marquee():
    sp.run(
        [
            "cc",
            "-DMIXED",
            "-std=gnu89",
            "-Wno-return-type",
            "-Wno-deprecated-non-prototype",
            "-I",
            root.parent / "icon/wrbg-pipe-release/qnx",
            root / "five/check.c",
            "-o",
            out / "check-art",
        ],
        check=True,
    )
    art = np.frombuffer(sp.check_output([out / "check-art"]), "u1").reshape(
        60, 32, 60, 80
    )
    pal = np.array(
        [
            0x2100,
            0x5320,
            0x8530,
            0xCB70,
            0xFED0,
            0xFFFF,
            0xAD20,
            0x9F60,
            0x3590,
            0x36F0,
            0x4AF0,
            0x7EF0,
            0xC5F0,
            0xF790,
            0xF640,
            0x4210,
        ]
    )
    expected = np.stack([(pal >> s & 15) * 17 for s in (4, 8, 12)], axis=1).astype(
        "u1"
    )[art]
    inks = np.array([0, 0, 1, 1, 3, 3, 1, 1, 2, 2, 2, 2, 1, 1, 2, 0])
    low = [3, 12, 18, 19, 20]
    expected[:, low] = np.array(
        [[0, 0, 0], [0, 255, 255], [255, 255, 0], [255, 255, 255]]
    )[inks[art[:, low]]]
    data = np.memmap(out / "title.rgb", mode="r", dtype="u1").reshape(
        260, 32, 60, 80, 3
    )
    clock = np.loadtxt(out / "title.clock")
    assert clock.shape == (260, 3) and np.allclose(
        clock[:, 1], np.arange(1, 261) * 0.05, atol=0.001
    )
    for offset in range(5):
        actual = data[offset : offset + 240 : 4][:, np.argsort(slots)]
        diff = np.count_nonzero(actual != expected, axis=(2, 3, 4))
        print(
            "phase",
            offset,
            "exact",
            int((diff == 0).sum()),
            "of 1920",
            "differing cells",
            np.flatnonzero(diff.sum(axis=0)),
        )
        if not diff.any():
            break
    assert not diff.any()
    assert all(np.any(np.diff(actual[:, n], axis=0)) for n in range(32))
    return (
        actual.reshape(60, 4, 8, 60, 80, 3)
        .transpose(0, 1, 3, 2, 4, 5)
        .reshape(60, 240, 640, 3)
    )


@lru_cache(None)
def tile(phase, slot):
    is_cmd = phase in ("launch", "concert")
    im = Image.frombytes(
        "RGBA",
        (640, 10 if is_cmd else 240),
        (out / f"{phase}-{slot}.rgba").read_bytes(),
    ).convert("RGB")
    if is_cmd:
        # Never include screen history in the shell shots.
        bg = im.getpixel((636, 0))
        col = np.flatnonzero(np.any(np.asarray(im) != bg, axis=(0, 2)))
        assert len(col) > 0, (phase, slot)
        width = min(640, max(144 if phase == "launch" else 228, int(col[-1]) + 6))
        page = Image.new("RGB", (320, 240), bg)
        h = round(6080 / width)
        page.paste(im.crop((0, 0, width, 10)).resize((304, h), 0), (8, (240 - h) // 2))
        return page
    if phase == "boot" and slot in slots[:27]:
        im = im.crop((160, 60, 480, 180))
    return im.resize((320, 240), 0)


def still(f):
    board = Image.new("RGB", (2560, 960))
    for k, slot in enumerate(slots):
        if f >= 120:
            phase = "concert"
        elif f >= 44 + k // 4:
            phase = "launch"
        elif k == 27 or f >= 18 + k // 2:
            phase = "login"
        elif f >= 1 + k // 2:
            phase = "boot"
        else:
            continue
        board.paste(tile(phase, slot), (slot % 8 * 320, slot // 8 * 240))
    return board


title = marquee()
for i in (6, 31, 49):
    Image.fromarray(title[i]).save(out / f"art{i}.png")
for i in (17, 35, 59, 122):
    still(i).resize((1280, 480)).save(out / f"boot{i}.png")
if "--render" in sys.argv:
    # Match the concert's encoder settings. Copy the concert packets unchanged.
    with sp.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "2560x960",
            "-r",
            "5",
            "-i",
            "-",
            "-an",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "13",
            "-g",
            "10",
            out / "opening.mp4",
        ],
        stdin=sp.PIPE,
    ) as enc:
        for i in range(130):
            frame = (
                Image.fromarray(title[i - 60]).resize((2560, 960), 0)
                if 60 <= i < 120
                else still(i)
            )
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        assert enc.wait() == 0
    (out / "edit.txt").write_text("file 'opening.mp4'\nfile '../choir/concert.mp4'\n")
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            out / "edit.txt",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            out / "concert.mp4",
        ],
        check=True,
    )
