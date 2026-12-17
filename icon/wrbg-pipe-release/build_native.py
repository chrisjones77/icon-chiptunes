#!/usr/bin/env python3
"""Build on the isolated ICON QNX development disk and export its load file."""
import argparse
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", default="/tmp/wrbg-pipe-release.sock")
    parser.add_argument("--icon-ci", default=str(ROOT.parents[1] / "target/release/icon-ci"))
    args = parser.parse_args()

    def call(*cmd):
        log = subprocess.check_output([args.icon_ci, "--socket", args.socket, *cmd], text=True)
        print(log, end="", flush=True)
        return log

    def run(cmd):
        log = call("run", "--timeout", "420", cmd)
        if re.search(r"error|fatal|undefined|unable|not found|cannot|changed|multiply defined", log, re.I):
            raise RuntimeError(f"Guest failed: {cmd}\n{log}")
        return log

    call("floppy-new")
    files = {
        **{name: ROOT / "qnx" / name for name in
           ("player.c", "audio.c", "hw.a", "font.h", "control.h", "run")},
        **{name: ROOT / "build" / name for name in ("score.h", "voice.h", "synth.h","kit.h","movie.h")},
    }
    for name, source in files.items():
        call("put", "fd", str(source), "/" + name, "--text")
        run(f"copy 2:/{name} /tmp/{name}")
    run("cd /tmp")
    for name in ("player.c", "audio.c", "hw.a"):
        log = run(f"cc /tmp/{name} -core")
        success = "Generating code... Assembling..." if name.endswith(".c") else "Assembling"
        if success not in log or re.search(r"/tmp/[^:]+:\d+", log):
            raise RuntimeError(f"Guest compiler failed for {name}: {log}")
    log = run("cc /tmp/player.o /tmp/audio.o /tmp/hw.o s=4096 c=/tmp/pipe")
    if "Total size is" not in log:
        raise RuntimeError("Missing Quantum C linker receipt")
    run("copy /tmp/pipe 2:/pipe")
    output = ROOT / "build/pipe"
    call("get", "fd", "/pipe", str(output))
    if output.stat().st_size < 4000:
        raise RuntimeError("Native binary is unexpectedly small")
    (ROOT / "build/native-link.txt").write_text(log)


if __name__ == "__main__":
    main()
