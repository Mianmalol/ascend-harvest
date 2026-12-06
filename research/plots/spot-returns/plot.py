"""Compare one-tick spot midpoint log returns with a fitted Gaussian reference."""

import argparse
import hashlib
import sys
from pathlib import Path
from statistics import NormalDist
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

# Use the spot study's book-quality checks and its 100-timestamp tick grid.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hypotheses/crop-forecasts"))
from spot import ARCHIVE_SHA, CROPS, read_inputs


DAYS = range(22, 30)


def collect(archive):
    samples = {crop: [] for crop in CROPS}
    daily = []
    for day in DAYS:
        midpoint, _, _ = read_inputs(archive, day)
        for crop in CROPS:
            # Differencing before dropping missing values avoids bridging gaps.
            returns = np.log(midpoint[crop]).diff().dropna().to_numpy()
            if not returns.size:
                raise ValueError(f"No adjacent valid books for {crop} on day {day}")
            sigma = np.sqrt(np.mean(returns**2))
            if sigma == 0:
                raise ValueError(f"Zero volatility for {crop} on day {day}")
            standardized = returns / sigma
            samples[crop].append(standardized)
            daily.append({
                "day": day,
                "crop": crop,
                "adjacent_pairs": len(returns),
                "unchanged_midpoints": np.count_nonzero(returns == 0),
                "rms_log_return": sigma,
            })
    return {crop: np.concatenate(values) for crop, values in samples.items()}, pd.DataFrame(daily)


def draw(samples, path):
    navy, teal, orange = "#193349", "#087D83", "#A34F16"
    plt.rcParams.update({"font.size": 11, "text.color": navy, "axes.labelcolor": navy,
                         "xtick.color": navy, "ytick.color": navy, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.6), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.08, right=0.985, bottom=0.22, top=0.73, wspace=0.18)
    fig.text(0.08, 0.94, "Crop midpoints often stand still for a tick",
             fontweight="bold", fontsize=19)
    fig.text(0.08, 0.87, "Spot order books  ·  Days 22–29  ·  One-tick log returns")
    normal = NormalDist()
    grid = np.linspace(-3, 3, 601)
    gaussian = [normal.cdf(x) for x in grid]

    for ax, crop in zip(axes, CROPS):
        values = samples[crop]
        x, counts = np.unique(values, return_counts=True)
        cumulative = np.cumsum(counts) / counts.sum()
        ax.step(x, cumulative, where="post", color=teal, linewidth=2.1, label="Observed")
        ax.plot(grid, gaussian, color=orange, linestyle="--", linewidth=1.7,
                label="Gaussian benchmark")
        ax.set_title(f"{crop.title()}  ·  {np.mean(values == 0):.1%} unchanged",
                     loc="left", fontsize=12, fontweight="bold")
        ax.set(xlim=(-3, 3), ylim=(0, 1), xticks=[-3, -2, -1, 0, 1, 2, 3],
               yticks=[0, 0.25, 0.5, 0.75, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", alpha=0.19)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Share of returns at or below x")
    fig.text(0.53, 0.10, "One-tick log return / that crop-day’s root-mean-square return",
             ha="center")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center",
               bbox_to_anchor=(0.53, -0.003), ncol=2, frameon=False)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != ARCHIVE_SHA:
            raise ValueError("Expected the frozen Round 3 archive from the Day 37 release")
    with ZipFile(args.archive) as archive:
        samples, daily = collect(archive)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    daily.to_csv(args.out_dir / "spot-returns-daily.csv", index=False)
    draw(samples, args.out_dir / "spot-returns.png")


if __name__ == "__main__":
    main()
