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
from unittest.mock import patch

import mido
import numpy as np
from arrange import sampler, sha
from capture import audit, compare
from compare import package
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

    def test_v2_independent_routing(self):
        for name in ("Bass", "Guitar"):
            (self.tmp / f"{name}.mid").write_bytes(midi())
        self.cli("init", self.tmp, self.show, "--v2")
        self.assertEqual(json.loads(self.show.read_text())["version"], 2)
        for layout, count in [("solo", 1), ("spread", 2)]:
            out = self.tmp / layout
            self.cli("build", self.show, "--hardware", layout, "-o", out)
            plan = json.loads((out / "plan.json").read_text())
            self.assertEqual(len(plan["players"]), count)
            self.assertEqual(sum(p["events"] for p in plan["players"]), 4)
            self.assertEqual([p["mode"] for p in plan["parts"]], ["synth"] * 2)
        self.cli(
            "build",
            self.show,
            "--mode",
            "Guitar=speaker",
            "--hardware",
            "solo",
            "-o",
            self.out,
            fail=True,
        )
        self.cli(
            "build",
            self.show,
            "--mode",
            "Guitar=speaker",
            "--hardware",
            "spread",
            "-o",
            self.out,
        )
        plan = json.loads((self.out / "plan.json").read_text())
        self.assertEqual([p["model"] for p in plan["players"]], ["icon2", "icon1"])
        self.assertIn("TARGET-192", (self.out / "sync.h").read_text())
        self.assertIn("speaker_open", (self.out / "old.c").read_text())

    def test_v2_bad_map_and_missing_inputs(self):
        (self.tmp / "Bass.mid").write_bytes(midi())
        self.cli("init", self.tmp, self.show, "--v2")
        hardware = self.tmp / "hardware.json"
        hardware.write_text(json.dumps([{"node": 24, "parts": ["Bass", "Bass"]}]))
        for options in (
            ["--mode", "Typo=synth"],
            ["--mode", "Bass=companded"],
            ["--mode", "Bass=speech"],
            ["--hardware", hardware],
        ):
            self.cli("build", self.show, *options, "-o", self.out, fail=True)
            self.assertFalse(self.out.exists())

    def test_v2_recording_and_sampler(self):
        import shutil
        import wave

        if not shutil.which("ffmpeg"):
            self.skipTest("needs FFmpeg")
        for name in ("Bass", "Guitar", "Synth", "FX"):
            (self.tmp / f"{name}.mid").write_bytes(midi())
            with wave.open(str(self.tmp / f"{name}.wav"), "wb") as w:
                w.setparams((1, 2, 6400, 0, "NONE", ""))
                w.writeframes(
                    (10000 * np.sin(np.arange(12800) * 0.1)).astype("<i2").tobytes()
                )
        self.cli("init", self.tmp, self.show, "--v2")
        self.cli(
            "build",
            self.show,
            "--mode",
            "Guitar=sampler",
            "--mode",
            "Bass=pcm",
            "--mode",
            "FX=companded",
            "--hardware",
            "solo",
            "-o",
            self.out,
        )
        plan = json.loads((self.out / "plan.json").read_text())
        self.assertEqual(
            {p["mode"] for p in plan["players"][0]["slots"]},
            {"sampler", "synth", "pcm", "companded"},
        )
        self.assertEqual(plan["players"][0]["events"], 4)
        self.assertLessEqual(
            int(np.abs(np.fromfile(self.out / "oracle0.pcm", "<i2")).max()), 27000
        )
        (self.out / "w02").write_bytes(b"")
        self.cli("verify", self.out, fail=True)

    def test_v2_choir(self):
        from arrange import modes, route

        parts = json.loads((HERE / "pipe.json").read_text())["parts"]
        modes(parts, "maximum", "pipe")
        routed = route(parts, str(HERE / "pipe-mixed.json"))
        self.assertEqual(
            [p["node"] for p in routed if p["model"] == "icon1"], [19, 28, 29, 30, 31]
        )
        self.assertEqual([p["voice"] for p in routed if "voice" in p], [1, 2, 3])
        with self.assertRaises(ValueError):
            modes(parts, "robot-choir", "qsb")

    def test_sampler_tick_capacity(self):
        x = np.sin(np.arange(6400) * 0.1)
        chord = [(0, 320, 60, 2)] * 24
        sampler(chord + [(320, 100, 60, 2)], x, 27000)
        for events in (
            chord + [(0, 100, 60, 2)],
            [(0, 100, 60, 2)] * 24 + [(200, 100, 60, 2)],
            [(0, 321, 60, 2)] * 24 + [(400, 100, 60, 2)],
        ):
            with self.assertRaisesRegex(ValueError, "24 voices"):
                sampler(events, x, 27000)
        # A long MIDI gate releases at sample end (4096), before tick 13.
        sampler([(0, 5000, 60, 2)] * 24 + [(4160, 100, 60, 2)], x, 27000)

    def test_reaudit_rejects_different_speaker_bank_before_writes(self):
        self.out.mkdir()
        (self.out / "o0").write_bytes(b"ab")
        plan = {"players": [{"model": "icon1", "node": 24}], "assets": ["o0"]}
        report = self.tmp / "audit.json"
        report.write_bytes(b"original")

        def read_bank(image, name, target):
            self.assertEqual((image, name), (self.tmp / "results.img", "o0"))
            target.write_bytes(b"cd")

        with (
            patch("capture.disk_get", read_bank),
            self.assertRaisesRegex(ValueError, "Disk/score mismatch"),
        ):
            audit(self.out, plan, self.tmp)
        self.assertEqual(report.read_bytes(), b"original")

    def test_compare_rejects_changed_build_with_identical_plan(self):
        self.out.mkdir()
        (self.out / "plan.json").write_bytes(b"{}")
        (self.out / "hashes.json").write_bytes(b"new")
        (self.tmp / "concert.wav").write_bytes(b"mix")
        report = {
            "plan_sha256": sha(b"{}"),
            "mix_sha256": sha(b"mix"),
            "build_sha256": sha(b"old"),
        }
        (self.tmp / "audit.json").write_text(json.dumps(report))
        self.show.write_text(json.dumps([{"build": "build", "take": "."}]))
        with self.assertRaisesRegex(ValueError, "Rerun audit"):
            package(self.show, self.tmp / "out.html", lambda _: {})

    def test_invalid_audio(self):
        for samples in (50, 10000):
            with self.assertRaises(ValueError):
                compare(np.zeros(samples), np.arange(1280), 100)


if __name__ == "__main__":
    unittest.main()
