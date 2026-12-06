"""Share of the bots' traded volume that a quote of a given size could absorb, per product group.

For every tick and symbol, the bots' summed trade quantity q is taken from the archive's trades files.
A quote of size s at the front of the queue can absorb at most min(q, s) of it.

    python3 research/plots/options-mm/plot_flow_capture.py data/raw/round_3 research/plots/options-mm/flow-capture.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
data = Path(sys.argv[1])
t = pd.concat([pd.read_csv(data / f"trades_round_3_day_{d}.csv", sep=";") for d in range(22, 37)])
t["group"] = np.where(t.symbol.str.contains(r"_[CP]\d*_"), "Options",
                      np.where(t.symbol.str.contains("_F"), "Futures", t.symbol.str.title()))
q = t.groupby(["group", "timestamp", "symbol"]).quantity.sum().reset_index()
sizes = np.arange(1, 41)
style = {"Carrot": (ORANGE, 10), "Potato": (BLUE, 12), "Broccoli": (AQUA, 5), "Futures": (YELLOW, None),
         "Veggie_Basket": ("#6a4ce2", 4), "Options": (MAGENTA, 5)}
fig, ax = plt.subplots(figsize=(9.4, 5.4), layout="constrained")
for g, (color, base) in style.items():
    x = q[q.group == g].quantity.values
    share = [np.minimum(x, s).sum() / x.sum() for s in sizes]
    ax.plot(sizes, np.array(share) * 100, color=color, lw=2, label=g.replace("Veggie_Basket", "Basket"))
    if base:
        s = np.minimum(x, base).sum() / x.sum() * 100
        ax.scatter([base], [s], color=color, s=60, edgecolor="white", lw=1.2, zorder=3)
        ax.annotate(f"{s:.0f}%", (base, s), xytext=(4, -12), textcoords="offset points", fontsize=9, color=MUTED)
ax.set_xlabel("Quote size, lots per side", color=MUTED)
ax.set_ylabel("Share of the bots' volume one quote could absorb (%)", color=MUTED)
ax.set_ylim(0, 102)
fig.suptitle("At its original sizes, one spot quote can absorb only 43-74% of a tick's bot flow", fontsize=14,
             fontweight="bold", color=INK, x=0.02, ha="left")
ax.set_title("Days 22-36, per tick and symbol; dots mark the original sizes (futures use their crop's size)",
             loc="left", fontsize=10.5, color=INK)
ax.legend(frameon=False, loc="lower right")
ax.grid(color=GRID, linewidth=0.7)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#cccccc")
ax.tick_params(colors=MUTED, length=3)
fig.savefig(sys.argv[2], dpi=145, facecolor="white")
