#!/usr/bin/env python3
"""Install the native app into a new copy of a bootable ICON fileserver disk."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--icon-cli", default=str(ROOT.parents[1] / "target/release/icon-cli"))
    args = parser.parse_args()
    if args.output.resolve() == args.base.resolve() or args.output.exists():
        raise SystemExit("Choose an unused output path for the separate disk.")
    base_hash = digest(args.base)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as directory:
        image = Path(directory) / "pipe.img"
        shutil.copyfile(args.base, image)

        def disk(*command):
            return subprocess.check_output([args.icon_cli, "disk", str(image), *command], text=True)

        disk("mkdir", "/pipe")
        files = {
            "pipe": ROOT / "build/pipe", "score": ROOT / "build/score",
            "kit": ROOT / "build/kit", "harmony": ROOT / "build/harmony", "bass": ROOT / "build/bass", "voice1": ROOT / "build/voice1", "voice2": ROOT / "build/voice2", "run": ROOT / "qnx/run",
        }
        for name, source in files.items():
            text = ["--text"] if name == "run" else []
            disk("put", str(source), f"/pipe/{name}", *text)
            disk("chmod", f"/pipe/{name}", "rwaem" if name == "pipe" else "rwa-m",
                 "r--e-" if name == "pipe" else "r----",
                 "r--e-" if name == "pipe" else "r----")
            readback = Path(directory) / name
            disk("get", f"/pipe/{name}", str(readback), *text)
            if digest(source) != digest(readback):
                raise RuntimeError(f"Disk readback mismatch for /pipe/{name}")
        fs = disk("check")
        print(fs, end="")
        if "; clean" not in fs:
            raise RuntimeError("Image did not pass filesystem check.")
        if digest(args.base) != base_hash:
            raise RuntimeError("Base image hash changed.")
        image.rename(args.output)
    print(f"Base SHA-256 {base_hash}")
    print(f"New image SHA-256 {digest(args.output)}")


if __name__ == "__main__":
    main()
