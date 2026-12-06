"""Close-mark volatility vs the market's: two panels.

    python3 plot_markvol.py <atm.csv> <out.png>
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

def style(ax):
    ax.grid(color=GRID, linewidth=0.7); ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False); ax.spines[["left", "bottom"]].set_color("#cccccc")
    ax.tick_params(colors=MUTED, length=3)

x = pd.read_csv(sys.argv[1])
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.9), layout="constrained")
fig.suptitle("The exchange marks options at a hidden volatility that the market reaches only the next morning",
             fontsize=13.5, fontweight="bold", color=INK)
lim = (0.6, 3.5)
a.plot(lim, lim, color="#999999", lw=1, ls="--", zorder=1)
for crop in ["CARROT", "POTATO", "BROCCOLI"]:
    g = x[x.crop == crop]
    a.scatter(g.ivclose * 100, g.iv_mark * 100, s=46, color=CROP_COLOR[crop], edgecolor="white", lw=1.2, label=crop, zorder=3)
a.set_xlim(lim[0] * 100, lim[1] * 100); a.set_ylim(lim[0] * 100, lim[1] * 100)
a.set_xlabel("Market at-the-money implied vol at the close (%)", color=MUTED)
a.set_ylabel("Vol inside the exchange's close mark (%)", color=MUTED)
a.set_title("Close mark vs market, per crop, series and day", loc="left", fontsize=11, color=INK)
a.text(300, 85, "Mean gap: CARROT +1.8, POTATO +0.5,\nBROCCOLI +0.2 vol points.\nSD 12.5, 13.6 and 4.5.", fontsize=9, color=MUTED, ha="right")
a.legend(frameon=False, loc="upper left")
style(a)
b.axhline(0, color="#999999", lw=1); b.axvline(0, color="#999999", lw=1)
for crop, g in x.dropna(subset=["next_jump"]).groupby("crop"):
    b.scatter(g.gap * 100, g.next_jump * 100, s=46, color=CROP_COLOR[crop], edgecolor="white", lw=1.2, label=crop, zorder=3)
y = x.dropna(subset=["next_jump"])
r = np.corrcoef(y.gap, y.next_jump)[0, 1]
k = np.polyfit(y.gap * 100, y.next_jump * 100, 1)
xs = np.array([y.gap.min() * 100, y.gap.max() * 100]); b.plot(xs, k[0] * xs + k[1], color=INK, lw=1.4)
b.set_xlabel("Close mark vol minus market close vol (vol points)", color=MUTED)
b.set_ylabel("Market vol: next open minus close (vol points)", color=MUTED)
b.set_title(f"Next morning, market vol moves toward the mark (r = {r:.2f})", loc="left", fontsize=11, color=INK)
style(b)
fig.savefig(sys.argv[2], dpi=145, facecolor="white")
