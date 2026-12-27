"""Exercise the actual player file layout without private media or QNX."""

import tempfile
import unittest
from contextlib import chdir
from pathlib import Path

import numpy as np
from PIL import Image
from bank import pack, save


class Banks(unittest.TestCase):
    def test_relay(self):
        # Each bank starts 320 samples early. Only the overlap sums two DACs.
        source = np.pad(np.full(960000, 24000.0), 320)
        page = pack(Image.new("RGB", (160, 120), "red"))
        output = np.zeros(len(source), dtype=np.int32)
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            for j in range(12):
                save(j, [page], [0] * 1500, source)
                bank = Path(f"p{j}").read_bytes()
                self.assertEqual(int.from_bytes(bank[7920:7922], "little"), 1)
                offset = 7922
                for i in range(3):
                    self.assertEqual(
                        int.from_bytes(bank[offset : offset + 2], "little"), 53760
                    )
                    start = 80000 * j + i * 26880
                    output[start : start + 26880] += np.frombuffer(
                        bank, "<i2", 26880, offset + 2
                    )
                    offset += 53762
                self.assertEqual(bank[offset + 2 :], page)
        np.testing.assert_allclose(output[640:-640], source[640:-640], atol=1, rtol=0)
        self.assertTrue(np.all(output[:320] == 0) and np.all(output[-320:] == 0))

    def test_invalid_cue(self):
        with self.assertRaises(ValueError):
            save(0, [b"x"], [1] * 1500, np.zeros(960640))


if __name__ == "__main__":
    unittest.main()
