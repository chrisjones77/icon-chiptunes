"""Compile the original C scene geometry to dirty rectangles for each guest page."""

from pathlib import Path
import numpy as np, subprocess as sp, struct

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
x = np.frombuffer(sp.check_output([b / "design"]), "u1").reshape(-1, 32, 60, 80)
inks = np.array([0, 0, 1, 1, 3, 3, 1, 1, 0, 1, 2, 2, 1, 1, 2, 0])
sizes = []
for j in range(32):
    page = bytearray()
    gap = 1 if j == 31 else 2
    pages = []
    for i, q in enumerate(x[:, j]):
        a = np.where(q == x[i - gap, j], 255, q) if i >= gap else q
        a1 = np.concatenate((a, np.full((60, 1), 255, dtype="u1")), axis=1)
        yy, xx = np.nonzero((a != 255) & (a != np.roll(a1, 1, 1)[:, :80]))
        _, ends = np.nonzero((a != 255) & (a != a1[:, 1:]))
        r = {}
        for row, l, h in zip(yy.tolist(), xx.tolist(), ends.tolist()):
            c = int(a[row, l])
            key = (l, h, c)
            if key in r and r[key][-1][1] + r[key][-1][3] == row:
                r[key][-1][3] += 1
            else:
                r.setdefault(key, []).append([l, row, h - l + 1, 1, c])
        rects = [v for lines in r.values() for v in lines]
        assert len(rects) < 256
        if len(page) + 2 + len(rects) * 6 > 58000:
            pages.append(page + b"\xff\xff")
            page = bytearray()
        page.extend(struct.pack("<H", len(rects)))
        for u, y, w, h, c in rects:
            if j == 31:
                page.extend(
                    struct.pack("<HBBH", y * 320 + u, w, h * 2, inks[c] * 0x5555)
                )
            else:
                page.extend(struct.pack("<HBBH", y * 640 + u * 2, w, h * 4, c * 4369))
    pages.append(page)
    assert len(pages) <= 4
    for k, p in enumerate(pages):
        (b / f"d{j}x{k}").write_bytes(p)
    sizes.append([len(p) for p in pages] + [0] * (4 - len(pages)))
(b / "sizes.h").write_text(
    "static unsigned sizes[32][4]={\n"
    + ",\n".join("{" + ",".join(str(v) + "U" for v in row) + "}" for row in sizes)
    + "};\n"
)


# Decode every bank before installing it on the runtime disk.
ims = x
for n in range(32):
    frames = np.zeros((2, 60, 80), "u1")
    count = 0
    for path in sorted(b.glob(f"d{n}x?")):
        data = path.read_bytes()
        idx = 0
        while idx < len(data):
            k = struct.unpack_from("<H", data, idx)[0]
            idx += 2
            if k == 65535:
                break
            q = frames[count % 2 if n < 31 else 0]
            for off, w, h, c in struct.iter_unpack("<HBBH", data[idx : idx + 6 * k]):
                if n == 31:
                    y, x = divmod(off, 320)
                    h //= 2
                    c //= 0x5555
                else:
                    y, x = divmod(off // 2, 320)
                    h //= 4
                    c //= 4369
                assert x + w <= 80 and y + h <= 60
                q[y : y + h, x : x + w] = c
            idx += 6 * k
            ref = ims[count, n]
            assert np.array_equal(q, ref if n < 31 else inks[ref]), (count, n)
            count += 1
        assert idx == len(data)
    assert count == 1083
print("All 34656 guest command lists replay exactly")
