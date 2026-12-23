from bank import c, lib, np, Path, sp
import sys, json, hashlib

d = Path(sys.argv[1])
src = Path(sys.argv[2])
dest = d / "audit.json"
starts = json.loads((d / "starts.json").read_text())
start = round((starts[0] / 1e6 - 0.05) * 10)
assert max(starts) - min(starts) < 2000
wall = np.memmap(d / "wall.rgb", "u1", "r", shape=(1540, 720, 1280, 3))
cli = Path(__file__).resolve().parents[3] / "icon-emu/target/release/icon-cli"


def get(name):
    path = d / name
    sp.check_call(
        [cli, "disk", d / "results.img", "get", "/suno/" + name, path],
        stdout=sp.DEVNULL,
    )
    return path.read_bytes()


report = []
for j, node in enumerate([24, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27]):
    r = get("r" + str(j)).decode().strip()
    print(r, flush=True)
    assert r.startswith(
        f"NODE {node} ticks=3000 probes={44 if j == 0 else 4} "
    ) and r.endswith("miss=0 error=0")
    b = get("p" + str(j))
    assert (src / f"p{j}").read_bytes() == b
    idx = np.frombuffer(b, "<u2", 1500)
    pages, off, size = np.frombuffer(b, "<u2", 960, 6000).reshape(3, 320)
    at = 7922
    chunks = []
    while at < len(b):
        m = int.from_bytes(b[at : at + 2], "little")
        chunks.append(b[at + 2 : at + 2 + m])
        at += m + 2
    assert at == len(b)

    # Independent LZ4 decode and ICON2 DAC expansion. Ignore bottom VU strip.
    def hashpic(a):
        return hashlib.sha256((a[:118] >> 4).tobytes()).digest()

    lookup = {}
    for i in set(idx):
        pack = chunks[3 + pages[i]][off[i] :][: size[i]]
        raw = c.create_string_buffer(9632)
        assert lib.LZ4_decompress_safe(pack, raw, len(pack), 9632) == 9632
        pal = np.frombuffer(raw, "<u2", 16)
        rgb = ((pal[:, None] >> np.array([4, 8, 12])) & 15).astype("u1") * 17
        inds = np.frombuffer(raw, "u1", 9600, 32).reshape(120, 80)
        pix = rgb[np.stack([inds % 16, inds // 16], axis=-1).reshape(120, 160)]
        lookup[i] = hashpic(pix)
    expected = [lookup[i] for i in idx]
    crop = wall[
        start : start + 1500,
        (j // 4) * 240 : (j // 4 + 1) * 240 : 2,
        (j % 4) * 320 : (j % 4 + 1) * 320 : 2,
    ]
    obs = [hashpic(v) for v in crop]
    matches = [
        sum(x == y for x, y in zip(expected[: -lag or None], obs[lag:]))
        for lag in range(5)
    ]
    unknown = len(set(obs) - set(expected))
    flips = sum(a != b for a, b in zip(expected, expected[1:])) + 1
    print(j, matches, unknown, flips, flush=True)
    assert unknown == 0 and max(matches[:2]) >= 1499
    report.append(
        dict(
            cell=j + 1,
            node=node,
            receipt=r,
            expected_changes=flips,
            frame_matches=matches,
            unknown=unknown,
            bank_sha256=hashlib.sha256(b).hexdigest(),
        )
    )
dest.write_text(
    json.dumps(
        dict(
            start_us=starts,
            spread_us=int(np.ptp(starts)),
            first_frame=start,
            cells=report,
        ),
        indent=2,
    )
)
