"""Resolve musical choices independently from workstation assignment."""

import hashlib
import json
import struct
import subprocess
import zipfile
from pathlib import Path

import numpy as np
from cues import timeline
from native import native, oracle
from score import NODES, PATCHES, RATE, SLOT, compile_part, notes, pitch_table, stems

PRESETS = (
    "radio",
    "companded",
    "sampler",
    "chiptune",
    "karaoke",
    "hybrid",
    "purist",
    "1987",
    "robot-choir",
    "maximum",
)
MODES = ("synth", "sampler", "pcm", "companded", "speaker", "speech")
HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(out, name, data):
    (out / name).write_text(json.dumps(data, indent=2, allow_nan=False))


def modes(parts, preset, layout, overrides=()):
    if preset is not None and preset not in PRESETS:
        raise ValueError("Unknown preset")
    changes = {}
    for assignment in overrides:
        name, sep, mode = assignment.rpartition("=")
        if not sep or name not in [p["stem"] for p in parts] or name in changes:
            raise ValueError("Expected unique STEM=MODE overrides")
        changes[name] = mode
    for p in parts:
        v = p["stem"] in ("Vocals", "Backing Vocals") and layout != "qsb"
        choice = {
            "radio": "pcm",
            "companded": "companded",
            "sampler": "sampler",
            "1987": "speaker",
            "karaoke": "companded" if v else "synth",
            "robot-choir": "speech" if v else "synth",
            "hybrid": "companded"
            if v
            else ("sampler" if p["patch"] in ("drums", "guitar") else "synth"),
            "maximum": "speech"
            if v
            else (
                "speaker"
                if p["patch"] == "bell"
                else ("sampler" if p["patch"] in ("guitar", "drums") else "synth")
            ),
        }.get(preset, "synth")
        p["mode"] = changes.get(p["stem"], choice if preset else p.get("mode", "synth"))
        if p["mode"] not in MODES:
            raise ValueError("Unsupported audio mode")
    if preset in ("karaoke", "robot-choir") and not any(
        p["mode"] != "synth" for p in parts
    ):
        raise ValueError("This preset needs vocal parts")


def route(parts, hardware):
    if isinstance(hardware, str) and hardware not in ("solo", "quartet", "spread"):
        hardware = json.loads(Path(hardware).read_text())
    if isinstance(hardware, str):
        parts = sorted(parts, key=lambda p: p["mode"] in ("speaker", "speech"))
        count = min(len(parts), {"solo": 1, "quartet": 4, "spread": 10}[hardware])
        hardware = [
            {"node": NODES[i], "parts": [p["stem"] for p in parts[i::count]]}
            for i in range(count)
        ]
    if not isinstance(hardware, list) or not 1 <= len(hardware) <= 10:
        raise ValueError("Expected 1-10 stations")
    nodes = set()
    used = []
    names = [p["stem"] for p in parts]
    for row in hardware:
        node = row["node"]
        if (
            type(node) != int
            or node in nodes
            or not 2 <= node <= 32
            or (not nodes and node != 24)
        ):
            raise ValueError("Use distinct nodes 2..32 with conductor 24 first")
        nodes.add(node)
        if not isinstance(row["parts"], list) or not row["parts"]:
            raise ValueError("Empty station")
        if set(row) - {"node", "model", "parts", "voices", "nodes", "voice"}:
            raise ValueError("Unknown station field")
        roles = {parts[names.index(s)]["mode"] for s in row["parts"]}
        model = "icon1" if roles & {"speaker", "speech"} else "icon2"
        if row.setdefault("model", model) != model or (
            model == "icon1"
            and (len(roles) > 1 or ("speech" in roles and len(row["parts"]) > 1))
        ):
            raise ValueError("Incompatible devices on one station")
        used += row["parts"]
    if sorted(used) != sorted(names) or len(set(names)) != len(names):
        raise ValueError("Assign each unique instrument exactly once")
    if any(r["model"] == "icon2" for r in hardware) and hardware[0]["model"] != "icon2":
        raise ValueError("A mixed ensemble needs an ICON2 conductor")
    expanded = []
    for row in hardware:
        if "voices" not in row:
            expanded.append(row)
            continue
        if (
            row["model"] != "icon1"
            or parts[names.index(row["parts"][0])]["mode"] != "speech"
            or row["nodes"][0] != row["node"]
            or len(row["voices"]) != len(row["nodes"])
        ):
            raise ValueError("Invalid voice group")
        for idx, (voice, node) in enumerate(zip(row["voices"], row["nodes"])):
            if type(node) != int or not 2 <= node <= 32 or (idx and node in nodes):
                raise ValueError("Duplicate choir node")
            nodes.add(node)
            expanded.append(
                {"model": "icon1", "node": node, "parts": row["parts"], "voice": voice}
            )
    if len(expanded) > 10:
        raise ValueError("Maximum 10 audio nodes")
    return sorted(expanded, key=lambda row: row["model"] == "icon1")


def audio(src, name, length, offset):
    def match(path):
        f = Path(path)
        return (
            not f.name.startswith("._")
            and f.suffix.lower() in (".mp3", ".wav", ".flac")
            and (f.stem == name or f.stem.endswith("(" + name + ")"))
        )

    if src.is_dir():
        files = [f for f in src.iterdir() if match(f) and f.is_file()]
        if len(files) != 1:
            raise ValueError(f"Expected one audio file for {name}")
        raw = files[0].read_bytes()
    else:
        with zipfile.ZipFile(src) as z:
            files = [f for f in z.infolist() if match(f.filename)]
            if len(files) != 1 or files[0].file_size > 256 * 1024**2:
                raise ValueError(f"Expected one bounded audio file for {name}")
            raw = z.read(files[0])
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "pipe",
            "-i",
            "pipe:0",
            "-ac",
            "1",
            "-ar",
            "6400",
            "-f",
            "f32le",
            "-",
        ],
        input=raw,
    )
    x = np.frombuffer(data, "<f4").astype(float)
    if abs(offset) > length or len(x) + offset < length - RATE:
        raise ValueError(f"Short audio or bad offset: {name}")
    x = np.pad(x[max(-offset, 0) :], (max(offset, 0), length))[:length]
    if not np.isfinite(x).all() or not x.std():
        raise ValueError("Invalid audio: " + name)
    return x / x.std(), sha(raw)


def sampler(events, x, budget):
    # Give every used key its own attack. Bound the whole table to one segment.
    keys = sorted({k for _, _, k, _ in events})
    width = min(4096, (56000 // len(keys)) // 16 * 16)
    # The guest allocates all attacks before mixing a tick. A lane stays
    # occupied through the tick containing its final sample, even for short gates.
    occupied = np.zeros((len(x) + SLOT - 1) // SLOT, dtype=int)
    for a, n, _, _ in events:
        occupied[a // SLOT : (a + min(n, width) + SLOT - 1) // SLOT] += 1
    if occupied.max() > 24:
        raise ValueError("Sampler exceeds 24 voices in one tick")
    waves = []
    for key in keys:
        attacks = [(a, v) for a, n, k, v in events if k == key]
        a = max(attacks, key=lambda e: e[1] * np.linalg.norm(x[e[0] : e[0] + 320]))[0]
        w = np.pad(x[a : a + width], (0, width))[:width]
        w -= w.mean()
        w[:16] *= np.linspace(0, 1, 16)
        w[-128:] *= np.linspace(1, 0, 128)
        waves.append(np.rint(115 * w / max(0.001, abs(w).max())).astype("i1"))
    gain = 1.0
    for attempt in range(8):
        y = np.zeros(len(x), dtype=np.int32)
        bank = bytearray()
        for a, n, k, v in events:
            j = keys.index(k)
            n = min(n, width)
            g = max(1, round(v * gain))
            y[a : a + n] += waves[j][:n].astype(np.int32) * g
            bank.extend(struct.pack("<HHHBB", a // 320, a % 320, n, j, g))
        peak = abs(y).max()
        if 0 < peak <= budget:
            break
        if not peak:
            raise ValueError("No sample energy at MIDI attacks")
        gain *= budget * 0.93 / peak
    else:
        raise ValueError("Sampler overload")
    return bytes(bank) + b"\xff" * 8, b"".join(w.tobytes() for w in waves), width, y


def render(out, i, parts, tracks, length, arrays):
    # A guest mixes independent MIDI voices and one stream per recording codec.
    stream_modes = sorted({p["mode"] for p in parts} & {"pcm", "companded"})
    live = [p for p in parts if p["mode"] not in stream_modes]
    slots = []
    total = np.zeros(length, dtype=np.int32)
    count = 0
    budget = 27000 // (len(live) + len(stream_modes))
    for mode in stream_modes:
        x = sum(
            arrays[p["stem"]] * p.get("weight", 1) for p in parts if p["mode"] == mode
        )
        if not abs(x).max():
            raise ValueError("Silent recording bus")
        x /= abs(x).max()
        if mode == "companded":
            x = np.sign(x) * np.sqrt(abs(x))
        codes = np.rint(x * 127).astype(int)
        lut = table(mode, budget)
        total += lut[codes + 128]
        name = f"a{i}{len(slots)}"
        (out / name).write_bytes((codes + 128).astype("u1").tobytes())
        slots.append({"mode": mode, "file": name, "budget": budget})
    for p in live:
        events = tracks[p["stem"]]
        if len(events) >= 5000:
            raise ValueError("Too many events")
        idx = len(slots)
        name = f"b{i}{idx}"
        if p["mode"] == "sampler":
            data, waves, width, y = sampler(events, arrays[p["stem"]], budget)
            (out / name).write_bytes(data)
            (out / f"w{i}{idx}").write_bytes(waves)
            slots.append(
                {"mode": "sampler", "file": name, "width": width, "waves": f"w{i}{idx}"}
            )
        else:
            compile_part(
                out, "tmp", dict(p, node=i), events, length // SLOT, False, limit=budget
            )
            (out / "ptmp").rename(out / name)
            y = np.fromfile(out / "oracletmp.pcm", "<i2")
            (out / "oracletmp.pcm").unlink()
            slots.append(
                {"mode": "synth", "file": name, "patch": PATCHES.index(p["patch"])}
            )
        total += y
        count += len(events)
    if not total.std() or abs(total).max() > 30000:
        raise ValueError("Guest mix overload or silence")
    (out / f"oracle{i}.pcm").write_bytes(total.astype("<i2").tobytes())
    resident = sum(
        (out / b[key]).stat().st_size
        for b in slots
        if b["mode"] in ("sampler", "synth")
        for key in ("file", "waves")
        if key in b
    )
    if resident > 640 * 1024:
        raise ValueError(
            "Station banks exceed 640 KiB. Distribute parts across more stations."
        )
    return slots, count, total


def table(mode, budget):
    x = (np.arange(256) - 128) / 127
    return np.rint(budget * (x * abs(x) if mode == "companded" else x)).astype(int)


def guest(out, stations):
    from native import edit

    config = ""

    def array(name, seq, kind="int"):
        return f"static {kind} {name}[]={{" + ",".join(map(str, seq)) + "};\n"

    sizes = [len(s["slots"]) for s in stations]
    config += f"#define CHANNELS {max(sizes)}\n"
    config += array("sizes", sizes) + array("base", np.cumsum([0] + sizes[:-1]))
    buses = [b for s in stations for b in s["slots"]]
    for field, arrayname, sz in [
        ("file", "files", "bytes"),
        ("waves", "samples", "wbytes"),
    ]:
        config += array(
            arrayname,
            ['"/suno/' + b[field] + '"' if field in b else "0" for b in buses],
            "char *",
        )
        config += array(
            sz,
            [
                str((out / b[field]).stat().st_size) + "U" if field in b else "0"
                for b in buses
            ],
            "unsigned",
        )
    config += array("voices", [b.get("patch", 0) for b in buses])
    config += array("widths", [b.get("width", 0) for b in buses])
    tables = []
    for j, b in enumerate(buses):
        if "budget" in b:
            key = "lut" + str(j)
            config += array(key, table(b["mode"], b["budget"])).replace(",", ",\n")
            tables.append(key)
        else:
            tables.append("0")
    config += array("tables", tables, "int *")
    s = (out / "play.c").read_text()
    s = edit(s, "canvas[32000]", "canvas[17000]")
    s = s.replace("One ICON2 per stem", "One DAC per station")
    template = (HERE / "mixer.c").read_text()
    start = template.index("static sampled")
    a, b = s.index("static struct event next"), s.index("static int bend")
    s = (
        s[:a]
        + config
        + template[:start]
        + "static int badscore;\nstatic U16 attacks;\n"
        + s[b:]
    )
    a, b = s.index("static patches"), s.index("static render_slot")
    import re

    engine = s[a:b].replace("memset(block,0,sizeof(block));", "")
    for src, dst in [
        ("next", "pending"),
        ("cycles", "wave"),
        ("lanes", "voices"),
        ("attacks", "hits"),
    ]:
        engine = re.sub(r"\b" + src + r"\b", "cur->" + dst, engine)
    engine = edit(engine, "bank[0]", "cur->score")
    s = s[:a] + engine + template[start:] + s[b:]
    s = edit(s, "if (t<TICKS) perform(t);", "if (t<TICKS) mix(t);")
    a, b = s.index(' sprintf(path,"/suno/p'), s.index(" if(!screen_open())")
    s = s[:a] + " err=prepare();if(err)return err;\n" + s[b:]
    s = edit(s, "for(i=0;i<8;++i) if(bank[i]) free_segment(bank[i]);", "cleanup();")
    (out / "play.c").write_text(s)


def build(m, source, out, preset, hardware, recordings, voice_dir, overrides=()):
    parts = m["parts"]
    layout = m.get("layout", "band")
    if not isinstance(m["title"], str) or not m["title"].strip():
        raise ValueError("Expected a title")
    if layout not in ("band", "pipe", "qsb"):
        raise ValueError("Unknown layout")
    if not all(isinstance(p.get("label", p["stem"]), str) for p in parts):
        raise ValueError("Invalid instrument label")
    if not 1 <= len(parts) <= 10:
        raise ValueError("Expected 1-10 parts")
    modes(parts, preset, layout, overrides)
    hw = route(parts, hardware or m.get("hardware", "spread"))
    inputs = stems(source)
    lead = m.get("lead_ms", 200)
    if type(lead) != int or not 0 <= lead <= 60000:
        raise ValueError("Invalid lead")
    tracks = {}
    for p in parts:
        name = p["stem"]
        tracks[name] = notes(inputs[name], PATCHES.index(p["patch"]), lead / 1000)
        p["midi_sha256"] = sha(inputs[name])
        if not 0.001 <= p.get("weight", 1) <= 1000:
            raise ValueError("Invalid weight")
        p.pop("node", None)
    end = max(a + n for e in tracks.values() for a, n, *_ in e)
    ticks = m.get("ticks", max(32, ((end + 1279) // 1280 + 1) * 4))
    if type(ticks) != int or ticks % 4 or not 32 <= ticks <= 32000 or ticks * 320 < end:
        raise ValueError("Invalid duration")
    length = ticks * SLOT
    chapters, _ = timeline(m, ticks)
    arrays = {}
    for p in parts:
        if p["mode"] in ("pcm", "companded", "sampler"):
            name = p["stem"]
            arrays[name], p["audio_sha256"] = audio(
                recordings or source,
                name,
                length,
                round(
                    p.get(
                        "audio_offset_ms",
                        m.get("audio_offset_ms", 47 if layout == "qsb" else 0),
                    )
                    * 6.4
                ),
            )
    (out / "pitch.h").write_text(pitch_table(False))
    oracle(out, ticks, False)
    players = []
    rows = []
    assets = []
    lookup = {p["stem"]: p for p in parts}
    legacy = [r for r in hw if r["model"] == "icon1"]
    for i, row in enumerate(r for r in hw if r["model"] == "icon2"):
        group = [lookup[n] for n in row["parts"]]

        slots, count, y = render(out, i, group, tracks, length, arrays)
        label = (
            group[0].get("label", group[0]["stem"])
            if len(group) == 1
            else f"MIX {len(group)} PARTS"
        )
        node = row["node"]
        players.append(
            dict(
                **row,
                slots=slots,
                events=count,
                label=label,
                patch="reed",
                stem=label,
                command=f"/suno/play /suno/r{i} {i}",
            )
        )
        assets.extend(b[key] for b in slots for key in ("file", "waves") if key in b)
        rms = np.sqrt(np.mean(y.astype(float).reshape(-1, 1280) ** 2, axis=1))
        weight = group[0].get("weight", 1) if len(group) == 1 else 1
        rows.append(
            {
                "node": node,
                "name": label,
                "events": count,
                "scale": float(np.percentile(rms[rms > 0], 86) / weight),
                "peak": int(abs(y).max()),
            }
        )
    native(
        out,
        players or [{"node": 24, "stem": "clock", "patch": "reed"}],
        ticks,
        False,
        chapters,
    )
    if players:
        guest(out, players)
    else:
        (out / "play.c").unlink()
    if legacy:
        from original import prepare

        assets.extend(prepare(out, players, legacy, lookup, tracks, ticks, voice_dir))
        rows.extend({"node": row["node"], "name": row["parts"][0]} for row in legacy)
    (out / "ref").unlink()
    save(out, "score.json", rows)
    save(
        out,
        "plan.json",
        {
            "version": 2,
            "title": m["title"],
            "layout": layout,
            "preset": "custom" if overrides else preset or "custom",
            "ticks": ticks,
            "lead_ms": lead,
            "rate": RATE,
            "chapters": chapters,
            "parts": parts,
            "players": players,
            "assets": assets,
        },
    )
    save(
        out, "hashes.json", {f.name: sha(f.read_bytes()) for f in sorted(out.iterdir())}
    )
    print(
        m["title"],
        preset,
        len(players),
        "stations",
        len(parts),
        "parts",
        ticks / 20,
        "seconds",
    )
