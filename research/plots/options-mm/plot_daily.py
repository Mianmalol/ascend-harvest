"""Daily official replay P&L: hybrid v2 against an options arm (options v1 in the published figure).

    python3 research/plots/options-mm/plot_daily.py research/hypotheses/derivatives/options-mm/results/replays.csv \
        options_v1 research/plots/options-mm/daily-pnl.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

r = pd.read_csv(sys.argv[1])
arm = sys.argv[2]
v2 = r[r.arm == "hybrid_v2"].set_index("day").pnl
x = r[r.arm == arm].set_index("day")
days = sorted(set(v2.index) & set(x.index))
fig, (a, b) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True, gridspec_kw={"height_ratios": [1.25, 1]},
                           layout="constrained")
fig.suptitle("Options v1 beats the live hybrid v2 on every replayed day", fontsize=14,
             fontweight="bold", color=INK)
for d in days:
    a.plot([d, d], [v2[d] / 1e3, x.pnl[d] / 1e3], color="#c7c7c7", lw=2, zorder=1)
a.scatter(days, [v2[d] / 1e3 for d in days], s=60, color=BLUE, edgecolor="white", lw=1.2, zorder=3, label="Hybrid v2 (live entry)")
a.scatter(days, [x.pnl[d] / 1e3 for d in days], s=60, color=ORANGE, edgecolor="white", lw=1.2, zorder=3,
          label="Options v1: option market making + 3x quote sizes")
a.set_ylabel("Day P&L (thousands)", color=MUTED)
a.set_ylim(0, None)
a.legend(frameon=False, loc="lower left", ncol=2)
tot2, totx = v2[days].sum(), x.pnl[days].sum()
a.set_title(f"Days {days[0]}–{days[-1]}: {totx:,.0f} vs {tot2:,.0f} ({totx - tot2:+,.0f}), official bot-only replays", loc="left", fontsize=11,
            color=INK)
bottom_pos = [0.0] * len(days)
bottom_neg = [0.0] * len(days)
for col, color, name in (("options_carrot", ORANGE, "CARROT options"), ("options_potato", BLUE, "POTATO options"),
                         ("options_broccoli", AQUA, "BROCCOLI options")):
    vals = [x[col][d] / 1e3 for d in days]
    base = [bp if v >= 0 else bn for v, bp, bn in zip(vals, bottom_pos, bottom_neg)]
    b.bar(days, vals, bottom=base, color=color, width=0.72, edgecolor="white", lw=1, label=name)
    bottom_pos = [bp + max(v, 0) for v, bp in zip(vals, bottom_pos)]
    bottom_neg = [bn + min(v, 0) for v, bn in zip(vals, bottom_neg)]
b.axhline(0, color="#999999", lw=1)
b.set_ylabel("Option P&L (thousands)", color=MUTED)
b.set_xlabel("Bot-only data day (official replay)", color=MUTED)
b.set_xticks(days)
b.legend(frameon=False, loc="upper right", ncol=3)
b.set_title("Option P&L by crop", loc="left", fontsize=11, color=INK)
for ax in (a, b):
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#cccccc")
    ax.tick_params(colors=MUTED, length=3)
fig.savefig(sys.argv[3], dpi=145, facecolor="white")
