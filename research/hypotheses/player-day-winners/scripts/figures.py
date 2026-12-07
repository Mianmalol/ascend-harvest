"""Draw this topic's figures from results/*.csv into research/plots/player-day-winners/.

usage: python3 figures.py [OUTDIR]
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "plots", "player-day-winners")
FLOW = os.path.join(HERE, "..", "..", "order-flow", "results", "replays.csv")
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]          # fixed categorical order, validated for light surfaces
DAYS = [1, 2, 3, 19, 20, 21]
POS = {day: i + (0.6 if day >= 19 else 0) for i, day in enumerate(DAYS)}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200})


def day_axis(ax, y=-0.12):
    ax.set_xticks([POS[d] for d in DAYS])
    ax.set_xticklabels([f"day {d}" for d in DAYS])
    ax.text(POS[2], y, "Round 1", transform=ax.get_xaxis_transform(), ha="center", fontsize=9.5, color=MUTED)
    ax.text(POS[20], y, "Round 2", transform=ax.get_xaxis_transform(), ha="center", fontsize=9.5, color=MUTED)
    ax.grid(axis="x", visible=False)
    ax.axhline(0, color=MUTED, lw=1)


def bars(ax, series, w=0.26, pad=2.5):
    n = len(series)
    for j, (label, vals, c) in enumerate(series):
        xs = [POS[d] + (j - (n - 1) / 2) * w for d in DAYS]
        ax.bar(xs, vals, width=w - 0.03, color=c, label=label, zorder=2)
        for x, v in zip(xs, vals):
            ax.text(x, v + (pad if v >= 0 else -pad), f"{v:+.0f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8, color=INK)


def who_wins():
    d = pd.read_csv(os.path.join(RES, "money-flow-spot.csv"))
    d = d[d.day.isin(DAYS)]
    touch = d[d["where"] == "at the bots' quotes"]
    basket = touch[touch["product"] == "VEGGIE_BASKET"].set_index("day").payer_pnl_200 / 1000
    crops = touch[touch["product"] != "VEGGIE_BASKET"].groupby("day").payer_pnl_200.sum() / 1000
    resting = -d[d["where"] != "at the bots' quotes"].groupby("day").payer_pnl_200.sum() / 1000
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    bars(ax, [("Took the bots' basket quotes", [basket[x] for x in DAYS], C[0]),
              ("Took the bots' crop quotes", [crops[x] for x in DAYS], C[1]),
              ("Resting side of prints inside the spread", [resting[x] for x in DAYS], C[3])])
    day_axis(ax)
    ax.set_ylabel("profit of the group, thousands per day")
    ax.set_ylim(-125, 160)
    ax.legend(loc="upper left", ncol=1, fontsize=9.5)
    ax.set_title("On player days the side that crosses the spread wins, most of all in the basket", loc="left", fontsize=12, color=INK)
    fig.text(0.01, 0.005, "Four spot products. Each print is marked at the two-level fair 200 ticks later; takers' figures are after the spread they paid.\n"
             "Resting side = whoever was hit or lifted inside the bots' spread (players' quotes), measured against the fair at the time of the print.",
             fontsize=8.5, color=MUTED, va="bottom")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(OUT, "who-wins.png"))


def follower():
    d = pd.read_csv(os.path.join(RES, "follower-sim.csv"))
    full = d[d.variant == "basket, score 2.0"].set_index("day").pnl / 1000
    slow = d[d.variant == "basket, score 2.0, losing every race"].set_index("day").pnl / 1000
    r = pd.read_csv(FLOW)
    flow = r[(r.trader == "flow_v1") & (r.fills == "inside")].set_index("day").pnl / 1000
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.7, 1]})
    bars(ax, [("Basket follower, simulated", [full[x] for x in DAYS], C[0]),
              ("Same, losing every race for the bots' quote", [slow[x] for x in DAYS], C[2]),
              ("Flow v1, all products, replay", [flow[x] for x in DAYS], C[1])], pad=0.4)
    day_axis(ax)
    ax.text(POS[2], 0.94, "threshold picked here", transform=ax.get_xaxis_transform(), ha="center", fontsize=9, color=MUTED)
    ax.text(POS[20], 0.94, "scored once, threshold frozen", transform=ax.get_xaxis_transform(), ha="center", fontsize=9, color=MUTED)
    ax.set_ylabel("P&L, thousands per day")
    ax.set_ylim(-8, 34)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=3, fontsize=9, columnspacing=1.2, handlelength=1.4)
    ax.set_title("Player days: 30 baskets taken with the flow earn more than all of flow v1's quoting", loc="left", fontsize=11.5, color=INK, pad=30)
    bot = full[[x for x in range(22, 37)]]
    bx.bar(range(22, 37), bot.values, color=C[0], width=0.7, zorder=2)
    bx.axhline(0, color=MUTED, lw=1)
    bx.axhline(bot.mean(), color=INK, lw=1, ls=(0, (4, 3)))
    bx.text(31, bot.mean() + 0.3, f"mean {bot.mean():+.1f}", fontsize=9, va="bottom", ha="center", color=INK)
    bx.set_xticks(range(22, 37, 2))
    bx.set_xlabel("day")
    bx.grid(axis="x", visible=False)
    bx.set_title("Bot-only days: about nothing", loc="left", fontsize=11.5, color=INK, pad=30)
    fig.text(0.01, 0.005, "Research simulation against the recorded bot quotes: at a basket flow score of 2 or more hold +30, at -2 or less hold -30. "
             "It does not model our own effect on prices.\nGreen bars: on any tick where the tape shows another taker at the same quote, we get only what they left. "
             "Flow v1's bars are its replay under the 'inside only' fill assumption.", fontsize=8.5, color=MUTED, va="bottom")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(OUT, "follower-sim.png"))


def spread_to_move():
    d = pd.read_csv(os.path.join(RES, "spread-to-move.csv")).sort_values("half_spread_over_move_50")
    names = {"VEGGIE_BASKET": "Basket"}
    fig, ax = plt.subplots(figsize=(9, 4.8))
    labels = [names.get(f, f.title().replace("Carrot", "CARROT").replace("Potato", "POTATO").replace("Broccoli", "BROCCOLI")) for f in d.family]
    cols = [C[0] if f == "VEGGIE_BASKET" else "#b9c3cf" for f in d.family]
    ax.barh(labels[::-1], d.half_spread_over_move_50.values[::-1], color=cols[::-1], height=0.62, zorder=2)
    for i, (v, hs, sd) in enumerate(zip(d.half_spread_over_move_50.values[::-1], d.half_spread.values[::-1], d.move_sd_50.values[::-1])):
        ax.text(v + 0.012, i, f"{v:.2f}   (half-spread {hs:.1f}, typical 50-tick move {sd:.1f})", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, 1.5)
    ax.set_xlabel("half-spread divided by the typical 50-tick price move")
    ax.grid(axis="y", visible=False)
    ax.set_title("The basket is the cheapest product to cross: its spread is small next to how far it moves", loc="left", fontsize=11.5, color=INK)
    fig.text(0.01, 0.005, "Bot-only days 34-36 (the 65-product days). Typical move = standard deviation of the 50-tick change of the two-level fair.\n"
             "The same exposure bought through the crops (2 CARROT + 3 POTATO + 1 BROCCOLI) costs a half-spread of 15.5 against the basket's 6.0.",
             fontsize=8.5, color=MUTED, va="bottom")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(os.path.join(OUT, "spread-to-move.png"))


def cpu():
    d = pd.read_csv(os.path.join(RES, "cpu-by-family.csv")).set_index("case").local_cpu_us
    spot = d["spot only"]
    fut = d["without options"] - spot
    opt = d["all 65 products"] - d["without options"]
    fig, ax = plt.subplots(figsize=(9.5, 3.4))
    left = 0
    for label, v, c in (("spot crops and basket (4)", spot, C[0]), ("futures (15)", fut, C[2]), ("options (46)", opt, C[1])):
        ax.barh(["flow v1 today"], [v], left=left, color=c, height=0.5, edgecolor="white", linewidth=2, label=label, zorder=2)
        ax.text(left + v / 2, 0, f"{v:.0f}", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
        left += v
    ax.set_xlabel("local CPU per call, microseconds (the exchange measured about 100 for the same code)")
    ax.set_xlim(0, 105)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=3, fontsize=9.5)
    ax.set_title("Half of flow v1's time goes to options, a third to futures", loc="left", fontsize=11.5, color=INK, pad=34)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "cpu-by-family.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in (who_wins, follower, spread_to_move, cpu):
        f()
        plt.close("all")
