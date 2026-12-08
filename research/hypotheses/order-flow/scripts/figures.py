"""Draw the five order-flow figures from results/*.csv into research/plots/order-flow/.

usage: python3 figures.py [OUTDIR]
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines
import matplotlib.patches
import matplotlib.path
import matplotlib.ticker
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


# The nine traders in the order they were written. A trader keeps its colour in every figure. The order below is
# validated for colour-blind separation between neighbours (dataviz validator, light surface). The jump version is
# listen v1 plus one rule, so it shares listen v1's colour and is told apart by a solid line and a filled marker.
TRADERS = [("speed", "speed.py", "#f2a600", "makers"), ("hybrid_v2", "hybrid v2", "#257de0", "makers"),
           ("options_v1", "options v1 / v1 fast", "#f47230", "makers"), ("flow_v1", "flow v1", "#00b894", "flow"),
           ("flow_v2", "flow v2", "#ec4647", "flow"), ("flow_v5", "flow v5", "#6a4ce2", "flow"),
           ("flow_v6", "flow v6", "#ee7fac", "flow"), ("listen_v1", "listen v1", "#008a17", "listen"),
           ("listen_v1_jump", "listen v1 + jump rule", "#008a17", "listen")]
CONTEXT = "#dadada"
AXIS = "#c2c2c2"


def _k(v, digits=1):
    """A value already in thousands, signed, with a true minus sign."""
    return f"{v:+.{digits}f}".replace("-", "\u2212")


def _hbar(ax, y, v, h, color):
    """A horizontal bar from zero to v: square at the baseline, a 4 px rounded data end. Set the axes limits first."""
    box = ax.get_window_extent()
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    r = 4 / 96 * ax.figure.dpi
    rx = min(r / (box.width / (x1 - x0)), abs(v))
    ry = min(r / (box.height / (y1 - y0)), h / 2)
    sx = 1 if v >= 0 else -1
    P = matplotlib.path.Path
    verts = [(0, y - h / 2), (v - sx * rx, y - h / 2), (v, y - h / 2), (v, y - h / 2 + ry), (v, y + h / 2 - ry),
             (v, y + h / 2), (v - sx * rx, y + h / 2), (0, y + h / 2), (0, y - h / 2)]
    codes = [P.MOVETO, P.LINETO, P.CURVE3, P.CURVE3, P.LINETO, P.CURVE3, P.CURVE3, P.LINETO, P.CLOSEPOLY]
    ax.add_patch(matplotlib.patches.PathPatch(P(verts, codes), facecolor=color, edgecolor="none", zorder=2))


def regimes():
    """What each trader makes a day in each kind of day, on one scale (replaces the three-trader replay figure)."""
    d = pd.read_csv(os.path.join(RES, "models-by-day.csv"), keep_default_na=False)
    d["pnl"] = d.pnl.astype(float) / 1000
    off = d[(d.source == "official") & (d.day <= 36)]
    rep = d[d.source == "replay"]
    panels = [("Bots only, days 22\u201336", "the exchange's own backtest \u00b7 official", (-12, 276)),
              ("Round 1, days 1\u20133", "with players \u00b7 local replay", (-52, 40)),
              ("Round 2, days 19\u201321", "with players \u00b7 local replay", (-52, 72)),
              ("Day 37", "with its players \u00b7 local replay", (-126, 26))]
    n = len(TRADERS)
    fig, axes = plt.subplots(1, 4, figsize=(14.5, 6.9), sharey=True,
                             gridspec_kw={"width_ratios": [hi - lo for _, _, (lo, hi) in panels], "wspace": 0.07})
    fig.subplots_adjust(left=0.125, right=0.985, top=0.84, bottom=0.275)
    for ax, (title, sub, (lo, hi)) in zip(axes, panels):
        ax.set_xlim(lo, hi)
        ax.set_ylim(-0.85, n - 0.45)
        ax.axvline(0, color=AXIS, lw=1, zorder=1)
        ax.set_title(title, loc="left", fontsize=10.5, color=INK, pad=20)
        ax.text(0, 1.018, sub, transform=ax.transAxes, fontsize=8.5, color=MUTED, va="bottom")
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(50))
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}".replace("-", "\u2212")))
    for i, (key, label, c, _) in enumerate(TRADERS):
        y = n - 1 - i
        g = off[off.trader == key].pnl
        cells = [(g.mean(), g.min(), g.max())]
        for days in ((1, 2, 3), (19, 20, 21), (37,)):
            m = rep[(rep.trader == key) & rep.day.isin(days)].groupby("fills").pnl.mean()
            cells.append((m["inside"], m.min(), m.max()))
        for ax, (v, lo, hi) in zip(axes, cells):
            _hbar(ax, y, v, 0.5, c)
            ax.plot([lo, hi], [y - 0.4, y - 0.4], color=MUTED, lw=1.0, zorder=3, solid_capstyle="butt")     # the range, under the bar
            for e in (lo, hi):
                ax.plot([e, e], [y - 0.47, y - 0.33], color=MUTED, lw=1.0, zorder=3)
            ax.annotate(_k(v, 0) + "k", (v, y), xytext=(5 if v >= 0 else -5, 0), textcoords="offset points",
                        ha="left" if v >= 0 else "right", va="center", fontsize=9, color=INK)
        b37 = d[(d.source == "official") & (d.day == 37) & (d.trader == key)].pnl.iloc[0]
        axes[0].plot([b37], [y - 0.4], marker="o", ms=6, mfc="white", mec=INK, mew=1.2, ls="none", zorder=4)
        if key == "flow_v5":
            lv = d[(d.source == "live") & (d.trader == key)].pnl.iloc[0]
            axes[3].plot([lv], [y - 0.4], marker="D", ms=6, mfc=INK, mec="white", mew=0.9, ls="none", zorder=5)
            axes[3].annotate(f"counted live result {_k(lv)}k", (-15, y - 0.4), xytext=(-7, 0), textcoords="offset points",
                             ha="right", va="center", fontsize=8.5, color=INK)
    axes[0].set_yticks(range(n))
    axes[0].set_yticklabels([label for _, label, _, _ in TRADERS][::-1], color=INK, fontsize=10)
    fig.supxlabel("P&L per day, thousands (the same scale in all four panels)", x=0.555, y=0.2, fontsize=9.5, color=MUTED)
    fig.suptitle("What each trader makes a day: 57 to 121 thousand from the bots alone, a fraction of it or a loss once players are present",
                 x=0.012, ha="left", fontsize=13.5)
    fig.text(0.012, 0.172,
             "Bar: the mean per day. Thin line under a bar in the first panel: the trader's worst day to its best; the open circle is Day 37's book replayed "
             "with the bots alone (official, one day).\n"
             "In the three replay panels the bar assumes that trades printed at the bots' quotes never reach us (\"inside only\", the fewest fills); "
             "the thin line is the range over all three fill assumptions.\n"
             "For the quote makers and the listen traders that bar is the smallest loss of the three, so read the line with it. "
             "A replay cannot show other players reacting to us.\n"
             "The replay's tape carries no names, so the two listen traders hear no bot there and never follow, and the jump rule cannot fire: "
             "their bars are the cost of the one-lot quotes alone.\n"
             "speed.py and hybrid v2 differ only in futures, which the earlier rounds did not have. "
             "Round 1's extra product is hidden from the three quote makers, which raise an error on it.\n"
             "Flow v5 was the Day 37 entry; no other trader has a counted result. "
             "Not blind: flow v1's settings and flow v2's basket rule came from the six earlier days with players.",
             fontsize=8.5, color=MUTED, va="top", linespacing=1.5)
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
    """Every trader on every test day: official bot-only backtests, the local player-day replay, and Day 37 three ways."""
    d = pd.read_csv(os.path.join(RES, "models-by-day.csv"), keep_default_na=False)
    d["pnl"] = d.pnl.astype(float) / 1000
    fig = plt.figure(figsize=(14.5, 10.6))
    top = fig.add_gridspec(1, 3, left=0.05, right=0.985, top=0.857, bottom=0.565, wspace=0.07)
    bottom = fig.add_gridspec(1, 2, left=0.05, right=0.858, top=0.428, bottom=0.152, wspace=0.4, width_ratios=[1.5, 1])

    # ---- top row: official bot-only backtests by day, one panel per family, the other traders in grey
    off = d[(d.source == "official") & (d.day <= 36)]
    fams = [("makers", "Quote makers"), ("flow", "Flow traders (flow v1 and what was built on it)"), ("listen", "Listen and follow")]
    axes = []
    for j, (fam, title) in enumerate(fams):
        ax = fig.add_subplot(top[0, j], sharey=axes[0] if axes else None)
        axes.append(ax)
        for key, label, c, f in TRADERS:
            if f != fam:
                g = off[off.trader == key].sort_values("day")
                ax.plot(g.day, g.pnl, color=CONTEXT, lw=0.9, zorder=1)
        rows = []
        for key, label, c, f in TRADERS:
            if f != fam:
                continue
            g = off[off.trader == key].sort_values("day")
            base = key == "listen_v1"                      # same colour as the jump version: thinner, dashed, open markers
            ax.plot(g.day, g.pnl, color=c, lw=1.5 if base else 2.0, ls=(0, (4, 2)) if base else "-", marker="o", ms=5,
                    mfc="white" if base else c, mec=c if base else "white", mew=1.2 if base else 0.9, zorder=3, solid_capstyle="round")
            rows.append((g.pnl.sum(), label, c, base, g.pnl.mean()))
        rows.sort(reverse=True)
        ax.text(26.6, 262, "15-day total  ·  a day", fontsize=8.5, color=MUTED, va="center")
        for i, (tot, label, c, base, mean) in enumerate(rows):
            y = 247 - 14.5 * i
            ax.plot([26.6, 27.5], [y, y], color=c, lw=1.5 if base else 2.0, ls=(0, (2, 1.2)) if base else "-")
            ax.plot([27.05], [y], marker="o", ms=5, mfc="white" if base else c, mec=c if base else "white", mew=1.2 if base else 0.9)
            ax.text(27.9, y, f"{label}   {tot / 1000:.2f}M  ·  {mean:.0f}k", fontsize=9, va="center", color=INK)
        ax.set_xlim(21.5, 36.5)
        ax.set_xticks(range(22, 37))
        ax.tick_params(axis="x", labelsize=8.5)
        ax.set_title(title, loc="left", fontsize=10.5, color=INK)
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("day (bots only)", fontsize=9)
        if j:
            ax.tick_params(axis="y", labelleft=False, length=0)
    axes[0].set_ylim(0, 275)
    axes[0].set_ylabel("P&L per day (thousands)")
    fig.text(0.05, 0.895, "Official exchange backtests of days 22–36, bots only", fontsize=12, color=INK)
    fig.text(0.985, 0.895, "grey lines: the traders of the other two panels, for scale", fontsize=8.5, color=MUTED, ha="right")

    # ---- bottom left: local replay of the six earlier days with real players
    bx = fig.add_subplot(bottom[0, 0])
    rep = d[d.source == "replay"]
    days = [1, 2, 3, 19, 20, 21]
    pos = {day: i + (0.5 if day >= 19 else 0) for i, day in enumerate(days)}
    shown = [t for t in TRADERS if t[0] != "listen_v1"]     # the two listen files replay identically: one mark for both
    w = 0.108
    for j, (key, label, c, _) in enumerate(shown):
        for day in days:
            g = rep[(rep.trader == key) & (rep.day == day)].set_index("fills").pnl
            x = pos[day] + (j - (len(shown) - 1) / 2) * w
            bx.plot([x, x], [g.min(), g.max()], color=c, lw=2.0, solid_capstyle="round", zorder=2)
            bx.plot([x], [g["inside"]], marker="o", ms=6.5, color=c, mec="white", mew=1.0, zorder=3)
    bx.axhline(0, color=MUTED, lw=1)
    bx.set_xticks([pos[day] for day in days])
    bx.set_xticklabels([f"day {day}" for day in days])
    bx.set_xlim(-0.55, pos[21] + 0.55)
    bx.text(pos[2], -0.14, "Round 1: spot only", transform=bx.get_xaxis_transform(), ha="center", fontsize=9, color=MUTED)
    bx.text(pos[20], -0.14, "Round 2: spot and options", transform=bx.get_xaxis_transform(), ha="center", fontsize=9, color=MUTED)
    bx.set_ylabel("replay P&L per day (thousands)")
    bx.grid(axis="x", visible=False)
    fig.text(0.05, 0.488, "Local replay of the six earlier days with real players (not official)", fontsize=12, color=INK)
    fig.text(0.05, 0.467, "left to right within a day, in the order of the key at the top; one mark stands for both listen files", fontsize=8.5, color=MUTED)

    # ---- bottom right: Day 37 three ways, one row per trader
    cx = fig.add_subplot(bottom[0, 1])
    n = len(TRADERS)
    cols = (1.135, 1.3, 1.465)
    for i, (key, label, c, _) in enumerate(TRADERS):
        y = n - 1 - i
        g = rep[(rep.trader == key) & (rep.day == 37)].set_index("fills").pnl
        b = d[(d.source == "official") & (d.day == 37) & (d.trader == key)].pnl.iloc[0]
        cx.plot([g.min(), g.max()], [y, y], color=c, lw=2.0, solid_capstyle="round", zorder=2)
        cx.plot([g["inside"]], [y], marker="o", ms=7, color=c, mec="white", mew=1.0, zorder=4)
        cx.plot([b], [y], marker="o", ms=7, mfc="white", mec=c, mew=1.8, zorder=3)
        nm = d[(d.source == "replay_named") & (d.trader == key)].pnl
        if len(nm):
            cx.plot([nm.iloc[0]], [y + 0.34], marker="^", ms=6, color=INK, mec="white", mew=0.8, zorder=5)
        lv = d[(d.source == "live") & (d.trader == key)].pnl
        if len(lv):
            cx.plot([lv.iloc[0]], [y + 0.34], marker="D", ms=6, color=INK, mec="white", mew=0.8, zorder=5)
        extra = _k(lv.iloc[0]) + " \u25c6" if len(lv) else _k(nm.iloc[0]) + " \u25b2" if len(nm) else ""
        for xpos, text in zip(cols, (_k(b), _k(g["inside"]), extra)):
            cx.text(xpos, y, text, transform=cx.get_yaxis_transform(), ha="right", va="center", fontsize=9, color=INK, clip_on=False)
    for xpos, text in zip(cols, ("bots\nonly", "with\nplayers", "live \u25c6\nnamed \u25b2")):
        cx.text(xpos, 1.012, text, transform=cx.transAxes, ha="right", va="bottom", fontsize=8.5, color=MUTED, linespacing=1.25, clip_on=False)
    cx.axvline(0, color=MUTED, lw=1, zorder=1)
    cx.set_yticks(range(n))
    cx.set_yticklabels([label for _, label, _, _ in TRADERS][::-1], color=INK, fontsize=9.5)
    cx.set_ylim(-0.6, n - 0.35)
    cx.set_xlim(-124, 130)
    cx.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(50))
    cx.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}".replace("-", "\u2212")))
    cx.set_xlabel("Day 37 P&L (thousands)", fontsize=9)
    cx.grid(axis="y", visible=False)
    cx.tick_params(axis="y", length=0)
    key_marks = [(dict(marker="o", ms=7, mfc="white", mec=MUTED, mew=1.8, ls="none"), "bots alone (official)", 0, 0),
                 (dict(marker="D", ms=6, color=INK, mec="white", mew=0.8, ls="none"), "counted live result", 0, 1),
                 (dict(marker="o", ms=7, color=MUTED, mec="white", mew=1.0, ls="none"), "replay with players (line: three fill assumptions)", 1, 0),
                 (dict(marker="^", ms=6, color=INK, mec="white", mew=0.8, ls="none"), "replay fed flow v5's real fills, with names", 1, 1)]
    x0 = cx.get_position().x0 - 0.083
    for style, text, col, row in key_marks:
        yy = 0.465 - 0.0175 * row
        xx = x0 + 0.005 + 0.118 * col
        fig.add_artist(matplotlib.lines.Line2D([xx], [yy], transform=fig.transFigure, **style))
        fig.text(xx + 0.008, yy, text, fontsize=8.5, color=MUTED, va="center")
    fig.text(x0, 0.488, "Day 37, the first live day, three ways", fontsize=12, color=INK)

    # ---- one key for the whole figure, and the notes
    handles = []
    for key, label, c, _ in TRADERS:
        base = key == "listen_v1"
        handles.append(matplotlib.lines.Line2D([], [], color=c, lw=1.5 if base else 2.0, ls=(0, (2, 1.2)) if base else "-", marker="o", ms=5.5,
                                               mfc="white" if base else c, mec=c if base else "white", mew=1.2 if base else 0.9, label=label))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.044, 0.953), ncol=9, fontsize=9.5, handlelength=1.9, columnspacing=1.5)
    fig.text(0.05, 0.098,
             "Official: the exchange's own engine replays the day's book and bots with our trader alone. Replay: our local tape replay, not the exchange's engine; "
             "it cannot show other players reacting to us.\n"
             "Dot: trades printed at the bots' quotes never reach us (\"inside only\", the fewest fills). Line: the range over all three fill assumptions. "
             "The dot is not the lowest number: it is the best of the three\n"
             "on every day for the listen traders and on most days for the quote makers, so read the line with it. "
             "The replay tape carries no names, so the two listen traders hear no bot there,\n"
             "never follow, and replay identically: their marks show the cost of the one-lot quotes alone. "
             "speed.py and hybrid v2 differ only in futures, which the earlier rounds did not have.\n"
             "Round 1's extra product is hidden from the three quote makers, which raise an error on it. Not blind: flow v1's settings were chosen with the six player days visible\n"
             "and flow v2's basket rule came from them; flow v6 and the listen traders were written after Day 37.",
             fontsize=8.5, color=MUTED, va="top", linespacing=1.5)
    fig.suptitle("Nine traders on every test day: bots only, earlier days with players, and Day 37", x=0.05, y=0.985, ha="left", fontsize=14)
    fig.savefig(os.path.join(OUT, "models-by-day.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (event_study, flow_signal, regimes, demand, models):
        try:
            fn()
        except FileNotFoundError as exc:
            print("skipped", fn.__name__, exc)
