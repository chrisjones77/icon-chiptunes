"""Compile the mixed-generation conductor and speech player on a disposable guest."""

import subprocess as sp
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "build/choir"
b = root / "build/synth"
tools = root.parents[1] / "icon-emu/target/release"


def ci(*args):
    return sp.check_output(
        [tools / "icon-ci", "--socket", sys.argv[1], *args], text=True
    )


def run(cmd):
    s = ci("run", "--timeout", "420", cmd)
    print(s.strip(), flush=True)
    return s


s = (b / "sync.h").read_text()
# The first 11 peers do the existing probe/commit cycle. Hold the other
# four QNX sends until the TI startup interval before the DMA epoch.
s = s.replace("count_in();\n  for (i=1;i<=15", "count_in();\n  for (i=1;i<=11")
s = s.replace("return 15;\n  for (i=1;i<=15", "return 15;\n  for (i=1;i<=11")
s = s.replace(
    " } else {\n  for (i=0;i<2400",
    """  a=get_ticks();
  while(count_samples()<TARGET-320)if((unsigned)(get_ticks()-a)>100)return 27;
  for(i=12;i<=15;++i) {
   m.role=i;
   reply(peer[i],&m,sizeof(m));
  }
 } else {
  for (i=0;i<2400""",
)
assert s.count("i<=11") == 2 and "TARGET-320" in s
(out / "sync.h").write_text(s)
p = (
    (b / "player.c")
    .read_text()
    .replace("LEAD DDS", "CONDUCT")
    .replace("CHOIR DDS", "TRIO CUE")
)
# Keep silent DMA clocks and publish the speech envelopes on the two cue stations.
p = p.replace(
    "offset=(t%RING)", "if(part<2)memset(block,0,sizeof(block));\n offset=(t%RING)"
)
p = p.replace(
    "static int level,head;",
    "static unsigned char cues[2][826];\nstatic int level,head;",
)
p = p.replace("h/=192;", "if(part<2)h=cues[part][position/4];else h/=192;")
p = p.replace(
    "patches();",
    """if(part<2) {
 FILE *cue;
 cue=fopen("/pipe/cue","r");
 if(!cue || fread(cues,1,1652,cue)!=1652)return 65;
 fclose(cue);
 }
 patches();""",
)
(out / "player.c").write_text(p)
top = (root / "lab/top.c").read_text()
(out / "face.h").write_text(
    top[top.index("static unsigned page") : top.index("static run()")]
)
unit = (
    (b / "unit.c")
    .read_text()
    .replace("31 ICON2  +  1 LEXICON", "4 ICON1 27 ICON2 1 LEX")
)
assert "4 ICON1" in unit
(out / "relay.c").write_text(unit)
ci("floppy-new")
for f in [
    b / "hw.a",
    b / "display.h",
    b / "brush.h",
    root / "lab/station.h",
    root / "lab/relay.h",
    root / "groove/lights.h",
    out / "relay.c",
    b / "headers/graphics.h",
    b / "pitch.h",
    root / "train/link.h",
    root.parent / "icon/wrbg-pipe-release/qnx/font.h",
    out / "sync.h",
    out / "player.c",
    out / "face.h",
    root / "choir/sing.c",
]:
    ci("put", "fd", f, "/" + f.name, "--text")
    run("copy 2:/" + f.name + " /tmp/" + f.name)
run("cd /tmp")
for name in ["hw.a", "sing.c", "player.c", "relay.c"]:
    assert "Assembling" in run("cc /tmp/" + name + " -core")
for name in ["sing", "player", "relay"]:
    assert "Total size is" in run(
        "cc /tmp/" + name + ".o /tmp/hw.o s=4096 c=/tmp/" + name
    )
    run("copy /tmp/" + name + " 2:/" + name)
    ci("get", "fd", "/" + name, out / name)
