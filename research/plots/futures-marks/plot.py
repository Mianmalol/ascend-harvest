"""Draw how the exchange marks futures at the close, from the probe results.

    python3 research/plots/futures-marks/plot.py \
        research/hypotheses/derivatives/futures-curve/results/close-marks.csv research/plots/futures-marks
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
MUTED, GRID = "#666666", "#e6e6e6"
CROP_COLOR = {"CARROT": ORANGE, "POTATO": BLUE, "BROCCOLI": AQUA}


def style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#cccccc")
    ax.tick_params(colors=MUTED, length=3)


def main(csv, out):
    x = pd.read_csv(csv)
    far = x.days_to_expiry >= 7
    level = x[far].groupby(["day", "crop"]).close_mark.mean().rename("level")
    x = x.join(level, on=["day", "crop"])
    x["mark_vs_level"] = x.close_mark - x.level
    x["mid_vs_mark"] = x.close_mid - x.close_mark

    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    fig.suptitle("Far futures share one close mark; their midpoints do not", fontsize=15, fontweight="bold")
    rng = np.random.default_rng(0)
    for crop, g in x.groupby("crop"):
        left.scatter(g.days_to_expiry + rng.uniform(-0.18, 0.18, len(g)), g.mark_vs_level, s=16,
                     color=CROP_COLOR[crop], alpha=0.8, label=crop)
    left.axvspan(6.5, 15.5, color="#f3f3f3", zorder=0)
    left.set_xlabel("days to expiry at the close")
    left.set_ylabel("close mark − crop's far-futures mark level")
    left.set_title("Close mark by days to expiry, days 22–36", fontsize=11, color=MUTED)
    left.legend(frameon=False, fontsize=9)
    style(left)

    f = x[far].copy()
    f["common"] = f.groupby(["day", "crop"]).mid_vs_mark.transform("mean")
    f["relative"] = f.mid_vs_mark - f.common
    order = f.groupby(["day", "crop"]).common.first().reset_index()
    for i, row in order.iterrows():
        g = f[(f.day == row.day) & (f.crop == row.crop)]
        right.plot([i, i], [g.mid_vs_mark.min(), g.mid_vs_mark.max()], color="#bbbbbb", lw=1, zorder=1)
        right.scatter([i] * len(g), g.mid_vs_mark, s=14, color=CROP_COLOR[row.crop], zorder=2)
    right.axhline(0, color="#999999", lw=0.8)
    right.set_xticks(range(0, len(order), 3), [str(d) for d in order.day[::3]])
    right.set_xlabel("crop-day (day shown every third)")
    right.set_ylabel("close midpoint − close mark")
    right.set_title(f"Far futures (≥7 days): shared offset SD {order.common.std():.1f}, "
                    f"within-day spread SD {f.relative.std():.1f}", fontsize=11, color=MUTED)
    style(right)
    fig.savefig(Path(out) / "close-marks.png", dpi=145, facecolor="white")

    t = x.groupby(x.days_to_expiry >= 7).mark_vs_level.agg(["count", "std", "min", "max"]).round(2)
    print(t.to_string())
    print("common offset", order.common.describe().round(2).to_dict())
    print("relative", f.relative.describe().round(2).to_dict())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
