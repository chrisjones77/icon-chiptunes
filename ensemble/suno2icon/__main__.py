"""Turn a Suno MIDI export into a native ARCNET band."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from cues import cues, timeline
from native import native, oracle
from score import NODES, PATCHES, compile_part, notes, pitch_table, stems

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2))


def init(source, path, v2=False):
    files = stems(source)
    mapping = dict(
        zip(
            [
                "Vocals",
                "Backing Vocals",
                "Synth",
                "Keyboard",
                "Brass",
                "Bass",
                "Drums",
                "Percussion",
                "Guitar",
                "FX",
            ],
            PATCHES,
        )
    )
    mapping.update({"Woodwinds": "reed", "Strings": "choir", "Piano": "tine"})
    if len(files) > 10:
        raise ValueError("Select at most 10 MIDI files in a directory")
    parts = [
        {"stem": name, "patch": mapping.get(name, "pulse"), "node": node}
        for name, node in zip(sorted(files), NODES)
    ]
    if v2:
        for part in parts:
            del part["node"]
            part["mode"] = "synth"
    with path.open("x") as f:
        json.dump(
            {
                "version": 2 if v2 else 1,
                "title": source.stem,
                "source": os.path.relpath(source.resolve(), path.parent.resolve()),
                "lead_ms": 200,
                "parts": parts,
            },
            f,
            indent=2,
        )
    print(f"Wrote {path}. Review patch choices and order before building.")


def compile_show(manifest, source, out, opts):
    path = (
        HERE / (manifest + ".json") if manifest in ("pipe", "qsb") else Path(manifest)
    )
    m = json.loads(path.read_text())
    if m.get("version") not in (1, 2):
        raise ValueError("Unsupported manifest version")
    if m["version"] == 2 or opts.preset or opts.hardware or opts.mode:
        audio = opts.audio or (path.parent / m["audio"] if "audio" in m else None)
        voices = opts.voices or (path.parent / m["voices"] if "voices" in m else None)
        hardware = opts.hardware or m.get("hardware", "spread")
        if (
            not opts.hardware
            and isinstance(hardware, str)
            and hardware not in ("solo", "quartet", "spread")
        ):
            hardware = str(path.parent / hardware)
        from arrange import build

        return build(
            m,
            source or path.parent / m["source"],
            out,
            opts.preset or m.get("preset"),
            hardware,
            audio,
            voices,
            opts.mode,
        )
    layout = m.get("layout", "band")
    pipe = layout == "pipe"
    if (
        m["version"] != 1
        or layout not in ("pipe", "qsb", "band")
        or not isinstance(m["title"], str)
        or not m["title"].strip()
    ):
        raise ValueError("Invalid show version, layout or title")
    parts = m["parts"]
    if not isinstance(parts, list) or not 1 <= len(parts) <= 10:
        raise ValueError("Expected 1-10 instruments")
    if layout != "band":
        model = json.loads((HERE / (layout + ".json")).read_text())
        if (
            len(parts) != len(model["parts"])
            or m.get("ticks") != model["ticks"]
            or [p["node"] for p in parts] != [p["node"] for p in model["parts"]]
        ):
            raise ValueError("Fixed production layout. Use band for custom shows.")
    lead = m.get("lead_ms", 200)
    if type(lead) != int or not 0 <= lead <= 60000:
        raise ValueError("Invalid lead_ms")
    files = stems(source or path.parent / m["source"])
    nodes = set()
    tracks = []
    for p in parts:
        node = p["node"]
        if (
            type(node) != int
            or not 2 <= node <= 32
            or node in nodes
            or (not nodes and node != 24)
        ):
            raise ValueError("Unique ICON2 nodes 2..32 required, starting with 24")
        nodes.add(node)
        weight = p.get("weight", 1)
        if (
            not isinstance(weight, (float, int))
            or not math.isfinite(weight)
            or not 0.001 <= weight <= 1000
        ):
            raise ValueError("Invalid mix weight")
        if not isinstance(p.get("label", p["stem"]), str):
            raise TypeError("Invalid label")
        if p["stem"] not in files:
            raise ValueError(f"Missing MIDI: {p['stem']}")
        if p["patch"] not in PATCHES:
            raise ValueError(f"Unknown patch: {p['patch']}")
        tracks.append(notes(files[p["stem"]], PATCHES.index(p["patch"]), lead / 1000))
    end = max(a + n for track in tracks for a, n, *_ in track)
    ticks = m.get("ticks", max(32, ((end + 1279) // 1280 + 1) * 4))
    if type(ticks) != int or not 32 <= ticks <= 32000 or ticks % 4:
        raise ValueError("ticks must be a multiple of 4 from 32 to 32000")
    chapters, shots = timeline(m, ticks)
    (out / "pitch.h").write_text(pitch_table(pipe))
    oracle(out, ticks, pipe)
    meta = []
    levels = []
    hits = bytearray(ticks)
    plan = []
    for i, (p, events) in enumerate(zip(parts, tracks)):
        row, level = compile_part(out, i, p, events, ticks, pipe)
        if layout == "qsb" and not i:
            row["name"] = p.get("label", p["stem"])
        if pipe and i >= 2:
            for a, *_ in events:
                hits[a // 320] |= 1 << (i - 2)
        meta.append(row)
        levels.append(level)
        plan.append(
            dict(
                **{k: p[k] for k in ("node", "stem", "patch")},
                label=p.get("label", p["stem"]),
                midi_sha256=digest(files[p["stem"]]),
                bank=f"p{i}",
                command=f"/suno/play /suno/r{i} {i}",
                events=len(events),
            )
        )
    dump(out / "score.json", meta)
    cues(out, layout, ticks, chapters, shots, levels, hits)
    native(out, parts, ticks, pipe, chapters)
    (out / "ref").unlink()
    dump(
        out / "plan.json",
        {
            "title": m["title"],
            "layout": layout,
            "ticks": ticks,
            "rate": 6400,
            "lead_ms": lead,
            "chapters": chapters,
            "players": plan,
        },
    )
    dump(
        out / "hashes.json",
        {f.name: digest(f.read_bytes()) for f in sorted(out.iterdir())},
    )
    print(
        f"{m['title']} | {len(parts)} ICON2s | {ticks / 20:g}s | {sum(len(t) for t in tracks)} notes"
    )


def verify(out):
    hashes = json.loads((out / "hashes.json").read_text())
    for name, h in hashes.items():
        if Path(name).name != name or digest((out / name).read_bytes()) != h:
            raise ValueError(f"Changed file: {name}")
    plan = json.loads((out / "plan.json").read_text())
    if not 1 <= len(plan["players"]) <= 10:
        raise ValueError("Invalid player count")
    required = {
        "play.c",
        "graphics.h",
        "sync.h",
        "pitch.h",
        "font.h",
        "hw.a",
        "plan.json",
        "score.json",
        "cues.h",
    }
    if plan.get("version") == 2:
        required.remove("cues.h")
        required.update(plan["assets"])
        required.update(
            f"oracle{i}.pcm"
            for i, p in enumerate(plan["players"])
            if p["model"] == "icon2"
        )
        if any(p["model"] == "icon1" for p in plan["players"]):
            required.add("old.c")
        if plan["players"][0]["model"] == "icon1":
            required.remove("play.c")
    else:
        for i, _ in enumerate(plan["players"]):
            required.update([f"p{i}", f"oracle{i}.pcm"])
    if not required <= hashes.keys():
        raise ValueError("Incomplete build")
    print(f"Checked {len(hashes)} files")
    return plan


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(prog="suno2icon", description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    a = sub.add_parser("init", help="draft a manifest from a MIDI folder or ZIP")
    a.add_argument("source", type=Path)
    a.add_argument("manifest", type=Path)
    a.add_argument("--v2", action="store_true", help="draft a per-part mode manifest")
    a = sub.add_parser("build", help="compile pipe, qsb or a JSON show")
    a.add_argument("manifest")
    from arrange import PRESETS

    a.add_argument("--source", type=Path)
    a.add_argument("--preset", choices=PRESETS)
    a.add_argument(
        "--mode",
        action="append",
        default=[],
        metavar="STEM=MODE",
        help="override one part, repeat as needed",
    )
    a.add_argument("--hardware", help="solo, quartet, spread or station map JSON")
    a.add_argument("--audio", type=Path, help="recording directory or ZIP")
    a.add_argument("--voices", type=Path, help="prepared ICON speech banks")
    a.add_argument("-o", "--out", type=Path, required=True)
    for command, help_text in {
        "verify": "check generated files against the build hashes",
        "deploy": "compile in Quantum C and verify a fresh show disk",
        "capture": "boot the band, record the DACs and audit the concert",
        "audit": "recheck an existing capture and regenerate its mix",
    }.items():
        a = sub.add_parser(command, help=help_text)
        a.add_argument("out", type=Path)
        if command in ("capture", "audit"):
            a.add_argument("--take", type=Path, required=True)
        if command == "capture":
            for arg in ("rom", "image"):
                a.add_argument("--" + arg, type=Path, required=True)
        if command == "deploy":
            for arg in ("socket", "base", "image"):
                a.add_argument("--" + arg, type=Path, required=True)
    a = sub.add_parser(
        "compare", help="bundle audited mixes into an offline A/B player"
    )
    a.add_argument("recipe", type=Path)
    a.add_argument("-o", "--out", type=Path, required=True)
    args = p.parse_args()
    if args.action == "compare":
        from compare import package

        return package(args.recipe, args.out, verify)
    if args.action == "init":
        return init(args.source, args.manifest, args.v2)
    out = args.out.resolve()
    if args.action == "build":
        if args.out.is_symlink() or out.exists():
            raise ValueError(f"Use a fresh output directory: {out}")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp) / "show"
            stage.mkdir()
            compile_show(args.manifest, args.source, stage, args)
            verify(stage)
            stage.rename(out)
        print(out)
    else:
        plan = verify(out)
        if args.action == "capture":
            from capture import capture

            capture(out, plan, args.rom, args.image, args.take)
        if args.action == "audit":
            from capture import audit

            audit(out, plan, args.take)
        if args.action == "deploy":
            from deploy import deploy

            deploy(out, plan, args.socket, args.base, args.image)


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        EOFError,
        OSError,
        subprocess.CalledProcessError,
        zipfile.BadZipFile,
    ) as e:
        sys.exit(f"suno2icon: {e}")
