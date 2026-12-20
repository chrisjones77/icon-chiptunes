"""Use the ensemble DDS and nine-party QNX count-in, with the existing marquee blitters."""

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "build/qsb"
sys.path.insert(0, str(root / "synth"))
from player import player

s = player((root / "ten/player.c").read_text())
m = (root / "five/marq.c").read_text()
pre = m[: m.index("main(")]
pre = pre.replace(
    "0x2100,0x5320,0x8530,0xCB70,0xFED0,0xFFFF,0xAD20,0x9F60,0x3590,0x36F0,0x4AF0,0x7EF0,0xC5F0,0xF790,0xF640,0x4210",
    "0x2100,0x5210,0x9310,0xD630,0xFB50,0xFFF0,0xFEA0,0xCA30,0x2360,0x26B0,0x2AF0,0x9EF0,0x85B0,0x57F0,0x34D0,0x4130",
)
pre = pre[: pre.index("static int inks")] + pre[pre.index("static setup") :]
s = (
    s[s.index('#include "pitch.h"') : s.index("#define DISPLAY")]
    + s[s.index("static int part") : s.index("static unsigned screen_seg")]
    + s[s.index("static struct") : s.index('#include "graphics.h"')]
    + s[s.index("/* All phase") : s.index("static panel()")]
)
s = s.replace("3304", "4332").replace("3071", "5000").replace("attacks*8", "attacks*8U")
s = pre + s + (root / "qsb/show.c").read_text()
(out / "blue.c").write_text(s)
sync = (
    (root / "build/synth/headers/sync.h")
    .read_text()
    .replace("i<=9", "i<=8")
    .replace("m.role>9", "m.role>8")
    .replace("WRBGBAND", "QSBBAND")
)
(out / "sync.h").write_text(sync)
(out / "art.h").write_text(
    (root / "five/art.h").read_text().split("static beaver")[0]
    + (root / "qsb/stage.h").read_text()
)
headers = root / "build/synth/headers"
video = (headers / "graphics.h").read_text()
(out / "display.h").write_text(video[video.index("static screen_open") :])
hw = (
    (headers / "hw.a")
    .read_text()
    .replace(
        "        seg 3\n", (root / "synth/phase.a").read_text() + "        seg 3\n"
    )
)
(out / "hw.a").write_text(
    hw[: hw.rindex("        end")]
    + (root / "native/paint.a").read_text()
    + (root / "qsb/blit.a").read_text()
    + "        end\n"
)
