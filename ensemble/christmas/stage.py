"""Compile the player on a private QNX development guest and stage a fresh disk."""

import sys
from pathlib import Path
from config import private

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "suno2icon"))
from deploy import deploy

if __name__ == "__main__":
    for slot in range(12):
        if not Path(f"p{slot}").is_file():
            raise FileNotFoundError(f"Missing station bank p{slot}")
    for name in ("font.h", "pitch.h", "graphics.h", "sync.h", "play.c", "hw.a"):
        with open(name, "xb") as target:
            target.write((here / name).read_bytes())
    deploy(
        Path.cwd(),
        {"players": [{}] * 12},
        private("SOCKET"),
        private("BASE"),
        Path("show.img").resolve(),
    )
