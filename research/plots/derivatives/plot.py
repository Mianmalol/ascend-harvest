"""Draw the paired CARROT market examples on the first day of the F45 study."""
import argparse
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import numpy as np
import pandas as pd


DAY = 31
ARCHIVE_SHA = "dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04"
FUTURE = "CARROT_F45"
NAVY = "#173752"
TEAL = "#007F76"
ORANGE = "#AD501F"
GRAY = "#677785"


def read_books(archive):
    columns = ["timestamp", "product", "bid_price_1", "ask_price_1", "bid_volume_1", "ask_volume_1"]
    with ZipFile(archive) as market, market.open(f"round_3/prices_round_3_day_{DAY}.csv") as prices:
        rows = pd.read_csv(prices, sep=";", usecols=columns)
    rows = rows[rows["product"].str.fullmatch(r"CARROT(?:_F45|_[CP]45_\d+)?")].copy()
    valid = (rows.bid_price_1 < rows.ask_price_1) & (rows.bid_volume_1 > 0) & (rows.ask_volume_1.abs() > 0)
    rows["mid"] = ((rows.bid_price_1 + rows.ask_price_1) / 2).where(valid)
    mids = rows.pivot(index="timestamp", columns="product", values="mid").sort_index()
    if not np.array_equal(mids.index, np.arange(0, 1_000_000, 100)):
        raise ValueError("Expected the day’s 10,000-tick clock")
    mids.index = mids.index // 100
    opening_future = mids.at[0, FUTURE]
    if pd.isna(opening_future):
        raise ValueError("A two-sided opening futures quote is required for strike selection")
    opening_quotes = mids.loc[0].dropna().index
    strikes = [int(s.split("_")[-1]) for s in opening_quotes if re.fullmatch(r"CARROT_C45_\d+", s)
               and s.replace("_C", "_P") in opening_quotes]
    if not strikes:
        raise ValueError("No strike had two-sided opening quotes for both option legs")
    strike = min(strikes, key=lambda k: (abs(k - opening_future), k))
    return mids, strike


def format_axes(axes):
    for axis in axes:
        axis.grid(axis="y", color="#DDE5E9", linewidth=0.7)
        axis.set_axisbelow(True)
        axis.spines[["top", "right"]].set_visible(False)
        axis.spines[["left", "bottom"]].set_color("#CAD3D9")
        axis.tick_params(colors=NAVY, length=3)


def spot_futures(mids, out_dir):
    pair = mids[["CARROT", FUTURE]].dropna().copy()
    pair["basis"] = pair[FUTURE] - pair["CARROT"]
    blocks = pair.groupby(pair.index // 50).mean()
    ticks = blocks.index * 50 + 24.5
    fig, (prices, gap) = plt.subplots(2, 1, sharex=True, figsize=(9.6, 5.9),
                                     gridspec_kw={"height_ratios": [2.0, 1.0]}, layout="constrained")
    fig.suptitle("CARROT spot and its day-45 future", fontsize=18, fontweight="bold")
    prices.set_title("Day 31  ·  Mean of simultaneous book midpoints in 50-tick blocks", fontsize=11, color=GRAY)
    format_axes((prices, gap))
    prices.plot(ticks, blocks["CARROT"], color=NAVY, label="Spot", linewidth=1.9)
    prices.plot(ticks, blocks[FUTURE], color=ORANGE, label="F45", linestyle="--", linewidth=1.9)
    prices.legend(frameon=False, loc="upper left", ncols=2)
    prices.set_ylabel("Midpoint\n(price units)")
    gap.axhline(0, color=GRAY, linewidth=0.9, linestyle=":")
    gap.plot(ticks, blocks["basis"], color=TEAL, linewidth=1.7)
    gap.fill_between(ticks, blocks["basis"], 0, color=TEAL, alpha=0.1)
    gap.set(ylabel="F45 − spot\n(price units)", xlabel="Tick in session", xlim=(0, 10_000))
    gap.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    fig.savefig(out_dir / "spot-futures.png", dpi=145, facecolor="white")
    plt.close(fig)
    print(f"{len(pair):,} common spot/future ticks. Basis min/median/max: "
          f"{pair.basis.min():.2f} / {pair.basis.median():.2f} / {pair.basis.max():.2f}.")


def calls_puts(mids, strike, out_dir):
    call, put = f"CARROT_C45_{strike}", f"CARROT_P45_{strike}"
    common = mids[["CARROT", FUTURE, call, put]].dropna()
    fig, axes = plt.subplots(2, 2, sharex=True, sharey="row", figsize=(10.6, 6.2),
                             gridspec_kw={"height_ratios": [3, 1]}, layout="constrained")
    fig.suptitle(f"CARROT calls and puts at strike {strike} | day {DAY}, expiry 45", fontsize=17, fontweight="bold")
    format_axes(axes.flat)
    for (option_axis, count_axis), symbol, label in zip(axes.T, ("CARROT", FUTURE), ("Spot", "F45 future")):
        groups = common.groupby((common[symbol] // 10) * 10)
        medians, counts = groups.median(), groups.size()
        for leg, color, name, style in ((call, ORANGE, "Call", "-"), (put, NAVY, "Put", "--")):
            option_axis.scatter(common[symbol], common[leg], s=4, color=color, alpha=0.075, linewidths=0)
            option_axis.plot(medians[symbol], medians[leg], color=color, label=name, linestyle=style, linewidth=2)
        option_axis.set_title(f"Premiums against {symbol}", loc="left", fontsize=13)
        count_axis.bar(counts.index, counts, width=9, align="edge", color=TEAL)
        count_axis.set_xlabel(f"{label} midpoint (price units)")
    axes[0, 0].legend(frameon=False, loc="upper left", ncols=2)
    axes[0, 0].set_ylabel("Option midpoint (price units)")
    axes[1, 0].set_ylabel("Ticks per\n10-unit band")
    fig.supxlabel("Each dot is a simultaneous two-sided quote. Lines connect medians in 10-unit price bands.",
                  fontsize=10, color=GRAY)
    fig.savefig(out_dir / "calls-puts.png", dpi=145, facecolor="white")
    plt.close(fig)
    print(f"{len(common):,} common ticks. Opening F45 midpoint {mids.at[0, FUTURE]:.2f}; "
          f"selected strike {strike}.")
    for symbol in ("CARROT", FUTURE):
        print(f"Contemporaneous level correlations with {symbol}: "
              f"call {common[call].corr(common[symbol]):+.3f}, put {common[put].corr(common[symbol]):+.3f}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != ARCHIVE_SHA:
            parser.error("Expected the frozen Harvest III market archive")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    mids, strike = read_books(args.archive)
    plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans", "text.color": NAVY,
                         "axes.labelcolor": NAVY, "axes.titlecolor": NAVY})
    spot_futures(mids, args.out_dir)
    calls_puts(mids, strike, args.out_dir)


if __name__ == "__main__":
    main()
