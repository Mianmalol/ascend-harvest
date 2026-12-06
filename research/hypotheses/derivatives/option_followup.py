"""Same-expiry CARROT F45 diagnostic. See option-followup.md for the decision rule."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from curve import GRID, OWN, extract, fit_predict


ARCHIVE_SHA = "dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04"
FUTURE = "CARROT_F45"
CONTRACT = ("CARROT", 45)
FIT_DAYS = (31, 32, 33)
TEST_DAYS = (34, 35, 36)
AUGMENTED = OWN + ["option_move"]
BLOCK_TICKS = 250
BLOCKS_PER_DAY = len(GRID) // BLOCK_TICKS
REPLICATES = 10_000
SEED = 453136


def collect(archive):
    futures, signals, books = {}, {}, []
    for day in FIT_DAYS + TEST_DAYS:
        frame, pairs, coverage = extract(archive, day)
        futures[day] = frame.loc[frame.symbol.eq(FUTURE)].copy()
        signals[day] = {key: val for key, val in pairs.items() if key[:2] == CONTRACT}
        books.extend(row for row in coverage if (row["crop"], row["expiry"]) == CONTRACT)
    book_frame = pd.DataFrame(books)
    fit = book_frame.loc[book_frame.day.isin(FIT_DAYS)]
    minimum = fit.groupby("strike").two_sided_ticks.min()
    strikes = minimum.index[minimum >= 0.8 * len(GRID)]
    ready, coverage_rows = [], []
    for day, future in futures.items():
        valid_moves = [moves for key, moves in signals[day].items() if key[2] in strikes]
        if not valid_moves:
            raise ValueError(f"No eligible CARROT option pairs on day {day}")
        by_strike = pd.concat(valid_moves, axis=1)
        future["option_move"] = by_strike.median(axis=1)
        future["fresh_strikes"] = by_strike.count(axis=1)
        base = future.dropna(subset=OWN + ["target"])
        common = base.dropna(subset=["option_move"])
        if common.empty:
            raise ValueError(f"No common CARROT F45 rows on day {day}")
        coverage_rows.append({
            "day": day, "period": "fit" if day in FIT_DAYS else "score",
            "own_eligible": len(base), "common_n": len(common),
            "common_fraction": len(common) / len(base), "eligible_strikes": len(valid_moves),
            "mean_fresh_strikes_common": common.fresh_strikes.mean(),
            "mean_spread_common": common.spread.mean(),
        })
        ready.append(common)
    return pd.concat(ready), pd.DataFrame(coverage_rows)


def interval(test):
    # Resample whole fixed clock-time blocks within their observed date.
    # Both squared errors travel together. Empty blocks have zero weight.
    rng = np.random.default_rng(SEED)
    day_means = []
    for day in TEST_DAYS:
        scores = test.loc[test.day.eq(day), "paired_gain"]
        clock_block = scores.index.to_numpy() // (100 * BLOCK_TICKS)
        stats = scores.groupby(clock_block).agg(["sum", "count"])
        stats = stats.reindex(range(BLOCKS_PER_DAY), fill_value=0)
        ids = rng.integers(BLOCKS_PER_DAY, size=(REPLICATES, BLOCKS_PER_DAY))
        totals = stats["sum"].to_numpy()[ids].sum(axis=1)
        counts = stats["count"].to_numpy()[ids].sum(axis=1)
        if (counts == 0).any():
            raise ValueError(f"Empty day bootstrap replicate on day {day}")
        day_means.append(totals / counts)
    return np.quantile(np.mean(day_means, axis=0), [0.025, 0.975])


def evaluate(rows, coverage):
    train = rows.loc[rows.day.isin(FIT_DAYS)]
    test = rows.loc[rows.day.isin(TEST_DAYS)].copy()
    for name, features in (("own", OWN), ("augmented", AUGMENTED)):
        test[name + "_se"] = (test.target - fit_predict(train, test, features))**2
    test["mid_se"] = test.target**2
    test["paired_gain"] = test.own_se - test.augmented_se
    scores = test.groupby("day")[["own_se", "augmented_se", "mid_se", "paired_gain"]].mean()
    daily = coverage.join(scores, on="day")
    means = scores.mean()
    gain = 100 * (1 - means.augmented_se / means.own_se)
    own_wins = int(scores.augmented_se.lt(scores.own_se).sum())
    mid_wins = int(scores.augmented_se.lt(scores.mid_se).sum())
    low, high = interval(test)
    summary = {
        "train_rows": len(train), "score_rows": len(test),
        "own_mse": means.own_se, "augmented_mse": means.augmented_se, "mid_mse": means.mid_se,
        "gain_pct_own": gain, "own_wins": own_wins,
        "gain_pct_mid": 100 * (1 - means.augmented_se / means.mid_se), "mid_wins": mid_wins,
        "own_minus_augmented_mse": means.paired_gain, "paired_p025": low, "paired_p975": high,
        "passes": gain > 2 and own_wins >= 2 and means.augmented_se < means.mid_se and mid_wins >= 2,
    }
    return daily, pd.DataFrame([summary])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args()
    with args.archive.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != ARCHIVE_SHA:
            raise ValueError("Expected the frozen Harvest III Day 37 ZIP")
    with ZipFile(args.archive) as archive:
        rows, coverage = collect(archive)
    daily, summary = evaluate(rows, coverage)
    daily.to_csv(args.out / "option-followup-daily.csv", index=False, float_format="%.10g")
    summary.to_csv(args.out / "option-followup-summary.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main()
