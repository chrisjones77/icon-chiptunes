#!/usr/bin/env python3
"""Generate a native LPC reading of the source song's spoken alarm."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SPEECH = ROOT / "vendor/icon-elks/speech"
TEXT = "Queue capacity exceeded, please consult the operator"

HELPER = """
#include "tts.h"
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    tts_pitch = 110;
    tts_out = fopen(argv[1], "wb");
    if (!tts_out) return 3;
    if (tts_say(argv[2]) < 0) return 4;
    return fclose(tts_out) != 0;
}
"""


def expand(data):
    bit_index = 0
    coefficients = [0] * 10

    def read(width):
        nonlocal bit_index
        value = 0
        for _ in range(width):
            byte, position = divmod(bit_index, 8)
            value = value * 2 + (data[byte] >> position & 1)
            bit_index += 1
        return value

    expanded = bytearray()
    while True:
        energy = read(4)
        if energy in (0, 15):
            expanded.extend([energy] + [0] * 11)
            if energy == 15:
                return expanded
            continue
        repeat, pitch = read(1), read(6)
        widths = [5, 5, 4, 4, 4, 4, 4, 3, 3, 3] if pitch else [5, 5, 4, 4]
        if not repeat:
            coefficients[:len(widths)] = [read(width) for width in widths]
        if not pitch:
            coefficients[4:] = [0] * 6
        expanded.extend([min(energy, 9), pitch] + coefficients)


def main():
    assert TEXT.lower().replace(",", ".") in (ROOT / "assets/lyrics-source.txt").read_text().lower()
    with TemporaryDirectory() as directory:
        path = Path(directory)
        helper = path / "make.c"
        helper.write_text(HELPER)
        subprocess.run([
            "cc", "-O2", "-DTTS_HOST", f'-DTTS_DIPHONES="{SPEECH}/diphones.dat"',
            f'-DTTS_DICT="{SPEECH}/tts.dic"', "-I", str(SPEECH), str(helper),
            "-o", str(path / "tts"),
        ], check=True)
        raw = path / "alarm.lpc"
        subprocess.run([str(path / "tts"), str(raw), TEXT + "."], check=True)
        frames = expand(raw.read_bytes())
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    # Hardware time plus 1 s of silence fits inside the score's alarm window.
    assert 40 < len(frames) // 12 < 170
    (out / "alarm").write_bytes(frames)
    (out / "alarm.h").write_text(f"#define ALARM_FRAMES {len(frames) // 12}\n")
    print(f"{len(frames) // 12} LPC frames, including stop")


if __name__ == "__main__":
    main()
