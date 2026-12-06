"""P&L per lot of each option against its average bot spread (option market making, days 22-36).

    python3 research/plots/options-mm/plot_peroption.py \
        research/hypotheses/derivatives/options-mm/results/per-option-opt_v1.csv research/plots/options-mm/per-option.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
CROP_COLOR = {"CARROT": ORANGE, "POTATO": BLUE, "BROCCOLI": AQUA}

d = pd.read_csv(sys.argv[1])
fig, ax = plt.subplots(figsize=(9.2, 5.6), layout="constrained")
xs = np.linspace(2.5, d.avg_spread.max() + 0.5, 50)
ax.plot(xs, xs / 2 - 1, color="#999999", lw=1.3, ls="--", zorder=1)
ax.text(13.2, 13.2 / 2 - 1 - 0.45, "half the bot spread minus 1 tick", color=MUTED, fontsize=9, ha="center", va="top")
for crop in ("CARROT", "POTATO", "BROCCOLI"):
    g = d[d.crop == crop]
    ax.scatter(g.avg_spread, g.pnl_per_lot, s=g.volume / 25, color=CROP_COLOR[crop], edgecolor="white", lw=1.2,
               alpha=0.9, label=crop, zorder=3)
ax.axhline(0, color="#999999", lw=1)
worst = d.sort_values("pnl_per_lot").iloc[0]
ax.annotate(f"{worst.symbol}: {worst.pnl:,.0f}", (worst.avg_spread, worst.pnl_per_lot), xytext=(10, -2),
            textcoords="offset points", fontsize=9, color=MUTED, va="center")
r = np.corrcoef(d.avg_spread, d.pnl_per_lot)[0, 1]
ax.set_title(f"Each option's P&L per lot traded rises with how wide the bots quote it (r = {r:.2f}; dot area = lots)",
             loc="left", fontsize=11, color=INK)
fig.suptitle("Wider option spreads pay more: 85 of 88 options made money", fontsize=14, fontweight="bold",
             color=INK, x=0.02, ha="left")
ax.set_xlabel("Average bot spread, days 22-36 (price units)", color=MUTED)
ax.set_ylabel("Option P&L per lot traded", color=MUTED)
ax.legend(frameon=False, loc="upper left", markerscale=0.6)
ax.grid(color=GRID, linewidth=0.7)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#cccccc")
ax.tick_params(colors=MUTED, length=3)
fig.savefig(sys.argv[2], dpi=145, facecolor="white")
