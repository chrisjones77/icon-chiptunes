"""Original ICON speaker and prepared TI external-speech banks."""

import struct
from pathlib import Path

from native import ROOT, edit


def score(group, tracks, ticks):
    # Alternate active instruments, keeping the strongest note in each lane.
    frames = [{} for _ in range(ticks)]
    for j, p in enumerate(group):
        for a, n, key, v in tracks[p["stem"]]:
            for t in range(a // 320, (a + n + 319) // 320):
                frames[t][j] = max(frames[t].get(j, (0, 0)), (v, key))
    result = bytearray()
    for i, active in enumerate(frames):
        key = list(active.values())[i % len(active)][1] if active else 0
        if active:
            while key < 28:
                key += 12
            while key > 96:
                key -= 12
        result.append(key)
    return bytes(result)


def prepare(out, players, legacy, lookup, tracks, ticks, voice_dir):
    first = len(players)
    assets = []
    for row in legacy:
        group = [lookup[n] for n in row["parts"]]
        p = group[0]
        mode = p["mode"]
        i = len(players)
        name = f"o{i}"
        if mode == "speech":
            if not voice_dir:
                raise ValueError(
                    "Speech requires --voices containing prepared vN banks"
                )
            voice = row.get(
                "voice", p.get("voice", 1 if p["stem"] == "Backing Vocals" else 0)
            )
            if type(voice) != int or voice not in range(10):
                raise ValueError("Invalid speech bank index")
            raw = (voice_dir / f"v{voice}").read_bytes()
            words = struct.unpack_from("<H", raw)[0] if len(raw) >= 2 else 0
            data = raw[2 + 14 * words :]
            if not 1 <= words <= 600 or not 16 <= len(data) < 31000:
                raise ValueError("Invalid prepared LPC file")
        else:
            data = score(group, tracks, ticks)
        (out / name).write_bytes(data)
        assets.append(name)
        players.append(
            dict(**row, mode=mode, bytes=len(data), command=f"/suno/old /suno/r{i} {i}")
        )

    def arr(name, values):
        return "static int " + name + "[]={" + ",".join(map(str, values)) + "};\n"

    s = f"#include <stdio.h>\n#define TICKS {ticks}\n#define COUNT {len(players)}\n#define FIRST {first}\n"
    s += (
        arr("ids", [p["node"] for p in players])
        + arr("talk", [int(p.get("mode") == "speech") for p in players])
        + arr("lengths", [p.get("bytes", 0) for p in players])
    )
    s += arr("hz", [0] + [round(440 * 2 ** ((k - 69) / 12)) for k in range(1, 128)])
    drv = (ROOT.parent / "icon/wrbg-pipe/qnx/audio.c").read_text()
    s += drv[drv.index("static unsigned saved_vector") : drv.index("static load_exact")]
    s += Path(__file__).with_name("original.c").read_text()
    (out / "old.c").write_text(s)
    if first:
        # Register before the key cue so loading peers can block in send.
        attach = 'if (!name_attach("SUNOBAND",24)) return 11;'
        sync = edit((out / "sync.h").read_text(), attach, "")
        play = out / "play.c"
        play.write_text(
            edit(play.read_text(), " panel();", " if(!part){" + attach + "}\n panel();")
        )
        sync = sync.replace("i<=" + str(first - 1) + ";", f"i<={len(players) - 1};", 2)
        sync = edit(sync, "m.role>" + str(first - 1), "m.role>" + str(len(players) - 1))
        boundary = " } else {\n  for (i=0;i<2400"
        # Release external speech slightly before the DAC to prime the chip.
        release = "  a=get_ticks();\n"
        for delay in (320, 192):
            roles = [
                k
                for k in range(first, len(players))
                if (players[k]["mode"] == "speech") == (delay == 320)
            ]
            if roles:
                release += f"  while(count_samples()<TARGET-{delay})if((unsigned)(get_ticks()-a)>100)return 27;\n"
                for k in roles:
                    release += f"  m.role={k};reply(peer[{k}],&m,sizeof(m));\n"
        (out / "sync.h").write_text(edit(sync, boundary, release + boundary))
    return assets
