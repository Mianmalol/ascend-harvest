"""Plot daily spot midpoint changes around the start of wet weather."""
import argparse
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Reuse the published study's book validation, timestamp grid and frozen input hash.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hypotheses" / "crop-forecasts"))
from spot import ARCHIVE_SHA, CROPS, GRID, HORIZON, read_inputs


def daily_moves(archive, day):
    mid, _, _ = read_inputs(archive, day)
    with archive.open(f"round_3/observations_round_3_day_{day}.csv") as stream:
        obs = pd.read_csv(stream, sep=";", usecols=["timestamp", "weather"])
    weather = obs.set_index("timestamp", verify_integrity=True)["weather"].reindex(GRID)
    if not weather.isin(["sunny", "cloudy", "rain", "storm"]).all():
        raise ValueError(f"Missing or unknown weather on day {day}")
    dry = weather.isin(["sunny", "cloudy"])
    onset = ~dry & dry.shift(1).rolling(HORIZON).sum().eq(HORIZON)

    rows = []
    for crop in CROPS:
        before = mid[crop] - mid[crop].shift(HORIZON)
        after = mid[crop].shift(-HORIZON) - mid[crop]
        pairs = pd.DataFrame({"before": before, "after": after}).loc[onset].dropna()
        rows.append({
            "day": day, "crop": crop, "events": len(pairs),
            "before": pairs.before.mean(), "after": pairs.after.mean(),
            "after_minus_before": (pairs.after - pairs.before).mean(),
        })
    return rows


def make_figure(results, output):
    fig, axes = plt.subplots(3, 1, figsize=(9, 6.7), sharex=True, sharey=True)
    fig.subplots_adjust(top=.81, bottom=.13, left=.13, right=.94, hspace=.64)
    fig.suptitle("How do spot prices move around rain onset?", x=.08, y=.98,
                 ha="left", fontsize=19, fontweight="bold", color="#17364c")
    fig.text(.08, .90, "Each dot is one day’s mean price move after onset minus the move before it.",
             fontsize=11, color="#354b59")
    fig.text(.08, .86, "Historical days 22–36  •  20 ticks on each side  •  dashed line = equal-day mean",
             fontsize=10, color="#354b59")
    limit = max(1, int(np.ceil(results.after_minus_before.abs().max())))
    for ax, crop in zip(axes, CROPS):
        subset = results[results.crop == crop]
        average = subset.after_minus_before.mean()
        ax.set_title(f"{crop.title()}   ·   mean {average:+.2f}", loc="left", fontsize=12,
                     color="#17364c", fontweight="bold")
        ax.axhline(0, color="#8996a0", lw=1)
        ax.axhline(average, color="#a5551d", lw=1.6, ls="--")
        ax.vlines(subset.day, 0, subset.after_minus_before, color="#92b2b7", lw=1.3)
        ax.scatter(subset.day, subset.after_minus_before, color="#126b78", s=39, zorder=3)
        ax.set_ylim(-1.12 * limit, 1.12 * limit)
        ax.set_yticks([-limit, 0, limit])
        ax.tick_params(length=0, labelsize=10, colors="#354b59")
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[-1].set_xticks(sorted(results.day.unique()))
    axes[-1].set_xlabel("Historical data day", labelpad=8)
    fig.text(.037, .46, "Difference in midpoint moves (price units)",
             ha="center", va="center", rotation=90, fontsize=11)
    fig.savefig(output, dpi=150, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != ARCHIVE_SHA:
            raise ValueError("Archive differs from the frozen Harvest III days 22–36 release")
    with ZipFile(args.archive) as archive:
        results = pd.DataFrame(row for day in range(22, 37) for row in daily_moves(archive, day))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.out_dir / "weather-prices.csv", index=False, float_format="%.6f")
    make_figure(results, args.out_dir / "weather-prices.png")


if __name__ == "__main__":
    main()
