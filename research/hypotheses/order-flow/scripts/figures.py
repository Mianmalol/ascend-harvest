"""Draw the five order-flow figures from results/*.csv into research/plots/order-flow/.

usage: python3 figures.py [OUTDIR]
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "plots", "order-flow")
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]          # fixed categorical order, validated for light surfaces
C5 = "#ee7fac"                                            # fifth slot of the same order, validated with the four above
NAMES = {"CARROT": "CARROT", "POTATO": "POTATO", "BROCCOLI": "BROCCOLI", "VEGGIE_BASKET": "Basket"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200})


def event_study():
    d = pd.read_csv(os.path.join(RES, "event-study.csv"))
    d = d[d.ticks_after_print >= 0]
    order = ["VEGGIE_BASKET", "CARROT", "POTATO", "BROCCOLI"]
    samples = ["bot days 22-36", "Round 1 player days", "Round 2 player days"]
    fig, axes = plt.subplots(1, 4, figsize=(13, 4.2))
    for ax, prod in zip(axes, order):
        g = d[d["product"] == prod]
        half = g.mean_half_spread.mean()
        ax.axhline(half, color=MUTED, lw=1, ls=(0, (4, 3)))
        ax.text(200, half, f"half-spread {half:.1f}", color=MUTED, fontsize=8.5, va="bottom", ha="right")
        for s, c in zip(samples, C):
            h = g[g["sample"] == s].sort_values("ticks_after_print")
            ax.plot(h.ticks_after_print, h.mean_move_in_taker_direction, color=c, lw=2, solid_capstyle="round",
                    label=s if prod == order[0] else None)
            last = h.iloc[-1]
            ax.annotate(f"{last.mean_move_in_taker_direction:+.1f}", (last.ticks_after_print, last.mean_move_in_taker_direction),
                        xytext=(4, 0), textcoords="offset points", fontsize=8.5, va="center", color=INK)
        ax.set_title(NAMES[prod], loc="left", fontsize=11, color=INK)
        ax.set_xlim(0, 232)
        ax.set_ylim(bottom=0)
        ax.set_xticks([0, 50, 100, 150, 200])
        ax.set_xlabel("ticks after the print")
    axes[0].set_ylabel("fair value move in the taker's direction")
    fig.legend(loc="lower left", bbox_to_anchor=(0.05, 0.0), ncol=3, fontsize=9.5, handlelength=1.6)
    fig.suptitle("After a print at the bots' quotes the fair keeps moving the taker's way, far more on player days", x=0.05, ha="left", fontsize=12.5)
    fig.subplots_adjust(left=0.05, right=0.97, top=0.84, bottom=0.24, wspace=0.3)
    fig.savefig(os.path.join(OUT, "event-study.png"))


def flow_signal():
    d = pd.read_csv(os.path.join(RES, "flow-signal.csv"))
    prods = ["CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET"]
    samples = list(dict.fromkeys(d["sample"]))
    fig, ax = plt.subplots(figsize=(9.6, 4.1))
    w = 0.19
    for j, (s, c) in enumerate(zip(samples, C)):
        v = [float(d[(d["product"] == p) & (d["sample"] == s)].corr_full_forecast.iloc[0]) for p in prods]
        xs = [i + (j - 1.5) * (w + 0.015) for i in range(len(prods))]
        ax.bar(xs, v, width=w, color=c, label=s, linewidth=0)
        for x, val in zip(xs, v):
            ax.text(x, val + 0.005, f"{val:.2f}", ha="center", va="bottom", fontsize=8.5, color=INK)
    ax.set_xticks(range(len(prods)))
    ax.set_xticklabels([NAMES[p] for p in prods], color=INK)
    ax.set_ylabel("correlation with the fair's next 50-tick change")
    ax.set_ylim(0, 0.31)
    ax.grid(axis="x", visible=False)
    fig.legend(loc="upper left", bbox_to_anchor=(0.07, 0.9), ncol=4, fontsize=9.5)
    fig.suptitle("A drift forecast fitted on bot days 22-29 holds on later bot days and is stronger on player days", x=0.08, ha="left", fontsize=12)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.8, bottom=0.1)
    fig.savefig(os.path.join(OUT, "flow-signal.png"))


def replays():
    d = pd.read_csv(os.path.join(RES, "replays.csv"))
    traders = [("hybrid_v2", "hybrid v2"), ("options_v1_fast", "options v1 fast (live entry)"), ("flow_v1", "flow v1")]
    groups = [("Bot days 22-36\n(15 days, no other players)", 3), ("Round 1 player days\n(days 1-3)", 1), ("Round 2 player days\n(days 19-21)", 2)]
    fig, ax = plt.subplots(figsize=(9.6, 4.6))
    w = 0.24
    for j, ((key, label), c) in enumerate(zip(traders, C)):
        for i, (_, rnd) in enumerate(groups):
            g = d[(d.trader == key) & (d["round"] == rnd)]
            per = g.groupby("fills").pnl.sum() / g.day.nunique() / 1000
            x = i + (j - 1) * (w + 0.02)
            ax.bar(x, per["us"], width=w, color=c, linewidth=0, label=label if i == 0 else None)
            lo, hi = per.min(), per.max()
            if len(per) > 1:
                ax.plot([x, x], [lo, hi], color=INK, lw=1.2)
                ax.plot([x - 0.04, x + 0.04], [lo, lo], color=INK, lw=1.2)
                ax.plot([x - 0.04, x + 0.04], [hi, hi], color=INK, lw=1.2)
            top = max(hi, 0)
            ax.text(x, top + 2.5, f"{per['us']:+.0f}k", ha="center", va="bottom", fontsize=9, color=INK)
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g for g, _ in groups], color=INK)
    ax.set_ylabel("replay P&L per day (thousands)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", fontsize=9.5)
    ax.set_title("Local replay: flow v1 gives up a little on bot days and stops losing on player days", loc="left", fontsize=12)
    ax.text(0.0, -0.2, "Bars: our quote fills first at a shared price. Whiskers: range over the three fill assumptions (player days only).",
            transform=ax.transAxes, fontsize=8.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "replay-pnl.png"))


def demand():
    d = pd.read_csv(os.path.join(RES, "probe-demand-day36.csv"))
    d = d[d.quote_ticks >= 600]
    prods = ["CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    for prod, c in zip(prods, C):
        g = d[d["product"] == prod].sort_values("distance_from_fair")
        day = g.lots_per_tick * g.distance_from_fair * 20000 / 1000
        for ax, y in zip(axes, (g.lots_per_tick, day)):
            ax.plot(g.distance_from_fair, y, color=c, lw=2, marker="o", ms=4.5, mec="white", mew=0.8, label=NAMES[prod])
    axes[0].set_ylabel("lots the bots traded with our quote, per tick and side")
    axes[1].set_ylabel("spread earned per day if alone (thousands)")
    axes[0].set_title("How much the bots trade at each quote distance", loc="left", fontsize=11, color=INK)
    axes[1].set_title("What that is worth with no competitor", loc="left", fontsize=11, color=INK)
    for ax in axes:
        ax.set_xlabel("distance of our quote from fair value")
        ax.set_ylim(bottom=0)
        ax.set_xlim(0, 3.4)
    axes[0].legend(loc="lower left", fontsize=9.5, ncol=2)
    fig.suptitle("Official probe, day 36: the bots' takers do not care about price until the quote is about 1.5 from fair", x=0.06, ha="left", fontsize=12.5)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.82, bottom=0.13, wspace=0.2)
    fig.savefig(os.path.join(OUT, "demand-curve.png"))


def models():
    """Every model on every test day: official bot-only backtests (days 22-36) and the local player-day replay."""
    d = pd.read_csv(os.path.join(RES, "models-by-day.csv"))
    order = [("speed", "speed.py", C[3]), ("hybrid_v2", "hybrid v2", C[0]), ("options_v1", "options v1 / v1 fast", C[1]),
             ("flow_v1", "flow v1", C[2]), ("flow_v2", "flow v2 (live)", C5)]         # a model keeps its colour when another is added
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.6, 1]})
    off = d[d.source == "official"]
    ends = []
    for key, label, c in order:
        g = off[off.trader == key].sort_values("day")
        top = key == "flow_v2"
        ax.plot(g.day, g.pnl / 1000, color=c, lw=2.6 if top else 1.8, marker="o", ms=5 if top else 4, mec="white", mew=0.8,
                label=label, zorder=3 if top else 2)
        ends.append([g.pnl.sum(), g.pnl.iloc[-1] / 1000, f"{label.split(' (')[0].split(' /')[0]}  {g.pnl.sum() / 1e6:.2f}M"])
    ends.sort()                                         # lowest 15-day total at the bottom
    for i in range(1, len(ends)):                       # keep the end labels apart
        ends[i][1] = max(ends[i][1], ends[i - 1][1] + 8)
    for _, y, text in ends:
        ax.text(36.35, y, text, fontsize=9, va="center", color=INK)
    ax.text(36.35, ends[-1][1] + 10, "15-day total", fontsize=8.5, va="center", color=MUTED)
    ax.set_xlim(21.5, 39.7)
    ax.set_xticks(range(22, 37))
    ax.set_ylim(0, 175)
    ax.set_xlabel("day")
    ax.set_ylabel("P&L per day (thousands)")
    ax.set_title("Official exchange backtests, bots only", loc="left", fontsize=11, color=INK)
    ax.grid(axis="x", visible=False)

    rep = d[d.source == "replay"]
    days = [1, 2, 3, 19, 20, 21]
    pos = {day: i + (0.6 if day >= 19 else 0) for i, day in enumerate(days)}
    w = 0.15
    for j, (key, label, c) in enumerate(order):
        for day in days:
            g = rep[(rep.trader == key) & (rep.day == day)].set_index("fills").pnl / 1000
            x = pos[day] + (j - (len(order) - 1) / 2) * w
            bx.plot([x, x], [g.min(), g.max()], color=c, lw=2.2, solid_capstyle="round", zorder=2)
            bx.plot([x], [g["inside"]], marker="o", ms=7, color=c, mec="white", mew=1.0, zorder=3)
    bx.axhline(0, color=MUTED, lw=1)
    bx.set_xticks([pos[day] for day in days])
    bx.set_xticklabels([f"day {day}" for day in days])
    bx.text(pos[2], -0.13, "Round 1: spot only", transform=bx.get_xaxis_transform(), ha="center", fontsize=9.5, color=MUTED)
    bx.text(pos[20], -0.13, "Round 2: spot and options", transform=bx.get_xaxis_transform(), ha="center", fontsize=9.5, color=MUTED)
    bx.set_title("Local replay of days with real players (not official)", loc="left", fontsize=11, color=INK)
    bx.set_ylabel("replay P&L per day (thousands)")
    bx.grid(axis="x", visible=False)
    fig.text(0.05, 0.05, "Right panel. Dot: conservative fill assumption (prints at the bots' quotes never reach us). Line: range over three fill assumptions.\n"
             "speed.py and hybrid v2 differ only in futures, which those days did not have, so they coincide. "
             "Round 1's extra product is removed for the three older models, which raise an error on it.\n"
             "Flow v1's settings were chosen with these six days visible. Flow v2 is flow v1 with one new basket rule: the idea came from these six days, "
             "its one threshold from bot days 22 to 29.",
             fontsize=8.5, color=MUTED, va="center", linespacing=1.5)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.045, 0.925), ncol=5, fontsize=10, handlelength=1.8)
    fig.suptitle("Flow v2 against flow v1 and the earlier models on every test day", x=0.05, ha="left", fontsize=13.5)
    fig.subplots_adjust(left=0.05, right=0.985, top=0.8, bottom=0.23, wspace=0.16)
    fig.savefig(os.path.join(OUT, "models-by-day.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (event_study, flow_signal, replays, demand, models):
        try:
            fn()
        except FileNotFoundError as exc:
            print("skipped", fn.__name__, exc)
