"""Draw the options gallery from the compact CSVs written by analyze.py.

    python3 research/plots/options/plot.py --data research/plots/options --out-dir research/plots/options
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np
import pandas as pd

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
CROP_COLOR = {"CARROT": ORANGE, "POTATO": BLUE, "BROCCOLI": AQUA}
MAIN = {"CARROT": 45, "POTATO": 49, "BROCCOLI": 53}


def style(axes):
    for ax in np.atleast_1d(axes).flat:
        ax.grid(axis="y", color=GRID, linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#cccccc")
        ax.tick_params(colors=MUTED, length=3)


def save(fig, out, name):
    fig.savefig(out / name, dpi=145, facecolor="white")
    plt.close(fig)


def forward_vs_future(data, out):
    x = pd.read_csv(data / "day31.csv")
    t = x.block_start + 25
    fig, (top, bot) = plt.subplots(2, 1, sharex=True, figsize=(9.6, 5.9), gridspec_kw={"height_ratios": [2, 1]},
                                   layout="constrained")
    fig.suptitle("CARROT day-45 future vs the forward implied by its options", fontsize=16, fontweight="bold")
    top.set_title("Day 31 · means of 50-tick blocks · implied forward from put–call parity across 9 strikes",
                  fontsize=10.5, color=MUTED)
    style((top, bot))
    top.plot(t, x.fut, color=ORANGE, lw=2, label="F45 future mid")
    top.plot(t, x.F, color=BLUE, lw=2, ls="--", label="Options-implied forward (expiry 45)")
    top.plot(t, x.spot, color=MUTED, lw=1.4, label="CARROT spot mid")
    top.legend(frameon=False, loc="upper left")
    top.set_ylabel("Price")
    bot.axhline(0, color=MUTED, lw=0.8, ls=":")
    bot.plot(t, x.basis, color=AQUA, lw=1.8)
    bot.fill_between(t, x.basis, 0, color=AQUA, alpha=0.12)
    bot.set(ylabel="Implied forward\n− future", xlabel="Tick", xlim=(0, 10_000))
    save(fig, out, "forward-vs-future.png")


def anchor(data, out):
    a = pd.read_csv(data / "anchor.csv")
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True, layout="constrained")
    fig.suptitle("One future per crop moves in lockstep with the options' forward",
                 fontsize=16, fontweight="bold")
    norm = LogNorm(vmin=3e-4, vmax=5e-2)
    for ax, crop in zip(axes, MAIN):
        g = a[a.crop == crop].pivot_table(index="days_to_expiry", columns="day", values="log_ratio_sd")
        im = ax.imshow(g.values, aspect="auto", origin="lower", cmap="Blues_r", norm=norm,
                       extent=(g.columns.min() - .5, g.columns.max() + .5, g.index.min() - .5, g.index.max() + .5))
        ax.set_title(f"{crop} (options expiry {MAIN[crop]})", fontsize=11.5, color=INK, loc="left")
        ax.set_xlabel("Day")
        ax.set_xticks(range(22, 37, 2))
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=MUTED, length=0)
    axes[0].set_ylabel("Future's days to expiry")
    cb = fig.colorbar(im, ax=axes, shrink=0.85)
    cb.set_label("Intraday SD of log(future / implied forward)\n(darker = tighter link)", color=MUTED)
    save(fig, out, "anchor-futures.png")


def catch_up(data, out):
    b = pd.read_csv(data / "basis_reversion.csv")
    b = b[(b.basis_sd > 2) & (b.h <= 100)]     # drop days where the matched future was the lockstep contract
    fig, ax = plt.subplots(figsize=(9.5, 4.8), layout="constrained")
    fig.suptitle("When the future strays from the options' forward, the future closes the gap",
                 fontsize=15, fontweight="bold")
    ax.set_title("Slope of the next-h-tick change on today's gap (implied forward − future mid). "
                 "One dot per series-day.", fontsize=10, color=MUTED, loc="left")
    style(ax)
    hs = sorted(b.h.unique())
    rng = np.random.default_rng(0)
    for k, (col, c, lab, mk) in enumerate((("future_slope", ORANGE, "Future mid", "o"),
                                           ("forward_slope", BLUE, "Implied forward", "s"))):
        for i, h in enumerate(hs):
            v = b[b.h == h][col]
            x = i + (k - 0.5) * 0.36 + rng.uniform(-0.07, 0.07, len(v))
            ax.scatter(x, v, s=34, color=c, edgecolor="white", linewidth=1, marker=mk, label=lab if i == 0 else None)
            ax.plot([i + (k - 0.5) * 0.36 - 0.13, i + (k - 0.5) * 0.36 + 0.13], [v.median()] * 2, color=INK, lw=2)
    ax.axhline(0, color=MUTED, lw=0.8, ls=":")
    ax.set_xticks(range(len(hs)), [f"{h} tick{'s' if h > 1 else ''}" for h in hs])
    ax.set(ylabel="Share of the gap closed (slope)", xlabel="Horizon")
    ax.legend(frameon=False, loc="upper left")
    n = b.groupby(["crop", "exp", "day"]).ngroups
    fig.supxlabel(f"CARROT expiry 33 and 45, POTATO 49 on {n} series-days where the future was not the lockstep "
                  "contract. Black bars: medians.", fontsize=9.5, color=MUTED)
    save(fig, out, "futures-catch-up.png")


def conversions(data, out):
    a = pd.read_csv(data / "arbitrage.csv").dropna(subset=["conv_ticks"])
    a["share"] = a.conv_ticks_positive / a.conv_ticks
    fig, ax = plt.subplots(figsize=(10.5, 4.4), layout="constrained")
    fig.suptitle("Ticks where a conversion against the future beat all spreads", fontsize=16, fontweight="bold")
    ax.set_title("Best strike per tick: buy call + sell put + sell future (or the reverse) at touch prices, "
                 "discounted with the parity rate", fontsize=10, color=MUTED, loc="left")
    style(ax)
    series = [("CARROT", 33, ORANGE), ("CARROT", 45, YELLOW), ("POTATO", 49, BLUE)]
    width = 0.27
    for i, (crop, exp, col) in enumerate(series):
        g = a[(a.crop == crop) & (a.exp == exp)]
        ax.bar(g.day + (i - 1) * width, g.share * 100, width=width - 0.03, color=col, label=f"{crop} expiry {exp}")
    ax.set(ylabel="Share of ticks with positive edge (%)", xlabel="Day", xticks=range(22, 37))
    ax.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    ax.set_ylim(0, 70)
    box = pd.read_csv(data / "arbitrage.csv")
    ax.text(0.01, 0.97, f"Same-expiry adjacent-strike box spreads: 0 of {int(box.box_obs.sum()):,} beat spreads "
            f"(best {box.box_best.max():.1f})", transform=ax.transAxes, va="top", color=INK, fontsize=10)
    save(fig, out, "conversion-edge.png")


def smile(data, out):
    s = pd.read_csv(data / "smile.csv")
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), layout="constrained")
    fig.suptitle("Implied volatility smiles by day", fontsize=16, fontweight="bold")
    style(axes)
    for ax, (crop, exp) in zip(axes, MAIN.items()):
        g = s[(s.crop == crop) & (s.exp == exp)]
        for d, h in g.groupby("day"):
            ax.plot(h.m, h.iv * 100, color="#bbbbbb", lw=1)
        med = g.groupby("K")[["m", "iv"]].median()
        ax.plot(med.m, med.iv * 100, color=CROP_COLOR[crop], lw=2.5, marker="o", ms=6)
        ax.set_title(f"{crop} expiry {exp}", loc="left", fontsize=12)
        ax.set_xlabel("ln(K / F) / √T")
    axes[0].set_ylabel("Black-76 implied vol (% annualised)")
    fig.supxlabel("Grey: each day's median by strike (out-of-the-money leg). Colour: median across days.",
                  fontsize=9.5, color=MUTED)
    save(fig, out, "smile.png")


def iv_rv(data, out):
    v = pd.read_csv(data / "ivrv.csv")
    v = v[v.apply(lambda r: r.exp == MAIN[r.crop], axis=1)]
    fig, ax = plt.subplots(figsize=(6.6, 6), layout="constrained")
    fig.suptitle("Option vol vs the forward's realised vol", fontsize=15, fontweight="bold")
    ax.set_title("One dot per crop-day · realised vol from 100-tick moves of the implied forward",
                 fontsize=9.5, color=MUTED, loc="left")
    style(ax)
    lim = (50, 400)
    ax.plot(lim, lim, color=MUTED, ls=":", lw=1)
    for crop, g in v.groupby("crop"):
        ax.scatter(g.rv_forward * 100, g.atm_iv * 100, s=60, color=CROP_COLOR[crop], edgecolor="white",
                   linewidth=1.5, label=crop)
    ax.set(xlim=lim, ylim=lim, xlabel="Same-day realised vol of forward (%)", ylabel="Median ATM implied vol (%)")
    ax.legend(frameon=False, loc="upper left")
    ax.text(330, 345, "IV = RV", color=MUTED, rotation=45)
    save(fig, out, "iv-vs-rv.png")


def leadlag(data, out):
    l = pd.read_csv(data / "leadlag.csv")
    l = l[(l.crop == "CARROT") & (l.exp == 45)].groupby("lag").mean(numeric_only=True)
    fig, ax = plt.subplots(figsize=(9.5, 4.4), layout="constrained")
    fig.suptitle("Does any CARROT market move first?", fontsize=16, fontweight="bold")
    ax.set_title("Correlation of one-tick changes, A at t vs B at t − lag · days 31–36", fontsize=10, color=MUTED,
                 loc="left")
    style(ax)
    for col, c, lab, mk in (("forward_vs_future", BLUE, "Implied forward vs F45 future", "o"),
                            ("forward_vs_spot", ORANGE, "Implied forward vs spot", "s"),
                            ("future_vs_spot", AQUA, "F45 future vs spot", "^")):
        ax.plot(l.index, l[col], color=c, marker=mk, ms=7, lw=1.8, label=lab)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set(xlabel="Lag (ticks); positive = B leads A", ylabel="Correlation", xticks=range(-10, 11, 2))
    ax.legend(frameon=False, loc="upper right")
    save(fig, out, "lead-lag.png")


def crosscrop(data, out):
    c = pd.read_csv(data / "crosscrop.csv").groupby(["pair", "h"]).mean(numeric_only=True).reset_index()
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True, layout="constrained")
    fig.suptitle("CARROT and POTATO forwards are one factor; their spots are not", fontsize=16, fontweight="bold")
    style(axes)
    for ax, (pair, g) in zip(axes, c.groupby("pair", sort=False)):
        x = np.arange(len(g))
        ax.bar(x - 0.2, g.forward_corr, 0.38, color=BLUE, label="Options-implied forwards")
        ax.bar(x + 0.2, g.spot_corr, 0.38, color=MUTED, label="Spot mids")
        for xi, v in zip(x - 0.2, g.forward_corr):
            ax.text(xi, v + 0.02, f"{v:.2f}", ha="center", color=INK, fontsize=9)
        ax.set_xticks(x, [f"{h} tick{'s' if h > 1 else ''}" for h in g.h])
        ax.set_title(pair, loc="left", fontsize=12)
    axes[0].set_ylabel("Mean daily correlation of log changes")
    axes[0].legend(frameon=False, loc="upper right")
    save(fig, out, "cross-crop.png")


def weather(data, out):
    w = pd.read_csv(data / "weather.csv").groupby("crop").mean(numeric_only=True)
    cols = ["same", "next10", "next50", "next200"]
    labels = ["Same 50 ticks", "Next 10", "Next 50", "Next 200"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True, layout="constrained")
    fig.suptitle("Temperature moves with the forward, but only at the same time", fontsize=16, fontweight="bold")
    style(axes)
    for ax, crop in zip(axes, MAIN):
        x = np.arange(len(cols))
        ax.bar(x - 0.2, [w.loc[crop, f"corr_forward_{c}"] for c in cols], 0.38, color=CROP_COLOR[crop],
               label="Implied forward")
        ax.bar(x + 0.2, [w.loc[crop, f"corr_spot_{c}"] for c in cols], 0.38, color=MUTED, label="Spot")
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_xticks(x, labels, fontsize=9)
        ax.set_title(crop, loc="left", fontsize=12)
        ax.legend(frameon=False, loc="upper right", fontsize=9)
    axes[0].set_ylabel("Mean daily corr. with 50-tick change\nin smoothed temperature")
    save(fig, out, "weather-forward.png")


def residual(data, out):
    r = pd.read_csv(data / "residual.csv")
    g = r.groupby(["crop", "exp", "h"]).median(numeric_only=True).reset_index()
    fig, ax = plt.subplots(figsize=(9.5, 4.6), layout="constrained")
    fig.suptitle("Option prices off the smile stay off it", fontsize=16, fontweight="bold")
    ax.set_title("Share of today's residual (mid − smooth-smile price) still present h ticks later · median option",
                 fontsize=10, color=MUTED, loc="left")
    style(ax)
    for (crop, exp), h in g.groupby(["crop", "exp"]):
        if exp != MAIN[crop]:
            continue
        ax.plot(h.h, 1 + h.beta_res, color=CROP_COLOR[crop], marker="o", ms=7, lw=2,
                label=f"{crop} {exp}: residual SD {h.sd_res.iloc[0]:.1f}, half-spread {h.half_spread.iloc[0]:.1f}")
    ax.set_xscale("log")
    ax.set(xlabel="Horizon h (ticks)", ylabel="1 + slope of residual change on residual", ylim=(0, 1.05))
    ax.legend(frameon=False, loc="lower left")
    save(fig, out, "smile-residual.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK,
                         "axes.titlecolor": INK})
    for f in (forward_vs_future, anchor, catch_up, conversions, smile, iv_rv, leadlag, crosscrop, weather, residual):
        f(a.data, a.out_dir)
    print("wrote", ", ".join(sorted(p.name for p in a.out_dir.glob("*.png"))))


if __name__ == "__main__":
    main()
