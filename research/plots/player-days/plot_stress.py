"""Player-day stress test: daily replay P&L on bot-only and player days, and where spot volume printed.

    python3 research/plots/player-days/plot_stress.py research/execution/player-days/results \
        research/plots/player-days/stress-test.png
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
TRADERS = (("hybrid_v2", "Hybrid v2", BLUE), ("options_v1", "Options v1 (orders = live v1 fast)", ORANGE))
SPOT = ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET")

res = sys.argv[1]
bot = pd.read_csv(os.path.join(res, "replays-bot-days-r3.csv"))
pl = pd.read_csv(os.path.join(res, "replays-player-days.csv"))
tb = pd.read_csv(os.path.join(res, "tape-bot-days-r3.csv"))
tp = pd.read_csv(os.path.join(res, "tape-player-days.csv"))

fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw={"width_ratios": [1.55, 1]}, layout="constrained")
fig.suptitle("Same replay, same traders: steady profits on bot-only days, losses on player days",
             fontsize=14, fontweight="bold", color=INK)

bot_days = sorted(bot.day.unique())
pl_days = [1, 2, 3, 19, 20, 21]
xb = list(range(len(bot_days)))
xp = [len(bot_days) + 1 + i for i in range(len(pl_days))]
off = {"hybrid_v2": -0.17, "options_v1": 0.17}
for key, label, color in TRADERS:
    s = bot[bot.trader == key].set_index("day").pnl
    a.scatter([x + off[key] for x in xb], [s[d] / 1e3 for d in bot_days], s=42, color=color, edgecolor="white",
              lw=1.0, zorder=3, label=label)
    g = pl[pl.trader == key]
    for x, d in zip(xp, pl_days):
        v = g[g.day == d].pnl / 1e3
        a.plot([x + off[key]] * 2, [v.min(), v.max()], color=color, lw=2, solid_capstyle="round", zorder=2)
        best = g[(g.day == d)].pnl.max() / 1e3
        a.scatter([x + off[key]], [best], s=42, color=color, edgecolor="white", lw=1.0, zorder=3)
a.axhline(0, color=MUTED, lw=1)
a.set_ylim(top=185)
a.axvline(len(bot_days), color=GRID, lw=1)
a.set_xticks(xb + xp, [str(d) for d in bot_days] + ["R1 d1", "R1 d2", "R1 d3", "R2 d19", "R2 d20", "R2 d21"],
             fontsize=8, color=MUTED, rotation=45)
a.text(len(bot_days) / 2 - 0.5, a.get_ylim()[1] * 0.97, "Round 3 bot-only days 22-36",
       ha="center", va="top", fontsize=9, color=MUTED)
a.text(xp[0] + 2.5, a.get_ylim()[1] * 0.97, "Earlier-round player days\nline = range over 4 fill assumptions,\ndot = best case",
       ha="center", va="top", fontsize=9, color=MUTED)
a.set_ylabel("Day P&L in the local replay (thousands)", color=MUTED)
a.grid(axis="y", color=GRID, lw=0.8)
a.set_axisbelow(True)
for sp in ("top", "right"):
    a.spines[sp].set_visible(False)
a.spines["left"].set_color(GRID)
a.spines["bottom"].set_color(GRID)
a.tick_params(colors=MUTED)
a.legend(frameon=False, loc="lower left", fontsize=9)


def shares(df):
    d = df[df.group.isin(SPOT)].copy()
    out = {}
    for col in ("at_touch", "inside_1", "inside_2p", "beyond"):
        d[col + "_q"] = d[col] * d.volume
    return d


rows = []
d = shares(tb)
tot = d.volume.sum()
rows.append(("R3 bot days (15)", [d[c + "_q"].sum() / tot for c in ("at_touch", "inside_1", "inside_2p", "beyond")]))
dp = shares(tp)
for rnd_day, lab in zip(pl_days, ["R1 d1", "R1 d2", "R1 d3", "R2 d19", "R2 d20", "R2 d21"]):
    x = dp[dp.day == rnd_day]
    t = x.volume.sum()
    rows.append((lab, [x[c + "_q"].sum() / t for c in ("at_touch", "inside_1", "inside_2p", "beyond")]))
names = ["At the bots' best price", "1 tick inside (where we quote)", "2+ ticks inside (ahead of us)", "Past the best price"]
colors = [AQUA, BLUE, ORANGE, YELLOW]
y = list(range(len(rows)))[::-1]
left = [0.0] * len(rows)
for j, (nm, c) in enumerate(zip(names, colors)):
    vals = [r[1][j] * 100 for r in rows]
    b.barh(y, vals, left=left, color=c, edgecolor="white", lw=2, height=0.62, label=nm)
    for yi, l0, v in zip(y, left, vals):
        if v >= 9:
            b.text(l0 + v / 2, yi, f"{v:.0f}%", ha="center", va="center", fontsize=8, color="white")
    left = [l0 + v for l0, v in zip(left, vals)]
b.set_yticks(y, [r[0] for r in rows], fontsize=9, color=INK)
b.set_xlim(0, 100)
b.set_xlabel("Share of spot and basket volume (%)", color=MUTED)
b.set_title("Where spot trades printed against the bots' quotes", fontsize=11, color=INK)
for sp in ("top", "right"):
    b.spines[sp].set_visible(False)
b.spines["left"].set_color(GRID)
b.spines["bottom"].set_color(GRID)
b.tick_params(colors=MUTED)
b.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=2, fontsize=8.5)
fig.savefig(sys.argv[2], dpi=150, facecolor="white")
print("wrote", sys.argv[2])
