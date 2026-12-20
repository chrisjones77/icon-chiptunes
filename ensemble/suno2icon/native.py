"""Generate a Quantum C project using the existing ARCNET and display adapters."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

from score import PATCHES

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "synth"))
from player import player


def edit(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f"Native template drift: {old}")
    return text.replace(old, new)


def oracle(out, ticks, pipe):
    engine = (ROOT / "synth/engine.h").read_text()
    if not pipe:
        engine = edit(engine, "3071", "5000")
    (out / "engine.h").write_text(engine)
    (out / "ref.c").write_text(
        edit((ROOT / "synth/ref.c").read_text(), "3304", str(ticks))
    )
    subprocess.run(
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


def native(out, parts, ticks, pipe, chapters):
    subprocess.run(
        [sys.executable, "-B", ROOT / "ten/build.py", "--synth-headers", out],
        check=True,
    )
    shutil.copyfile(ROOT.parent / "icon/wrbg-pipe-release/qnx/font.h", out / "font.h")
    hw = edit(
        (out / "hw.a").read_text(),
        "        seg 3\n",
        (ROOT / "synth/phase.a").read_text() + "        seg 3\n",
    )
    (out / "hw.a").write_text(hw)
    sync = (out / "sync.h").read_text()
    n = len(parts)
    sync = edit(sync, "i<=9", f"i<={n - 1}", 4)
    sync = edit(sync, "m.role>9", f"m.role>{n - 1}")
    sync = edit(sync, "WRBGBAND", "SUNOBAND", 2).replace(
        "nine virtual", f"{n - 1} virtual"
    )
    (out / "sync.h").write_text(sync)
    s = player((ROOT / "ten/player.c").read_text())
    s = edit(s, "#define TICKS 3304", f"#define TICKS {ticks}")
    s = edit(s, "attacks*8", "attacks*8U")
    if not pipe:
        s = edit(s, "24576U", "40016U")
        s = edit(s, "attacks>=3071", "attacks>=5000")
    s = edit(s, "/pipe/p", "/suno/p")
    s = edit(s, "argv[2][0]>'9'", f"argv[2][0]>'{n - 1}' || argv[2][1]")
    # The synth patch is independent of the network role and bank index.
    start, end = s.index("/* All phase"), s.index("static render_slot")
    engine = re.sub(r"\bpart\b", "instrument", s[start:end])
    s = s[:start] + engine + s[end:]

    def array(name, values):
        return "static int " + name + "[]={" + ",".join(map(str, values)) + "};\n"

    def strings(name, values, width):
        labels = [re.sub("[^A-Z0-9 /.-]", " ", v.upper())[:width] for v in values]
        return (
            "static char *"
            + name
            + "[]={"
            + ",".join('"' + v + '"' for v in labels)
            + "};\n"
        )

    config = array("ids", [p["node"] for p in parts]) + array(
        "patch", [PATCHES.index(p["patch"]) for p in parts]
    )
    config += strings("roles", [p.get("label", p["stem"]) for p in parts], 13)
    config += array("marker", [t for t, _ in chapters] + [ticks]) + strings(
        "scene", [name for _, name in chapters], 24
    )
    s = (
        s[: s.index("static int ids")]
        + config
        + "static int instrument,chapter;\n"
        + s[s.index("static struct { int state") :]
    )
    s = edit(
        s, "part=argv[2][0]-'0';", "part=argv[2][0]-'0';\n instrument=patch[part];"
    )
    s = edit(
        s,
        "static scope()",
        """static caption()
{
 box(0,199,320,41,1);
 label(12,211,scene[chapter],3,2);
 rows(199,41);
}
static scope()""",
    )
    s = edit(s, " panel();", " panel();\n caption();")
    s = edit(
        s,
        "  if(draw!=position/2)",
        """  if(position>=marker[chapter+1]) {
   while(position>=marker[chapter+1]) ++chapter;
   caption();
  }
  if(draw!=position/2)""",
    )
    (out / "play.c").write_text(s)
