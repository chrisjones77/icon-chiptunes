"""Measure shared pulses in a separate --calibration run. Never alter audio."""
import json, sys
from pathlib import Path
import numpy as np

folder = Path(sys.argv[1])
rate = 22050
ticks = list(range(0,3301,200)) + [3300]
edges = []
for node in range(24,28):
    raw = np.fromfile(folder/f'{node}.f32',dtype='<f4')
    # A 32-word full-scale positive step lasts about 56 output samples.
    high = np.convolve((raw > .16).astype(int),np.ones(32,dtype=int),'valid')==32
    starts = np.flatnonzero(high & ~np.roll(high,1))
    assert len(starts)==len(ticks), (node, starts)
    edges.append(starts)
edges = np.array(edges).T
spread = np.ptp(edges,axis=1)
for tick, positions, n in zip(ticks,edges,spread):
    print(f'{tick:4d} {positions} {n*1000/rate:.3f} ms')
report = dict(ticks=ticks, sample_rate=rate, raw_indices=edges.tolist(),
              peak_spread_ms=float(spread.max()*1000/rate))
(folder/'pulses.json').write_text(json.dumps(report,indent=2))
