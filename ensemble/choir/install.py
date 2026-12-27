import os
import shutil
import subprocess as sp
from pathlib import Path

os.umask(0o077)
root = Path(__file__).resolve().parents[1]
out = root / "build/choir"
with (
    (root / "build/synth/live.img").open("rb") as a,
    (out / "show.img").open("xb") as b,
):
    shutil.copyfileobj(a, b)


def disk(*args):
    return sp.check_output(
        [
            root.parents[1] / "icon-emu/target/release/icon-cli",
            "disk",
            out / "show.img",
            *args,
        ],
        text=True,
    )


for name in ["sing", "player", "relay", "cue", "v0", "v1", "v2", "v3"]:
    path = "/pipe/" + ("band" if name == "player" else name)
    disk("put", out / name, path)
    if name in ["player", "sing", "relay"]:
        disk("chmod", path, "rwaem", "r--e-", "r--e-")
    disk("get", path, out / "check")
    assert (out / "check").read_bytes() == (out / name).read_bytes()
status = disk("check")
assert "; clean" in status
print(status[-120:])
