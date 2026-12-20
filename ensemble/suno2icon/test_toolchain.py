"""Host-only regression suite. No SDK, media or emulator needed."""

import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import mido
import numpy as np
from capture import compare
from score import notes, stems

HERE = Path(__file__).resolve().parent


def midi():
    f = mido.MidiFile(ticks_per_beat=480)
    t = mido.MidiTrack()
    f.tracks.append(t)
    t.extend(
        [
            mido.Message("note_on", note=60, velocity=70),
            mido.MetaMessage("set_tempo", tempo=250000, time=480),
            mido.Message("note_on", note=60, velocity=50),
            mido.Message("note_off", note=60, time=480),
            mido.Message("note_on", note=60, velocity=0, time=480),
        ]
    )
    b = io.BytesIO()
    f.save(file=b)
    return b.getvalue()


class Toolchain(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.show = self.tmp / "show.json"
        self.out = self.tmp / "build"

    def cli(self, *args, fail=False):
        r = subprocess.run(
            [sys.executable, "-B", HERE, *args],
            cwd=self.tmp,
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(r.returncode == 0, not fail, r.stdout + r.stderr)
        return r.stderr

    def test_reference_productions(self):
        for song, files in json.loads((HERE / "reference.json").read_text()).items():
            with self.subTest(song=song):
                out = self.tmp / song
                self.cli("build", song, "-o", out)
                actual = json.loads((out / "hashes.json").read_text())
                self.assertEqual(files, {k: actual[k] for k in files})
                self.assertFalse(list(out.glob("*.wav")))

    def test_tempo_and_fifo(self):
        self.assertEqual(
            notes(midi(), 2, 0.2), [(1280, 4800, 60, 70), (4480, 3200, 60, 50)]
        )

    def test_custom_zip_and_tamper(self):
        source = self.tmp / "song.zip"
        with zipfile.ZipFile(source, "w") as z:
            z.writestr("nested/Song (Bass).mid", midi())
            z.writestr("Song (Bass).wav", b"never read")
        self.cli("init", source, self.show)
        self.cli("build", self.show, "-o", self.out)
        player = (self.out / "play.c").read_text()
        self.assertIn("patch[]={5}", player)
        self.assertIn("argv[2][0]>'0'", player)
        self.assertIn("i<=0", (self.out / "sync.h").read_text())
        self.assertEqual(
            struct.unpack("<HHHBB", (self.out / "p0").read_bytes()[:8]),
            (4, 0, 4800, 60, 70),
        )
        self.cli("build", self.show, "-o", self.out, fail=True)
        self.cli("verify", self.out)
        (self.out / "p0").write_bytes(b"")
        self.assertIn("Changed file", self.cli("verify", self.out, fail=True))

    def test_bad_show(self):
        (self.tmp / "Bass.mid").write_bytes(midi())
        self.cli("init", self.tmp, self.show)
        obj = json.loads(self.show.read_text())
        for update, message in [
            ({"parts": obj["parts"] * 2}, "Unique"),
            ({"chapters": [[0, "intro"], [0, "chorus"]]}, "chapter"),
            ({"lead_ms": 5000, "ticks": 32}, "duration"),
        ]:
            self.show.write_text(json.dumps({**obj, **update}))
            self.assertIn(
                message, self.cli("build", self.show, "-o", self.out, fail=True)
            )
            self.assertFalse(self.out.exists())

    def test_ambiguous_zip(self):
        source = self.tmp / "song.zip"
        with zipfile.ZipFile(source, "w") as z:
            for name in ("Bass.mid", "other/Song (Bass).mid"):
                z.writestr(name, midi())
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            stems(source)

    def test_invalid_audio(self):
        for samples in (50, 10000):
            with self.assertRaises(ValueError):
                compare(np.zeros(samples), np.arange(1280), 100)


if __name__ == "__main__":
    unittest.main()
