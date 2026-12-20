"""Compare every captured display against the portable drawing code."""

import json, re, subprocess as sp
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
b = root / "build/qsb"
(b / "design.c").write_text(
    (root / "five/check.c").read_text().replace("f<60", "f<1083")
)
sp.run(
    [
        "cc",
        "-std=gnu89",
        "-Wno-return-type",
        "-Wno-deprecated-non-prototype",
        "-I",
        root.parent / "icon/wrbg-pipe-release/qnx",
        b / "design.c",
        "-o",
        b / "design",
    ],
    check=True,
)
pal = np.array(
    [
        int(k, 16)
        for k in re.findall(
            "0x(....)",
            (b / "blue.c").read_text().split("movie_palette[]={")[1].split("}")[0],
        )
    ]
)
lut = np.stack([(pal >> s & 15) * 17 for s in (4, 8, 12)], axis=1).astype("u1")
inks = np.array([0, 0, 1, 1, 3, 3, 1, 1, 0, 1, 2, 2, 1, 1, 2, 0])
lex = np.array([[0, 0, 0], [0, 255, 255], [255, 255, 0], [255, 255, 255]], dtype="u1")[
    inks
]
start = int(json.loads((b / "audit.json").read_text())["first"][0] / 2e5)
wall = np.memmap(b / "wall.rgb", "u1", "r", shape=(1100, 4, 60, 8, 80, 3))
art = np.frombuffer(sp.check_output([b / "design"]), "u1").reshape(-1, 32, 60, 80)
counts = []
for i in range(32):
    y = wall[start : start + 1083, i // 8, :, i % 8]
    x = (lex if i == 31 else lut)[art[:, i]]
    d = np.stack(
        [
            np.count_nonzero(
                x[np.clip(np.arange(len(y)) + j, 0, 1082)] != y, axis=(1, 2, 3)
            )
            for j in (-1, 0, 1)
        ]
    )
    counts.append([int((d[1] == 0).sum()), int((d.min(0) == 0).sum()), int(d[1].max())])
print("Exact / within one frame / maximum different channel values per tile")
print(np.array(counts))
print("All cells", np.sum(counts, axis=0)[:2], "of", 1083 * 32)
(b / "pictures.json").write_text(json.dumps(counts))
# Measured production baseline is 99.1% exact, with the slowest tile
# matching 94% of frames within one flip. Reject stalls and global drift.
if (
    sum(row[0] for row in counts) < 0.98 * 1083 * 32
    or min(row[1] for row in counts) < 0.90 * 1083
):
    raise ValueError("Wall timing outside QSB capture tolerance")
