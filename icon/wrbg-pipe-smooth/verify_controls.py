#!/usr/bin/env python3
"""Exercise the native transport on a separate, already logged-in workstation."""
import argparse
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", default="/tmp/wrbg-pipe-smooth.sock")
    parser.add_argument("--icon-ci", default=str(ROOT.parents[1] / "target/release/icon-ci"))
    args = parser.parse_args()

    def ci(*cmd):
        return subprocess.check_output([args.icon_ci, "--socket", args.socket, *cmd], text=True)

    ci("type", "1", "sh /pipe/run\\r")
    ci("idle", "5")
    ci("screenshot", "1", str(ROOT / "build/native-screen.ppm"))
    ci("click", "1")             # Initial trackball selection is Play/Pause.
    ci("idle", "1")
    ci("type", "1", " ")         # Keyboard resumes the same position.
    ci("idle", "1")
    ci("mouse", "1", "124", "0")
    ci("idle", "1")
    ci("click", "1")             # Move to Mute, then activate it.
    ci("idle", "1")
    ci("type", "1", "b][r")      # Unmute, next cue, previous cue, restart.
    ci("idle", "3")
    ci("type", "1", "q")
    ci("wait-text", "1", "PIPE play=", "20")
    ci("idle", "1")  # Let the remaining receipt and shell prompt reach the console.
    screen = ci("screen", "1")
    (ROOT / "build/controls.txt").write_text(screen)
    print(screen, end="")
    assert re.search(r"PIPE play=1/1 mute=2 seek=2 reset=1 ball=[1-9]\d* action=2", screen)
    assert re.search(r"PIPE ticks=\d+/3304 passes=0 notes=[1-9]\d* missed=0 gap=1", screen)
    assert "joined=1 speech=1 faults=0 control=0" in screen


if __name__ == "__main__":
    main()
