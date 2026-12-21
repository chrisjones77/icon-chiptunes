"""Use a disposable development guest and verify an independent show disk."""

import os
import re
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[3] / "icon-emu/target/release"


def deploy(out, plan, socket, base, image):
    if image.exists() or image.is_symlink():
        raise ValueError("Refusing to overwrite a disk")
    if not base.is_file() or not socket.is_socket():
        raise ValueError("Expected base disk and live compiler socket")

    def ci(*args):
        return subprocess.check_output(
            [TOOLS / "icon-ci", "--socket", socket, *args], text=True, timeout=450
        )

    def compile(cmd, marker):
        log = ci("run", "--timeout", "420", cmd)
        if marker not in log or re.search(r"error|fatal|failed", log, re.IGNORECASE):
            raise ValueError(f"Quantum C failed: {log[-800:]}")
        print(cmd, marker, flush=True)

    with tempfile.TemporaryDirectory(dir=image.parent) as tmp:
        work = Path(tmp).resolve()
        disk = work / "live.img"
        shutil.copyfile(base, disk)

        def cli(*args):
            return subprocess.check_output(
                [TOOLS / "icon-cli", "disk", disk, *args], text=True
            )

        cli("mkdir", "/suno")
        ci("floppy-new")
        tag = secrets.token_hex(3)
        programs = []
        if plan["players"][0].get("model") != "icon1":
            programs.append("play")
        if any(p.get("model") == "icon1" for p in plan["players"]):
            programs.append("old")
        for name in ["font.h", "pitch.h", "graphics.h", "sync.h", "hw.a"] + [
            p + ".c" for p in programs
        ]:
            guest = {
                "hw.a": f"h{tag}.a",
                "play.c": f"m{tag}.c",
                "old.c": f"v{tag}.c",
            }.get(name, name)
            ci("put", "fd", out / name, "/" + guest, "--text")
            ci("run", f"copy 2:/{guest} /tmp/{guest}")
        ci("run", "cd /tmp")
        compile(f"cc /tmp/h{tag}.a -core", "Assembling")
        for program in programs:
            stem = ("m" if program == "play" else "v") + tag
            compile(f"cc /tmp/{stem}.c -core", "Assembling")
            compile(
                f"cc /tmp/{stem}.o /tmp/h{tag}.o s=4096 c=/tmp/{stem}", "Total size is"
            )
            ci("run", f"copy /tmp/{stem} 2:/{program}")
            ci("get", "fd", "/" + program, work / program)
            if not (work / program).stat().st_size:
                raise ValueError("Empty executable")
        files = [work / program for program in programs] + [
            out / name for name in assets(plan)
        ]
        for f in files:
            path = "/suno/" + f.name
            cli("put", f, path)
            cli("get", path, work / "readback")
            if (work / "readback").read_bytes() != f.read_bytes():
                raise ValueError(f"Readback failed: {path}")
        for program in programs:
            cli("chmod", "/suno/" + program, "rwaem", "r--e-", "r--e-")
        if "; clean" not in cli("check"):
            raise ValueError("Disk check failed")
        os.link(disk, image)
        print(f"{image}: {len(files)} files verified")


def assets(plan):
    return plan.get("assets", [f"p{i}" for i in range(len(plan["players"]))])
