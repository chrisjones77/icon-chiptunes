#!/usr/bin/env python3
"""Plot chorus pitch estimates from the source and the two one-bit arrangements."""
from pathlib import Path
import json

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "dist/melody-review"
comparison = json.loads((OUT / "comparison.json").read_text())
data = np.genfromtxt(OUT / "pitch-comparison.tsv", delimiter="\t", names=True)
fig, axes = plt.subplots(3, 2, figsize=(12, 8), sharey=True, layout="constrained")
panels = (("icon_capture", "Released ICON capture"), ("candidate", "Lead-first MIDI"))
for row, record in enumerate(comparison["all_choruses"]):
    start, end = record["source_range_seconds"]
    section = (data["source_seconds"] >= start) & (data["source_seconds"] < end)
    x = data["source_seconds"][section]
    confirmed = data["consensus"][section] == 1
    reference = data["yin_midi"][section]
    for col, (key, title) in enumerate(panels):
        ax = axes[row, col]
        values = data[key][section]
        values[(values < 42) | (values > 88)] = np.nan
        ax.step(x, values, where="mid", color=("#a3501e" if col == 0 else "#116865"),
                alpha=.85, linewidth=1.25, zorder=2)
        ax.scatter(x[confirmed], reference[confirmed], c="#20232b", s=8, zorder=3)
        if row == 0:
            ax.axvspan(*comparison["guarded_source_phrase"]["seconds"], color="#dcdb7b", alpha=.22, zorder=0)
        ax.set_title(f"Chorus {row + 1} · {title}", loc="left", fontsize=11)
        ax.set_ylim(42, 88)
        ax.set_xlim(start, end)
        ax.yaxis.set_major_locator(MultipleLocator(12))
        ax.xaxis.set_major_locator(MultipleLocator(2))
        ax.grid(alpha=.2, linewidth=.6)
        if col == 0:
            ax.set_ylabel("MIDI pitch")
        if row == 2:
            ax.set_xlabel("Source time (s)")
fig.suptitle("The Pipe Says Who? — chorus pitch comparison\n"
             "Dots show where both vocal pitch trackers agreed. Shading marks the first title hook.",
             fontsize=14)
fig.savefig(OUT / "chorus-pitch-comparison.png", dpi=170)
