from pathlib import Path
import io, zipfile, re, sys, json, struct, subprocess as sp
from collections import defaultdict, deque
import numpy as np, mido

root = Path(__file__).resolve().parents[1]
out = root / "build/qsb"
out.mkdir(exist_ok=True, parents=True)
source = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else root.parent / "icon/wrbg-qsb-suno/assets"
)


def midi_bytes(name):
    if source.is_dir():
        return (source / (name + ".mid")).read_bytes()
    with zipfile.ZipFile(source) as archive:
        matches = [
            k
            for k in archive.namelist()
            if k.endswith("(" + name + ").mid") or Path(k).name == name + ".mid"
        ]
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one {name} MIDI file")
        return archive.read(matches[0])


if len(sys.argv) > 2:
    story = re.sub("<[^>]+>", " ", Path(sys.argv[2]).read_text())
    shots = re.findall(r"([\d.]+)–([\d.]+)\s+(\w+)", story)
else:
    shots = json.loads(Path(__file__).with_name("shots.json").read_text())
assert len(shots) == 57
(out / "cuts.json").write_text(json.dumps(shots, indent=2))
names = [
    "Vocals",
    "Woodwinds",
    "Synth",
    "Keyboard",
    "FX",
    "Bass",
    "Drums",
    "Percussion",
    "Guitar",
]
freq = [round(65536 * 440 * 2 ** ((k - 69) / 12) / 6400) for k in range(128)]
for k in range(128):
    while freq[k] >= 32000:
        freq[k] //= 2
(out / "pitch.h").write_text(
    "static unsigned pitch[]={\n"
    + ",\n".join(",".join(map(str, freq[i : i + 12])) for i in range(0, 128, 12))
    + "};\n"
)
(out / "engine.h").write_text(
    (root / "synth/engine.h").read_text().replace("3071", "5000")
)
(out / "ref.c").write_text((root / "synth/ref.c").read_text().replace("3304", "4332"))
sp.run(
    [
        "cc",
        "-std=gnu89",
        "-O2",
        "-Wno-return-type",
        "-Wno-deprecated-non-prototype",
        out / "ref.c",
        "-o",
        out / "ref",
    ],
    check=True,
)
meta = []
levels = []
for i, name in enumerate(names):
    notes = []
    at = 0
    held = defaultdict(deque)
    for e in mido.MidiFile(file=io.BytesIO(midi_bytes(name))):
        at += e.time
        if e.type not in ("note_on", "note_off"):
            continue
        q = held[e.channel, e.note]
        if e.type == "note_on" and e.velocity:
            q.append((at, e.velocity))
        elif q:
            t, v = q.popleft()
            a = round((t + 0.327) * 6400)
            n = 1120 if i in (6, 7) else max(100, round((at - t) * 6400))
            assert a < 4332 * 320 and n < 32768, (i, n)
            notes.append((a, n, e.note, v))
    assert not any(held.values()) and 0 < len(notes) < 5000
    scale = 1.0
    for _ in range(5):
        data = (
            b"".join(
                struct.pack(
                    "<HHHBB",
                    a // 320,
                    a % 320,
                    n,
                    key,
                    min(127, max(1, round(v * scale))),
                )
                for a, n, key, v in sorted(notes)
            )
            + b"\xff" * 8
        )
        result = sp.run(
            [out / "ref", str(i)], input=data, capture_output=True, check=True
        )
        peak, count = map(int, result.stderr.split())
        assert count == len(notes)
        if peak < 27500:
            break
        scale *= 25000 / peak
    assert 0 < peak < 27500
    (out / f"p{i}").write_bytes(data.ljust(40016, b"\0"))
    x = np.frombuffer(result.stdout, "<i2").astype(float)
    (out / f"oracle{i}.pcm").write_bytes(result.stdout)
    rms = np.sqrt(np.mean(x.reshape(-1, 1280) ** 2, axis=1))
    # Short fills can occupy fewer than ten frames.
    reference = np.sort(rms)[-10] or rms.max()
    if reference <= 0:
        raise ValueError(f"Silent MIDI part: {name}")
    levels.append(np.minimum(15, np.rint(15 * (rms / reference) ** 0.7)).astype(int))
    ref = np.percentile(rms[rms > 5], 86) if np.any(rms > 5) else reference
    weight = [1, 0.74, 0.87, 0.83, 0.47, 1.04, 1.1, 0.69, 0.82][i]
    meta.append(
        dict(
            name="Chip lead" if not i else name,
            node=24 if not i else 15 + i,
            events=count,
            scale=float(ref / weight),
            peak=peak,
        )
    )
    print(name, count, peak, round(ref))
(out / "score.json").write_text(json.dumps(meta, indent=2))
scenes = list(dict.fromkeys(s[2] for s in shots))
with (out / "cues.h").open("w") as f:
    for k, name in enumerate(scenes):
        print("#define", name.upper(), k, file=f)
    print(
        "static int cuts[]={"
        + ",".join(str(round(float(s[0]) * 5)) for s in shots)
        + ",1083};",
        file=f,
    )
    print("static int scene[]={" + ",".join(s[2].upper() for s in shots) + "};", file=f)
    for i in range(0, 9, 2):
        seq = levels[i] + (16 * levels[i + 1] if i < 8 else 0)
        print("static unsigned char bars" + str(i // 2) + "[]={", file=f)
        for j in range(0, len(seq), 24):
            print(",".join(map(str, seq[j : j + 24])) + ",", file=f)
        print("};", file=f)
