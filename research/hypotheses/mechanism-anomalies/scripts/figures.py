"""Draw the mechanism-anomaly figures from results/*.csv into research/plots/mechanism-anomalies/.

usage: python3 figures.py [OUTDIR]
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "plots", "mechanism-anomalies")
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]          # fixed categorical order, validated for light surfaces
NAMES = {"VEGGIE_BASKET": "Basket", "CARROT": "CARROT", "POTATO": "POTATO", "BROCCOLI": "BROCCOLI"}
ORDER = ["VEGGIE_BASKET", "CARROT", "POTATO", "BROCCOLI"]
D1 = "days 22-29"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200})


def quotes():
    """Spread and size of each quote level, and print sizes on the tape: flat tops where a naive model has one value."""
    q = pd.read_csv(os.path.join(RES, "quote-structure.csv"))
    q = q[q["sample"] == D1]
    tp = pd.read_csv(os.path.join(RES, "tape-sizes.csv"))
    tp = tp[tp["sample"] == D1]
    fig, axes = plt.subplots(3, 4, figsize=(13.5, 8.6))
    for j, p in enumerate(ORDER):
        for i, kind in enumerate(("spread", "size")):
            ax = axes[i, j]
            for lvl, c in ((1, C[0]), (2, C[1])):
                g = q[(q["product"] == p) & (q.kind == kind) & (q.level == lvl) & (q.share >= 0.004)]
                ax.bar(g.value, g.share * 100, width=0.82, color=c, label=f"{'inner' if lvl == 1 else 'outer'} quote" if (i, j) == (0, 0) else None)
            ax.set_title(f"{NAMES[p]}: {'bid-to-ask width' if kind == 'spread' else 'lots shown per quote'}", loc="left", fontsize=10, color=INK)
            ax.grid(axis="x", visible=False)
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True, nbins=7))
            if j == 0:
                ax.set_ylabel("share of ticks (%)")
        ax = axes[2, j]
        g = tp[(tp["product"] == p) & (tp.value <= 16)]
        ax.bar(g.value, g.share * 100, width=0.82, color=C[2], label="prints" if j == 0 else None)
        ax.set_title(f"{NAMES[p]}: lots per trade on the tape", loc="left", fontsize=10, color=INK)
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("lots")
        if j == 0:
            ax.set_ylabel("share of trades (%)")
    h1, l1 = axes[0, 0].get_legend_handles_labels()
    h2, l2 = axes[2, 0].get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.045, 0.945), ncol=3, fontsize=10, handlelength=1.4)
    fig.suptitle("The bots draw their quote widths and sizes from flat ranges, and each taker has its own size range", x=0.05, ha="left", fontsize=13)
    fig.text(0.05, 0.015, "Bot days 22 to 29. A naive model has one width and one size per product. Instead every width in a range is equally likely, and half as likely at the two ends,\n"
             "which is the mark of a width drawn evenly from a continuous range and then rounded. The two quote levels show sizes from two separate flat ranges (orange is drawn in front where they overlap).\n"
             "Trade sizes step down in stairs, as a mix of takers with different maximum sizes would.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.87, bottom=0.15, wspace=0.18, hspace=0.42)
    fig.savefig(os.path.join(OUT, "quotes-and-sizes.png"))


def jumps():
    """One-tick changes against a normal curve, and what is left of a BROCCOLI jump later."""
    t = pd.read_csv(os.path.join(RES, "tick-changes.csv"))
    t = t[t["sample"] == D1]
    d = pd.read_csv(os.path.join(RES, "jump-decay.csv"))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.25, 1]})
    for p, c in (("CARROT", C[0]), ("BROCCOLI", C[1])):
        g = t[t["product"] == p]
        ax.plot(g.change, g.ticks, ls="none", marker="o", ms=4.5, color=c, mec="white", mew=0.5, label=p, zorder=3)
        sd, n = g.robust_sd.iloc[0], g.total.iloc[0]
        x = np.linspace(-45, 45, 2001)
        ax.plot(x, n * 0.25 * np.exp(-x * x / (2 * sd * sd)) / (sd * np.sqrt(2 * np.pi)), color=c, lw=1.4, alpha=0.6)
    ax.set_yscale("log")
    ax.set_ylim(0.6, 40000)
    ax.set_xlim(-45, 45)
    ax.set_xlabel("change in fair value from one tick to the next")
    ax.set_ylabel("number of ticks (log scale)")
    ax.set_title("One-tick price changes; lines are the normal curve each product would follow", loc="left", fontsize=11, color=INK)
    j = pd.read_csv(os.path.join(RES, "jumps.csv"))
    ax.annotate(f"{len(j)} BROCCOLI jumps of {j.change.abs().min():.0f} to {j.change.abs().max():.0f}\nin 15 days, about 7 a day\n(the dots here are days 22 to 29);\nnone in CARROT or POTATO", (27, 3), xytext=(6, 500), fontsize=9.5, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.legend(loc="upper left", fontsize=10, handletextpad=0.3)
    for s, c in (("days 22-29", C[0]), ("days 30-36", C[1])):
        g = d[(d["sample"] == s) & (d.ticks_after <= 400)]
        bx.fill_between(g.ticks_after, (g.share_remaining - g.standard_error) * 100, (g.share_remaining + g.standard_error) * 100, color=c, alpha=0.14, lw=0)
        bx.plot(g.ticks_after, g.share_remaining * 100, color=c, lw=2, marker="o", ms=5, mec="white", mew=0.8, label=f"{s} ({g.jumps.iloc[0]} jumps)")
        last = g.iloc[-1]
        bx.annotate(f"{last.share_remaining * 100:.0f}%", (last.ticks_after, last.share_remaining * 100), xytext=(6, 0), textcoords="offset points", fontsize=9, va="center")
    bx.axhline(100, color=MUTED, lw=1, ls=(0, (4, 3)))
    bx.text(400, 101.5, "a jump that simply stays", fontsize=8.5, color=MUTED, ha="right")
    bx.set_xscale("log")
    bx.set_xticks([1, 5, 10, 20, 50, 100, 200, 400])
    bx.set_xticklabels(["1", "5", "10", "20", "50", "100", "200", "400"])
    bx.set_xlim(0.85, 560)
    bx.set_ylim(40, 110)
    bx.set_xlabel("ticks after the jump (log scale)")
    bx.set_ylabel("share of the jump still in the price (%)")
    bx.set_title("After a BROCCOLI jump part of it fades (band: one standard error)", loc="left", fontsize=11, color=INK)
    bx.legend(loc="lower left", fontsize=9.5)
    fig.suptitle("BROCCOLI's price jumps, and about a seventh of each jump is given back within 50 ticks", x=0.05, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.06, right=0.985, top=0.84, bottom=0.12, wspace=0.17)
    fig.savefig(os.path.join(OUT, "broccoli-jumps.png"))


def bots():
    """Price move after each bot's trade, in the bot's direction: most takers know nothing, a few trade ahead of moves."""
    b = pd.read_csv(os.path.join(RES, "bot-markouts.csv"))
    crops = b[b["product"].isin(["CARROT", "POTATO", "BROCCOLI"]) & ~b.bot.isin(["B33", "B76", "B78", "B26"])]
    rows = []
    for bot, g in crops.groupby("bot"):
        w = g.lots / g.lots.sum()
        rows.append((bot, g.lots.sum() / 8, (w * g.move_100).sum(), np.sqrt(((w * g.se_move_100) ** 2).sum()), (w * g.move_500).sum(), np.sqrt(((w * g.se_move_500) ** 2).sum())))
    r = pd.DataFrame(rows, columns=["bot", "lots_day", "m100", "se100", "m500", "se500"]).sort_values("m100")
    informed = {"B04", "B16", "B29", "B45"}
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.5, 5.4), gridspec_kw={"width_ratios": [1, 1.1]})
    y = np.arange(len(r))
    col = [C[1] if x in informed else C[0] for x in r.bot]
    ax.barh(y, r.m100, xerr=r.se100, color=col, height=0.62, error_kw=dict(ecolor=INK, lw=1, capsize=2.5))
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{x}  ({l:,.0f} lots a day)" for x, l in zip(r.bot, r.lots_day)])
    for yi, v, s in zip(y, r.m100, r.se100):
        ax.text(v + (s + 0.08) * (1 if v >= 0 else -1), yi, f"{v:+.1f}", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.set_xlim(-1.6, 3.9)
    ax.set_xlabel("price move in the bot's direction 100 ticks after it trades with us (per lot)")
    ax.set_title("The three crops: bots that take our quotes", loc="left", fontsize=11, color=INK)
    ax.grid(axis="y", visible=False)
    hs = [5, 20, 100, 500]
    v = b[b["product"] == "VEGGIE_BASKET"].set_index("bot")
    for bot, c, lab in (("B45", C[1], "B45"), ("B29", C[3], "B29"), ("B16", C[2], "B16"), ("B04", C[4], "B04")):
        vals = [v.loc[bot, f"move_{h}"] for h in hs]
        bx.plot(range(4), vals, color=c, lw=2, marker="o", ms=5.5, mec="white", mew=0.8)
        bx.text(3.08, vals[-1], lab, color=INK, fontsize=9, va="center")
    noise = v.loc[["B07", "B13", "B21", "B38"]]
    w = noise.lots / noise.lots.sum()
    vals = [(w * noise[f"move_{h}"]).sum() for h in hs]
    bx.plot(range(4), vals, color=C[0], lw=2.6, marker="o", ms=6, mec="white", mew=0.8)
    bx.text(3.08, vals[-1], "B07, B13, B21, B38\n(92% of the lots)", color=INK, fontsize=9, va="center")
    bx.axhline(0, color=MUTED, lw=1)
    bx.axhline(5.9, color=MUTED, lw=1, ls=(0, (4, 3)))
    bx.text(-0.15, 12.6, "dashed: cost of crossing\nthe basket spread once", fontsize=8.5, color=MUTED, va="center")
    bx.set_xticks(range(4))
    bx.set_xticklabels([f"{h} ticks" for h in hs])
    bx.set_xlim(-0.2, 4.15)
    bx.set_xlabel("time after the bot trades with us")
    bx.set_ylabel("basket price move in the bot's direction (per lot)")
    bx.set_title("The basket: the same four bots, by how long after", loc="left", fontsize=11, color=INK)
    bx.grid(axis="x", visible=False)
    fig.suptitle("Every fill names the bot on the other side: four small bots trade ahead of price moves, the big ones do not", x=0.05, ha="left", fontsize=13)
    fig.text(0.05, 0.02, "Official bot-only backtests of days 22 to 29 with flow v1's quotes, 8 days. Orange: bots whose trades were followed by a move their way on 6 to 8 of the 8 days. Blue: no such move.\n"
             "Error bars: one standard error from the eight daily means. Lots a day: what each bot traded against our quotes.\n"
             "Not shown: B33, which trades only at the tick of a BROCCOLI jump (+21 to +25 at once), and the futures bot B47 (+2.0 at 100 ticks, +6.9 at 500).",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.13, right=0.985, top=0.86, bottom=0.24, wspace=0.2)
    fig.savefig(os.path.join(OUT, "bots.png"))


def follow():
    """Paper trade of the follow rule by day (informed names against placebo names), and the per-lot result by bot."""
    d = pd.read_csv(os.path.join(RES, "bot-paper.csv"))
    f = pd.read_csv(os.path.join(RES, "bot-follow.csv"))
    v = d[d["product"] == "VEGGIE_BASKET"]
    a = v[(v.half_life_ticks == 500) & (v.threshold == 1.5) & (v.bot_set == "informed")].set_index("day").paper_pnl / 1000
    b = v[v.bot_set == "placebo"].set_index("day").paper_pnl / 1000
    days = sorted(a.index)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.45, 1]})
    x = np.arange(len(days))
    ax.bar(x - 0.2, a.reindex(days), 0.36, color=C[1], label="following B04, B16, B29, B45, B47")
    ax.bar(x + 0.2, b.reindex(days), 0.36, color=C[0], label="placebo: following B21, B38, B67")
    ax.axhline(0, color=MUTED, lw=1)
    cut = sum(1 for z in days if z < 30) - 0.5
    if 0 < cut < len(days) - 1:
        ax.axvline(cut, color=MUTED, lw=1, ls=(0, (4, 3)))
        top = max(a.max(), 5) * 1.2
        ax.text(cut - 0.15, top, "rule and names chosen here", ha="right", va="top", fontsize=9, color=MUTED)
        ax.text(cut + 0.15, top, "check: nothing changed", ha="left", va="top", fontsize=9, color=MUTED)
    for sample, lo, hi in (("days 22-29", 22, 29), ("days 30-36", 30, 36)):
        g = a[(a.index >= lo) & (a.index <= hi)]
        h = b[(b.index >= lo) & (b.index <= hi)]
        if len(g):
            xm = np.mean([days.index(z) for z in g.index])
            ax.text(xm, min(b.min(), -5) * 1.13, f"mean {g.mean():+.1f}k a day, {int((g > 0).sum())} of {len(g)} days up\nplacebo {h.mean():+.1f}k",
                    ha="center", va="top", fontsize=9, color=INK, linespacing=1.4)
    ax.set_ylim(min(b.min(), -5) * 1.42, max(a.max(), 5) * 1.5)
    ax.set_xticks(x)
    ax.set_xticklabels([str(z) for z in days])
    ax.set_xlabel("bot-only day")
    ax.set_ylabel("basket paper P&L, thousands")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda t, _: f"{t:+.0f}k" if t else "0"))
    ax.set_title("Holding 30 baskets the way the named bots last traded", loc="left", fontsize=11, color=INK)
    ax.legend(loc="upper left", ncol=2, fontsize=9, borderaxespad=0.2)
    ax.grid(axis="x", visible=False)
    pairs = [("B45", "VEGGIE_BASKET", "B45 basket"), ("B29", "VEGGIE_BASKET", "B29 basket"), ("B45", "POTATO", "B45 POTATO"),
             ("B45", "CARROT", "B45 CARROT"), ("B47", "futures", "B47 futures"), ("B16", "VEGGIE_BASKET", "B16 basket"),
             ("B04", "VEGGIE_BASKET", "B04 basket"), ("B13", "VEGGIE_BASKET", "B13 basket (big taker)"), ("B07", "VEGGIE_BASKET", "B07 basket (big taker)")]
    y = np.arange(len(pairs))[::-1]
    f = f.set_index(["sample", "bot", "product"])
    for yi, (bot, prod, lab) in zip(y, pairs):
        col = C[0] if "big" in lab else C[1]
        vals = [f.follow_after_spread_2000.get((smp, bot, prod), np.nan) for smp in ("days 22-29", "days 30-36")]
        if not np.isnan(vals).any():
            bx.plot(vals, [yi, yi], color=col, lw=2, alpha=0.45, solid_capstyle="round")
        bx.plot(vals[0], yi, "o", ms=9, color=col, mec="white", mew=1)
        if not np.isnan(vals[1]):
            bx.plot(vals[1], yi, "o", ms=9, mfc="white", mec=col, mew=2)
    bx.axvline(0, color=MUTED, lw=1)
    bx.set_yticks(y)
    bx.set_yticklabels([p[2] for p in pairs])
    bx.set_xlabel("per lot, 2,000 ticks after copying the bot at the best quote")
    bx.set_title("Copying one bot, after paying the spread", loc="left", fontsize=11, color=INK)
    bx.plot([], [], "o", ms=8, color=MUTED, mec="white", label="days 22 to 29")
    bx.plot([], [], "o", ms=8, mfc="white", mec=MUTED, mew=2, label="days 30 to 36")
    bx.legend(loc="lower right", fontsize=9)
    bx.grid(axis="y", visible=False)
    fig.suptitle(TITLE_FOLLOW, x=0.05, ha="left", fontsize=13)
    fig.text(0.05, 0.02, "Paper trade inside the official bot-only backtest: a count of the named bots' trades against our quotes (buys minus sells, half-life 500 ticks); beyond 1.5 either way the\n"
             "position is 30 baskets that way, entered at the bots' best quote. No orders were sent. The placebo runs the same rule on three big takers' names (threshold 0.5).\n"
             "Right: orange bots were picked as informed on days 22 to 29; blue are two of the four big takers.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.86, bottom=0.24, wspace=0.42)
    fig.savefig(os.path.join(OUT, "follow-informed.png"))


def live():
    """Day 37, the first live day: who earned, where the volume traded, how one winner timed her trades with us,
    and two facts about prices that the bot-only days alone do not show."""
    ent = pd.read_csv(os.path.join(RES, "day37-entrants.csv"))
    vol = pd.read_csv(os.path.join(RES, "day37-volume.csv"))
    ev = pd.read_csv(os.path.join(RES, "day37-susie-event-study.csv"))
    mk = pd.read_csv(os.path.join(RES, "mark-reopen.csv")).dropna()
    rv = pd.read_csv(os.path.join(RES, "reversal-by-day.csv"))
    label = {"CARROT": "CARROT", "POTATO": "POTATO", "BROCCOLI": "BROCCOLI", "VEGGIE_BASKET": "Basket", "fut_CARROT": "CARROT futures",
             "fut_POTATO": "POTATO futures", "fut_BROCCOLI": "BROCCOLI futures", "opt_CARROT": "CARROT options",
             "opt_POTATO": "POTATO options", "opt_BROCCOLI": "BROCCOLI options"}
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.6))
    # a. result by entrant
    ax = axes[0, 0]
    e = ent.sort_values("day37_pnl")
    ax.barh(e.player, e.day37_pnl / 1000, color=[C[1] if n == "Marco" else C[0] for n in e.player], height=0.62)
    for n, v in zip(e.player, e.day37_pnl / 1000):
        ax.text(v + (4 if v >= 0 else -4), n, f"{v:+.1f}k", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_xlim(-45, 215)
    ax.set_xlabel("Day 37 profit, thousands")
    ax.set_title("a. Day 37 by entrant (we are orange)", loc="left", fontsize=11, color=INK)
    ax.grid(axis="y", visible=False)
    # b. where the volume traded
    ax = axes[0, 1]
    order = list(vol.group)[::-1]
    v = vol.set_index("group").loc[order]
    left = np.zeros(len(v))
    for col, c, lab in (("pct_at_bot_quotes", C[0], "at the bots' quotes"), ("pct_1_inside", C[2], "1 tick inside"),
                        ("pct_2_inside", C[3], "2 ticks inside"), ("pct_3plus_inside", C[1], "3 or more inside")):
        ax.barh([label[g] for g in order], v[col], left=left, color=c, height=0.62, label=lab, edgecolor="white", linewidth=1.5)
        left += v[col].values
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of the day's traded lots (%)")
    ax.set_title("b. Where Day 37's volume traded", loc="left", fontsize=11, color=INK)
    ax.legend(loc="lower center", bbox_to_anchor=(0.42, -0.36), ncol=2, fontsize=9)
    ax.grid(axis="y", visible=False)
    # c. our share
    ax = axes[0, 2]
    share = 100 * v.our_lots / v.lots
    ax.barh([label[g] for g in order], share, color=C[1], height=0.62)
    for g, sh, ours in zip(order, share, v.our_lots):
        ax.text(sh + 0.8, label[g], f"{sh:.0f}%  ({ours:,} lots)", va="center", fontsize=9)
    ax.set_xlim(0, 42)
    ax.set_xlabel("our share of the day's traded lots (%)")
    ax.set_title("c. How much of it we got", loc="left", fontsize=11, color=INK)
    ax.grid(axis="y", visible=False)
    # d. Susie's timing
    ax = axes[1, 0]
    for crop, c in (("BROCCOLI", C[2]), ("CARROT", C[1])):
        g = ev[(ev.crop == crop) & (ev.series == "forward")].sort_values("offset_ticks")
        ax.plot(g.offset_ticks, g.mean_signed_move, color=c, lw=2, label=f"{crop} (price the options follow)")
        ax.text(g.offset_ticks.iloc[-1] + 15, g.mean_signed_move.iloc[-1], crop, color=INK, fontsize=9, va="center")
    ax.axvline(0, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xlim(-1000, 1290)
    ax.set_xlabel("ticks before and after her trade with us")
    ax.set_ylabel("price against the trade price, in her direction")
    ax.set_title("d. Susie's option trades with us: in at the turn", loc="left", fontsize=11, color=INK)
    # e. reopen at the mark
    ax = axes[1, 1]
    for crop, c in (("CARROT", C[1]), ("POTATO", C[0]), ("BROCCOLI", C[2])):
        g = mk[mk.crop == crop]
        ax.plot(g.mark_minus_close_mid, g.next_open_minus_close_mid, "o", ms=8, color=c, mec="white", mew=1, label=crop)
    lim = [-95, 85]
    ax.plot(lim, lim, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel("closing mark minus closing price (far futures)")
    ax.set_ylabel("next day's opening price minus closing price")
    ax.set_title("e. Each morning reopens at last night's mark (bot days)", loc="left", fontsize=11, color=INK)
    ax.legend(loc="upper left", fontsize=9)
    # f. reversal by kind of day
    ax = axes[1, 2]
    kinds = (("bot", "bot days 22-36", C[0]), ("player", "six earlier player days", C[2]), ("day37", "Day 37", C[1]))
    syms = ("BROCCOLI", "CARROT", "POTATO", "VEGGIE_BASKET")
    rng = np.random.default_rng(3)
    for i, sym in enumerate(syms):
        for k, (kind, lab, c) in enumerate(kinds):
            g = rv[(rv.sym == sym) & (rv.kind == kind)]
            xs = i + (k - 1) * 0.24 + rng.uniform(-0.05, 0.05, len(g))
            ax.plot(xs, g.vr1000, "o", ms=9 if kind == "day37" else 7, color=c, mec="white", mew=1, label=lab if i == 0 else None)
    ax.axhline(1, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(0, 3.1)
    ax.set_xticks(range(len(syms)))
    ax.set_xticklabels([NAMES[s] for s in syms])
    ax.set_ylabel("1,000-tick move size, no-memory walk = 1")
    ax.set_title("f. Below the line, moves partly reverse", loc="left", fontsize=11, color=INK)
    ax.legend(loc="upper left", fontsize=9, ncol=1)
    ax.grid(axis="x", visible=False)
    fig.suptitle(TITLE_LIVE, x=0.04, ha="left", fontsize=13)
    fig.text(0.04, 0.012, "a to c: Day 37, the first live day. b sorts every trade on the public tape by its price against the bots' recorded quotes; trades inside the quotes were against a player's order.\n"
             "d: average over her 78 option trades with us, weighted by lots; left of the line is before the trade. e: 42 crop-days from the close-mark probe; the dashed line is equality.\n"
             "f: variance of 1,000-tick changes divided by 1,000 times the variance of one-tick changes, one dot per day. Quote noise alone pulls this somewhat below 1.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.9, bottom=0.14, wspace=0.42, hspace=0.5)
    fig.savefig(os.path.join(OUT, "live-day.png"))


def takers():
    """Day 37: orders that took the bots' quotes came right after a short dip and were ahead after paying the spread;
    on bot days the same orders lose the spread. And what quoting closer to the middle did to the option leg."""
    path = pd.read_csv(os.path.join(RES, "taker-path.csv"))
    lev = pd.read_csv(os.path.join(RES, "takers-by-level.csv"))
    d37 = pd.read_csv(os.path.join(RES, "day37-replays.csv"))
    tq = pd.read_csv(os.path.join(RES, "tighter-quotes-replays.csv"))
    v6 = pd.read_csv(os.path.join(RES, "flow-v6-replays.csv"))
    kinds = ["basket", "crops", "futures", "options"]
    names = {"basket": "Basket", "crops": "Crops", "futures": "Futures", "options": "Options"}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.4))
    # a. price path around a take
    ax = axes[0]
    for k, c in zip(kinds, C):
        for days, ls, lw in (("day 37", "-", 2.0), ("bot days 34-36", (0, (3, 2)), 1.3)):
            x = path[(path.kind == k) & (path.days == days)].sort_values("offset_ticks")
            ax.plot(x.offset_ticks, x.mid_move_in_taker_direction, color=c, ls=ls, lw=lw, label=names[k] if days == "day 37" else None)
    ax.axvline(0, color=MUTED, lw=1)
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xlabel("Ticks from the take")
    ax.set_ylabel("Price minus the price at the take\n(sign flipped for sells, so a buyer reads it as is)")
    ax.set_title("a. Price around an order that takes the bots' quote\n(solid: Day 37, dashed: bot days 34 to 36)", loc="left", fontsize=11, color=INK)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    # b. taker's result after the spread, by horizon
    ax = axes[1]
    hs = ["result_1_per_lot", "result_5_per_lot", "result_20_per_lot", "result_100_per_lot", "result_500_per_lot", "result_close_per_lot"]
    xs = np.arange(len(hs))
    for k, c in zip(kinds, C):
        for days, ls, lw in (("day 37", "-", 2.0), ("bot days 34-36", (0, (3, 2)), 1.3)):
            r = lev[(lev.kind == k) & (lev.days == days) & (lev.level == "at bots")]
            if len(r):
                ax.plot(xs, r[hs].values[0], color=c, ls=ls, lw=lw, marker="o", ms=5 if days == "day 37" else 3.5)
        r = lev[(lev.kind == k) & (lev.days == "day 37") & (lev.level == "at bots")]
        ax.text(xs[-1] + 0.12, r[hs[-1]].values[0], names[k], color=INK, fontsize=9, va="center")
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(xs)
    ax.set_xticklabels(["1", "5", "20", "100", "500", "close"])
    ax.set_xlim(-0.3, len(hs) - 0.2)
    ax.set_xlabel("Ticks after the take")
    ax.set_ylabel("Taker's result per lot, after the spread paid")
    ax.set_title("b. The taker is behind by the spread at first,\nahead after 100 ticks on Day 37, never on bot days", loc="left", fontsize=11, color=INK)
    # c. option leg at 1, 2, 3 ticks inside
    ax = axes[2]
    x3 = [1, 2, 3]
    arms = {1: "flow_v6_cap2", 2: "opt_in2", 3: "opt_in3"}
    both = pd.concat([tq, v6])
    bot = [both[(both.trader == arms[k]) & (both["round"] == 3)].options.mean() / 1000 for k in x3]
    ax.plot(x3, bot, color=MUTED, lw=1.6, marker="o", ms=5)
    ax.text(3.06, bot[-1], "Bot days 22 to 36", fontsize=9, color=INK, va="center")
    for fills, c, lab in (("inside", C[0], "we win ties"), ("others", C[1], "we lose ties")):
        y = [both[(both.trader == arms[k]) & (both["round"] == 2) & (both.fills == fills)].options.mean() / 1000 for k in x3]
        ax.plot(x3, y, color=c, lw=1.6, marker="o", ms=5, ls=(0, (3, 2)))
        ax.text(3.06, y[-1], f"Days 19 to 21, {lab}", fontsize=9, color=INK, va="center")
        z = [d37[(d37.trader == {1: "flow_v6", 2: "opt_in2", 3: "opt_in3"}[k]) & (d37.fills == fills)].options.values[0] / 1000 for k in x3]
        ax.plot(x3, z, color=c, lw=2.0, marker="o", ms=6)
        ax.text(3.06, z[-1], f"Day 37, {lab}", fontsize=9, color=INK, va="center")
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(x3)
    ax.set_xlim(0.8, 4.6)
    ax.set_xlabel("Option quotes: ticks inside the bots' quote")
    ax.set_ylabel("Option leg per day, thousands")
    ax.set_title("c. Quoting options closer to the middle:\nmore lots, less money, unless every tie is won", loc="left", fontsize=11, color=INK)
    fig.suptitle(TITLE_TAKERS, x=0.012, ha="left", fontsize=13.5, color=INK, fontweight="bold")
    fig.text(0.012, 0.012, "Day 37 from the exchange's price and trade files; bot days 34 to 36 have the same 65 products. A take is a print at or through the bots' best quote; its side is the side the "
             "price is closer to.\nPanel c is a local replay of flow v6 with one change; option leg at closing prices. Panels a and b are lot-weighted averages over every such print.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.065, right=0.985, top=0.8, bottom=0.2, wspace=0.36)
    fig.savefig(os.path.join(OUT, "takers.png"))


def flow():
    """Day 37, futures: one-way bursts of takes start at a low point and the bots' prices follow them; price alone
    does not come back; and what a follower of that flow keeps after the spread."""
    bp = pd.read_csv(os.path.join(RES, "burst-path.csv"))
    fr = pd.read_csv(os.path.join(RES, "flow-response.csv"))
    ff = pd.read_csv(os.path.join(RES, "follow-futures.csv"))
    crops = ["CARROT", "POTATO", "BROCCOLI"]
    col = {c: C[ORDER.index(c)] for c in crops}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.6))
    # a. path around the first tick of a burst
    ax = axes[0]
    offs = sorted(int(c[4:]) for c in bp.columns if c.startswith("mid_"))
    ends = []
    for c in crops:
        r = bp[(bp.day == 37) & (bp.crop == c)].iloc[0]
        y = [r[f"mid_{j}"] / r.bursts for j in offs]
        ax.plot(offs, y, color=col[c], lw=2.0, marker="o", ms=3.5)
        ends.append((y[-1], c, int(r.bursts)))
    at = None
    for y, c, n in sorted(ends):                       # labels at the line ends, pushed apart where they would collide
        at = y if at is None else max(y, at + 0.62)
        ax.text(offs[-1] + 12, at, f"{c}\n{n} such ticks", color=INK, fontsize=9, va="center")
    ax.axvline(0, color=MUTED, lw=1)
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xlim(-215, 640)
    ax.set_xlabel("Ticks from the tick of heavy one-way taking")
    ax.set_ylabel("Crop's futures price minus the price at that tick\n(sign flipped for sells, so a buyer reads it as is)")
    ax.set_title("a. Heavy one-way taking sits at a low point; 300 to\n500 ticks later the price is back where it was before", loc="left", fontsize=11, color=INK)
    # b. what follows what, 20-tick windows
    ax = axes[1]
    rel = [("return_on_past_flow", "Next price change\non the last 20 ticks' taking"),
           ("return_on_past_return", "Next price change\non the last 20 ticks' price change"),
           ("flow_on_past_return", "Next taking\non the last 20 ticks' price change")]
    w = fr[fr.window == 20]
    yt, yl = [], []
    for gi, (key, lab) in enumerate(rel):
        for ci, c in enumerate(crops):
            y = -(gi * 4 + ci)
            b = w[(w.crop == c) & (w.day < 37)][key]
            ax.plot([b.min(), b.max()], [y, y], color=MUTED, lw=5, alpha=0.45, solid_capstyle="round")
            ax.plot([b.mean()], [y], marker="|", color=INK, ms=9, mew=1.4)
            ax.plot([w[(w.crop == c) & (w.day == 37)][key].values[0]], [y], marker="o", ms=8, color=col[c], mec="white", mew=1.2)
            yt.append(y); yl.append(c)
        ax.text(-0.42, -(gi * 4) + 0.95, lab.replace("\n", " "), fontsize=9, color=INK, va="center")
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(yt)
    ax.set_yticklabels(yl, fontsize=8.5)
    ax.set_ylim(-10.8, 1.6)
    ax.set_xlim(-0.44, 0.34)
    ax.set_xlabel("Standardised coefficient (0 = no relation)")
    ax.set_title("b. Dots: Day 37. Grey bars: range of bot days 22 to 36.\nPrice goes with past taking; taking goes against the last move", loc="left", fontsize=11, color=INK)
    # c. the follower's result on Day 37
    ax = axes[2]
    groups = [("VEGGIE_BASKET", "Basket"), ("CARROT", "CARROT\nfutures"), ("POTATO", "POTATO\nfutures"), ("BROCCOLI", "BROCCOLI\nfutures")]
    d = ff[(ff.day == 37) & (ff.arm == "own")].copy()
    d["grp"] = np.where(d["product"] == "VEGGIE_BASKET", "VEGGIE_BASKET", d.crop)
    tot = d.groupby(["grp", "variant"]).pnl.sum() / 1000
    bot = ff[(ff.day < 37) & (ff.arm == "own") & (ff.variant == "on time")].groupby(["crop", "day"]).pnl.sum().groupby("crop").mean() / 1000
    for i, (g, lab) in enumerate(groups):
        for k, (var, c) in enumerate((("on time", C[0]), ("3 ticks late", "#9ec5f4"))):
            v = tot[(g, var)]
            ax.bar(i + (k - 0.5) * 0.36, v, width=0.34, color=c, label=var.capitalize() if i == 0 else None)
            ax.text(i + (k - 0.5) * 0.36, v + (0.8 if v >= 0 else -0.8), f"{v:+.0f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color=INK)
        if g in bot.index:
            ax.plot([i - 0.38, i + 0.38], [bot[g], bot[g]], color=INK, lw=1.6, label="Same rule on a bot day (average)" if g == "CARROT" else None)
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([lab for _, lab in groups], fontsize=9)
    ax.set_ylabel("Day 37 result on paper, thousands")
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    ax.set_title("c. Following the taking pays in the basket;\nin futures the spread eats most of it", loc="left", fontsize=11, color=INK)
    fig.suptitle(TITLE_FLOW, x=0.012, ha="left", fontsize=13.5, color=INK, fontweight="bold")
    fig.text(0.012, 0.012, "Day 37 from the exchange's price, trade and observation files; our own takes removed from the tape. Taking = lots bought from the makers minus lots sold to them, summed over a crop's "
             "futures.\nHeavy taking: 20 or more lots one way in one tick, no other such tick that way in the 20 before. Panel c: the basket rule frozen on days 1 to 3 (score 2.0), unchanged, each contract on its own flow.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.subplots_adjust(left=0.065, right=0.985, top=0.8, bottom=0.2, wspace=0.34)
    fig.savefig(os.path.join(OUT, "flow-response.png"))


TITLE_FLOW = "Day 37: futures prices move with recent taking, and the takers buy after a fall. Price alone does not come back"
TITLE_TEMPERATURE = "Every future follows the temperature reading about 10 ticks late, and Day 37's takers traded on it"
TITLE_DRIFT = "Spot crops and the basket drift with the temperature level: the forecast holds on fresh days, the paper rule falls one day short"
TITLE_TAKERS = "Day 37's money was made by taking the bots' quotes after a short dip, not by resting closer to the middle"
TITLE_LIVE = "Day 37: the others took about 400 thousand, we saw 2 to 27% of the volume, and one winner bought our options at the turn"
TITLE_FOLLOW = "Following the informed bots' names earns in the basket; the same rule on other names loses the spread"

def temperature():
    """Futures follow the temperature reading late; the size and sign of the response depend on how warm it is;
    and on Day 37 the takers bought and sold with the forecast that follows from it."""
    w = pd.read_csv(os.path.join(RES, "temperature-lag-weights.csv"))
    d = pd.read_csv(os.path.join(RES, "temperature-by-day.csv"))
    t = pd.read_csv(os.path.join(RES, "temperature-takes-by-forecast.csv"))
    crops = ["CARROT", "POTATO", "BROCCOLI"]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.6), gridspec_kw=dict(wspace=0.27, left=0.05, right=0.985, top=0.80, bottom=0.25))
    ax = axes[0]
    for c, col in zip(crops, C):
        g = w[w.crop == c]
        ax.plot(g.lag, g.weight / g.weight.sum() * 100, color=col, lw=2, label=c)
    ax.axvline(9, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    ax.annotate("largest 9 ticks\nafter the reading", (9, 8.2), xytext=(15, 7.6), fontsize=9, color=MUTED, va="center")
    ax.set_xlabel("ticks after a temperature reading")
    ax.set_ylabel("share of the price response arriving on that tick (%)")
    ax.set_title("A reading takes 10 to 30 ticks to reach futures prices", loc="left", fontsize=10.5, color=INK)
    ax.legend(loc="upper right", fontsize=9, handlelength=1.4)
    ax = axes[1]
    for c, col in zip(crops, C):
        g = d[d.crop == c]
        for blk, mk, face in (("fit 22-29", "o", col), ("check 30-36", "o", "white"), ("Day 37", "D", INK)):
            h = g[g.block == blk]
            x = np.r_[h.temperature_first_half, h.temperature_second_half]
            y = np.r_[h.points_per_degree_first_half, h.points_per_degree_second_half]
            ax.scatter(x, y, s=34 if mk == "o" else 44, marker=mk, facecolor=face, edgecolor=INK if blk == "Day 37" else col, linewidth=1.3, zorder=3)
    ax.axhline(0, color=MUTED, lw=0.8)
    for lab, mk, face, edge in (("days 22-29 (fitted)", "o", MUTED, MUTED), ("days 30-36 (check)", "o", "white", MUTED), ("Day 37", "D", INK, INK)):
        ax.scatter([], [], marker=mk, facecolor=face, edgecolor=edge, linewidth=1.3, s=34, label=lab)
    ax.legend(loc="upper left", fontsize=9, handletextpad=0.3)
    ax.set_xlabel("average temperature of the half-day (degrees)")
    ax.set_ylabel("futures move per degree, once it has arrived (points)")
    ax.set_title("Warm half-days: a rise lifts prices. Cold ones: it lowers them", loc="left", fontsize=10.5, color=INK)
    ax = axes[2]
    lab = {-99: "down\n2+", -2: "down\n1 to 2", -1: "down\n0.5 to 1", -0.5: "within\n0.5", 0.5: "up\n0.5 to 1", 1: "up\n1 to 2", 2: "up\n2+"}
    for blk, col, name in (("check 30-36", MUTED, "bot days 30-36"), ("Day 37", C[1], "Day 37")):
        g = t[t.block == blk].groupby("forecast_from")[["buy_lots", "sell_lots"]].sum()
        share = g.buy_lots / (g.buy_lots + g.sell_lots) * 100
        ax.plot(range(len(share)), share.values, color=col, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=name)
        if blk == "Day 37":
            for k in (0, len(share) - 1):
                ax.annotate(f"{share.values[k]:.0f}%", (k, share.values[k]), xytext=(10 if not k else 0, 9 if k else 2), textcoords="offset points", ha="left" if not k else "center", fontsize=9, color=INK)
    ax.set_xticks(range(7))
    ax.set_xticklabels([lab[k] for k in sorted(lab)], fontsize=8.5)
    ax.set_ylim(0, 100)
    ax.set_xlabel("temperature forecast for the next 10 ticks (points)")
    ax.set_ylabel("lots that were buys, of all lots taking a bot quote (%)")
    ax.set_title("Day 37's takers traded with that forecast; bots do not", loc="left", fontsize=10.5, color=INK)
    ax.legend(loc="upper left", fontsize=9, handlelength=1.4)
    fig.suptitle(TITLE_TEMPERATURE, x=0.05, ha="left", fontsize=13)
    fig.text(0.05, 0.02, "Left: fitted on bot days 22 to 29; each line is one crop's futures average. Middle: one dot per crop and half-day, colours as on the left; the response crosses zero near 16 degrees.\n"
             "Right: futures takes on the tape (Day 37 with our own takes removed), grouped by what the fitted response says the price will do over the next 10 ticks. The forecast uses only readings already published.\n"
             "It is worth about 1 point against a cost of about 3 to cross, so trading on it alone loses on paper on bot days.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.savefig(os.path.join(OUT, "temperature-futures.png"))
    plt.close(fig)


def drift():
    """Spot crops and the basket drift with the temperature level: by band on fitted and check days, and the paper rule by day."""
    b = pd.read_csv(os.path.join(RES, "temperature-drift-bands.csv"))
    r = pd.read_csv(os.path.join(RES, "temperature-drift.csv"))
    bands = ["(0, 13]", "(13, 16]", "(16, 19]", "(19, 22]", "(22, 25]", "(25, 60]"]
    names = ["below 13", "13-16", "16-19", "19-22", "22-25", "above 25"]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.6), gridspec_kw=dict(wspace=0.25, left=0.05, right=0.985, top=0.80, bottom=0.25, width_ratios=[1, 1, 1.25]))
    b["w"] = b.samples * b.mean_move
    for ax, prods, title in ((axes[0], ["VEGGIE_BASKET"], "Basket: up in cold and hot weather, down in mild"),
                             (axes[1], ["CARROT", "POTATO", "BROCCOLI"], "The three crops on check days 30-36")):
        if len(prods) == 1:
            for blk, col, name in (("fit 22-29", MUTED, "days 22-29 (fitted)"), ("check 30-36", C[0], "days 30-36 (check)")):
                g = b[(b.block == blk) & (b["product"] == prods[0])].groupby("band")[["w", "samples"]].sum().reindex(bands)
                ax.plot(range(6), (g.w / g.samples).values, color=col, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=name)
        else:
            for p, col in zip(prods, C):
                g = b[(b.block == "check 30-36") & (b["product"] == p)].groupby("band")[["w", "samples"]].sum().reindex(bands)
                ax.plot(range(6), (g.w / g.samples).values, color=col, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=p)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_xticks(range(6)); ax.set_xticklabels(names, fontsize=9)
        ax.set_xlabel("smoothed temperature (degrees)")
        ax.set_title(title, loc="left", fontsize=10.5, color=INK)
        ax.legend(loc="upper center", fontsize=9, handlelength=1.4)
    axes[0].set_ylabel("average price change over the next 250 ticks (points)")
    ax = axes[2]
    day = r.groupby(["day", "block"])[["paper_main", "flipped_main"]].sum().reset_index()
    col = day.block.map({"fit 22-29": MUTED, "check 30-36": C[0], "Day 37": C[1]})
    ax.bar(range(len(day)), day.paper_main / 1000, width=0.72, color=col)
    ax.scatter(range(len(day)), day.flipped_main / 1000, marker="_", s=90, color=INK, linewidth=1.6, zorder=3, label="same rule with the sign flipped")
    for blk, c, name in (("fit 22-29", MUTED, "days 22-29 (fitted)"), ("check 30-36", C[0], "days 30-36 (check)"), ("Day 37", C[1], "Day 37")):
        ax.bar([0], [0], color=c, label=name)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(range(len(day))); ax.set_xticklabels(day.day, fontsize=9)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("day")
    ax.set_ylabel("paper result, spot crops and basket (thousands)")
    ax.set_title("Paper rule by day: 4 of 7 check days positive, 5 needed", loc="left", fontsize=10.5, color=INK)
    ax.set_ylim(-125, 72)
    ax.legend(loc="lower center", fontsize=8.5, handlelength=1.4, ncol=2)
    fig.suptitle(TITLE_DRIFT, x=0.05, ha="left", fontsize=13)
    fig.text(0.05, 0.02, "Left and middle: mid-price change over the next 250 ticks, grouped by temperature smoothed over about 50 readings at the start of the window. The curve was fitted on days 22 to 29 only;\n"
             "days 30 to 36 include two cold days the fitted days barely contain. Right: hold the position limit long while the fitted curve predicts a rise and short while it predicts a fall,\n"
             "taking the best displayed quote and marking at the last mid. It cannot see its own price impact. Day 37 uses the published book.",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)
    fig.savefig(os.path.join(OUT, "temperature-drift.png"))
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (quotes, jumps, bots, follow, live, takers, flow, temperature, drift):
        fn()
