"""Draw the two figures of the fair-value note from the saved tables.

usage: figures.py            (reads ../results/*.csv, writes research/plots/fair-value/look-ahead.png and follow.png)
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import HERE, RESULTS

OUT = os.path.join(HERE, "..", "..", "..", "plots", "fair-value")
os.makedirs(OUT, exist_ok=True)
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#9c9c9c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white"})


def look_ahead():
    H = pd.read_csv(f"{RESULTS}/horizons.csv")
    series = [("B29", "spot", BLUE, "B29, crops: flat after 20"), ("B04", "spot", ORANGE, "B04, crops: flat after 50"),
              ("B16", "spot", AQUA, "B16, crops: flat after 100"), ("B45", "spot", YELLOW, "B45, crops: flat after 200"),
              ("B47", "futures", MAGENTA, "B47, futures: still rising at 1,000"),
              ("B07", "spot", GREY, "B07, crops (a big taker): nothing")]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), sharey=True)
    for ax, block in zip(axes, ("22-29", "30-36")):
        for bot, kind, colour, label in series:
            g = H[(H.bot == bot) & (H.kind == kind) & (H.days == block) & (H.horizon <= 2000)]
            ax.plot(g.horizon, g["mean"], color=colour, lw=2, solid_capstyle="round", label=label)
            ax.plot(g.horizon.iloc[-1], g["mean"].iloc[-1], "o", ms=7, color=colour, mec="white", mew=2)
            ax.annotate(bot, (g.horizon.iloc[-1], g["mean"].iloc[-1]), xytext=(8, -3), textcoords="offset points",
                        color=INK, fontsize=9)
        ax.set_xscale("log")
        ax.set_xticks([1, 5, 20, 50, 100, 200, 500, 1000, 2000])
        ax.set_xticklabels(["1", "5", "20", "50", "100", "200", "500", "1,000", "2,000"])
        ax.set_xlim(1, 3600)
        ax.set_title(f"Days {block}", loc="left", fontsize=11, color=INK)
        ax.set_xlabel("Ticks after the bot traded with our quote (log scale)")
    axes[0].set_ylabel("Mean price move in the bot's direction (points)")
    axes[0].legend(frameon=False, loc="upper left", fontsize=9)
    fig.suptitle("Five bots trade on the price a fixed number of ticks ahead: the price moves their way, then stops",
                 x=0.01, ha="left", fontsize=13, color=INK)
    fig.text(0.01, 0.005, "Fills a quoting trader received in saved official backtests, bot-only days. Mid price at the "
             "fill tick is the starting point, so no spread is included.", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(f"{OUT}/look-ahead.png", dpi=160)


def follow():
    P = pd.read_csv(f"{RESULTS}/follow-per-day.csv")
    C = pd.read_csv(f"{RESULTS}/follow-controls.csv").set_index("variant")
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
    ax = axes[0]
    legs = [("futures", MAGENTA, "Futures (follow B47)"), ("basket", AQUA, "Basket (follow B45)"),
            ("spot", YELLOW, "Crops (follow B45)")]
    x = range(len(P))
    pos, neg = [0.0] * len(P), [0.0] * len(P)
    for leg, colour, label in legs:
        v = P[leg] / 1000
        bottoms = [pos[i] if v[i] >= 0 else neg[i] for i in x]
        ax.bar(x, v, bottom=bottoms, width=0.62, color=colour, edgecolor="white", linewidth=1.5, label=label)
        for i in x:
            if v[i] >= 0:
                pos[i] += v[i]
            else:
                neg[i] += v[i]
    for i in x:
        ax.annotate(f"{P.total[i] / 1000:.0f}", (i, pos[i]), xytext=(0, 3), textcoords="offset points", ha="center",
                    fontsize=8.5, color=INK)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.axvline(7.5, color=GRID, lw=1)
    ax.set_xticks(list(x)); ax.set_xticklabels(P.day)
    ax.set_xlabel("Bot-only day"); ax.set_ylabel("Paper profit (thousands)")
    ax.set_title("Per day, by leg (number on top: the day's total)", loc="left", fontsize=11, color=INK)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    ax.grid(axis="x", visible=False)

    ax = axes[1]
    rows = [("rule v0", "Hear every fill (220 a day)"), ("hear 1 fill in 2", "Hear 1 in 2"),
            ("hear 1 fill in 4", "Hear 1 in 4"),
            ("hear 1 fill in 5 (Day 37's rate: 41 heard against 220)", "Hear 1 in 5 (Day 37's rate)"),
            ("hear 1 fill in 10", "Hear 1 in 10")]
    y = list(range(len(rows)))[::-1]
    for (key, label), yy in zip(rows, y):
        a, b = C.loc[key, "total_22-29"] / 1000, C.loc[key, "total_30-36"] / 1000
        ax.barh(yy + 0.19, a, height=0.34, color=BLUE, label="Days 22-29" if yy == y[0] else None)
        ax.barh(yy - 0.19, b, height=0.34, color=ORANGE, label="Days 30-36" if yy == y[0] else None)
        ax.annotate(f"{a:.0f}", (a, yy + 0.19), xytext=(4, -3), textcoords="offset points", fontsize=8.5, color=INK)
        ax.annotate(f"{b:.0f}", (b, yy - 0.19), xytext=(4, -3), textcoords="offset points", fontsize=8.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([r[1] for r in rows], color=INK)
    ax.set_xlabel("Mean paper profit per day (thousands)")
    ax.set_title("Profit depends on how many informed fills we hear", loc="left", fontsize=11, color=INK)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 95)
    fig.suptitle("Following B45 and B47 across each crop, rule fixed before the run: positive on 15 of 15 bot days on paper",
                 x=0.01, ha="left", fontsize=13, color=INK)
    fig.text(0.01, 0.005, "Offline estimate on recorded bot-only days: takes the bots' best quote up to the size shown, one "
             "tick after the fill; futures valued at the exchange's close marks. Not an official backtest.",
             fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(f"{OUT}/follow.png", dpi=160)


def reliability():
    B = pd.read_csv(f"{RESULTS}/reliability-by-day.csv")
    S = pd.read_csv(f"{RESULTS}/reliability-summary.csv")
    L = pd.read_csv(f"{RESULTS}/reliability-day37.csv")
    panels = [("B45", "spot", 200, "B45 in crops, 200 ticks after its trade"), ("B45", "basket", 200, "B45 in the basket, 200 ticks after"),
              ("B29", "spot", 20, "B29 in crops, 20 ticks after its trade"), ("B29", "basket", 20, "B29 in the basket, 20 ticks after")]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2))
    for ax, (bot, fam, h, title) in zip(axes.ravel(), panels):
        g = B[(B.bot == bot) & (B.family == fam) & (B.horizon == h)].reset_index(drop=True)
        s = S[(S.bot == bot) & (S.family == fam) & (S.horizon == h)].iloc[0]
        x = list(range(len(g)))
        ax.errorbar(x, g["mean"], yerr=[g["mean"] - g.lo95, g.hi95 - g["mean"]], fmt="o", ms=6, color=BLUE, ecolor=BLUE,
                    elinewidth=1.6, capsize=0, mec="white", mew=1.2, label="Bot-only day: mean and 95% interval")
        l = L[(L.name == bot) & (L.family == fam) & (L.horizon == h)].iloc[0]
        x37 = len(g) + 0.6
        ax.errorbar([x37], [l["mean"]], yerr=[[l["mean"] - l.lo95], [l.hi95 - l["mean"]]], fmt="o", ms=6, color=ORANGE,
                    ecolor=ORANGE, elinewidth=1.6, capsize=0, mec="white", mew=1.2, label="Day 37, live")
        ax.annotate(f"{int(l.n)} fills", (x37, l.hi95), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=8.5, color=INK)
        ax.axhline(0, color=MUTED, lw=0.9)
        up, down = (0, 3), (0, -11)
        ax.axhline(s.half_spread, color=GREY, lw=1.2)
        ax.annotate(f"half-spread {s.half_spread:.1f}", (len(g) + 1.25, s.half_spread), textcoords="offset points",
                    xytext=up if s.half_spread > s.null_max else down, ha="right", fontsize=8.5, color=MUTED)
        ax.axhline(s.null_max, color=GREY, lw=1.2, ls=(0, (1, 2)))
        ax.annotate(f"highest of 2,000 shuffled-name means {s.null_max:.1f}", (-0.4, s.null_max), textcoords="offset points",
                    xytext=down if s.half_spread > s.null_max else up, ha="left", fontsize=8.5, color=MUTED)
        ax.set_xticks(x + [x37]); ax.set_xticklabels(list(g.day) + ["37"])
        ax.set_xlim(-0.6, len(g) + 1.3)
        ax.set_title(f"{title}: {s['mean']:+.1f} a fill, right {100 * s.share_its_way:.0f}% of the time", loc="left", fontsize=10.5, color=INK)
        ax.grid(axis="x", visible=False)
    for ax in axes[1]:
        ax.set_xlabel("Day")
    for ax in axes[:, 0]:
        ax.set_ylabel("Price move the bot's way (points)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper left", fontsize=9.5, ncol=2, bbox_to_anchor=(0.005, 0.945))
    fig.suptitle("B45 and B29 lead the price on every one of 15 bot-only days; on the live day they point the same way with few fills",
                 x=0.01, ha="left", fontsize=13, color=INK)
    fig.text(0.01, 0.005, "Fills from saved official backtests (days 22-36) and our live Day 37 fills. Mid at the fill tick is the "
             "starting point. The dotted line is the best a randomly chosen name achieved on the same fills.", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.025, 1, 0.915))
    fig.savefig(f"{OUT}/reliability.png", dpi=160)


if __name__ == "__main__":
    look_ahead()
    follow()
    reliability()
