from bank import pcm, np, Path
from scipy.signal import correlate, resample_poly, lfilter
import json, sys, wave

d = Path(sys.argv[1])
starts = json.loads((d / "starts.json").read_text())
print("DAC spread us", np.ptp(starts))
first = round(starts[0] * 0.02205)
n = 150 * 22050
signals = np.stack(
    [np.fromfile(d / f"{j}.f32", "<f4")[first : first + n] for j in range(12)]
)
mix = signals.sum(0)
ref = lfilter([1, -1], [1, -0.995], resample_poly(pcm()[320:-320] / 32768, 441, 128))
for t in range(0, n // 22050, 5):
    a = t * 22050
    b = min(n, a + 110250)
    z = ref[a:b]
    y = mix[a:b]
    c = correlate(y, z, "same") / np.linalg.norm(y) / np.linalg.norm(z)
    assert c.max() > 0.90 and abs(np.argmax(c) - len(c) // 2) < 64
    print(
        t, np.argmax(c) - len(c) // 2, round(c.max(), 4), round(float(abs(y).max()), 3)
    )
print("RMS per station", signals.std(1))
with wave.open(str(d / "live.wav"), "wb") as f:
    f.setparams((1, 2, 22050, n, "NONE", "none"))
    f.writeframes((mix * 30000 / abs(mix).max()).astype("<i2").tobytes())
