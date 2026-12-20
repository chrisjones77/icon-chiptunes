"""Export the original show-specific cue ABIs and a portable score timeline."""

import json
from pathlib import Path


def timeline(m, ticks):
    layout = m.get("layout", "band")
    shots = None
    if layout == "qsb":
        shots = json.loads(
            (Path(__file__).resolve().parents[1] / "qsb/shots.json").read_text()
        )
        chapters = [(round(float(a) * 5) * 4, name) for a, _, name in shots]
    else:
        chapters = m.get("chapters", [[0, m["title"]]])
    if not 1 <= len(chapters) <= 128 or chapters[0][0] != 0:
        raise ValueError("Need 1-128 chapters starting at tick zero")
    prev = -1
    for t, name in chapters:
        if (
            type(t) != int
            or not prev < t < ticks
            or not isinstance(name, str)
            or not name.strip()
        ):
            raise ValueError("Invalid chapter")
        prev = t
    return chapters, shots


def cues(out, layout, ticks, chapters, shots, levels, hits):
    if shots:
        (out / "cuts.json").write_text(json.dumps(shots, indent=2))
    elif layout == "pipe":
        (out / "chapters.json").write_text(
            json.dumps([{"tick": t, "name": n} for t, n in chapters], indent=2)
        )
    with (out / "cues.h").open("w") as f:

        def line(s):
            print(s, file=f)

        def values(seq):
            return ",".join(map(str, seq))

        def array(key, seq, size=""):
            line(f"static unsigned char {key}[{size}]={{")
            for j in range(0, len(seq), 24):
                line(values(seq[j : j + 24]) + ",")
            line("};")

        if layout == "pipe":
            line("#define GROOVE 1")
            line(
                "static int cuts[]={"
                + values([t for t, _ in chapters] + [ticks])
                + "};"
            )
            for key, seq in [
                ("hits", hits),
                ("sing", levels[0] + 16 * levels[5]),
                ("band", levels[6] + 16 * levels[4]),
                ("harmony", levels[1]),
            ]:
                array(key, seq, len(seq))
        else:
            if shots:
                for k, name in enumerate(dict.fromkeys(s[2] for s in shots)):
                    line(f"#define {name.upper()} {k}")
                line(
                    "static int cuts[]={"
                    + values([t // 4 for t, _ in chapters] + [ticks // 4])
                    + "};"
                )
                line(
                    "static int scene[]={"
                    + values(n.upper() for _, n in chapters)
                    + "};"
                )
            for i in range(0, len(levels), 2):
                array(
                    "bars" + str(i // 2),
                    levels[i] + (16 * levels[i + 1] if i + 1 < len(levels) else 0),
                )
