"""Review 9, item 4: how firm is the per-day difference? An independent calculation from results/patient-replay.csv.

usage: stats.py [REPLAY.csv] [DECOMPOSE.csv]
Mean, standard error, exact two-sided and one-sided sign-flip p values (every assignment of signs to the days), a
bootstrap interval of the mean (20,000 resamples of days, seed 9), leave-one-day-out means, and the share of the sum
owed to the largest days. With DECOMPOSE.csv (from decompose.py) the same mean and standard error for each part.
"""
import itertools
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "results", "patient-replay.csv")).set_index("day")


def signflip(x):
    x = np.asarray(x, float)
    m = abs(x.mean())
    signs = np.array(list(itertools.product((1, -1), repeat=len(x))))
    means = (signs * x).mean(axis=1)
    return (np.abs(means) >= m - 1e-9).mean(), (means >= x.mean() - 1e-9).mean()


def report(name, x):
    x = np.asarray(x, float)
    n = len(x)
    se = x.std(ddof=1) / np.sqrt(n)
    two, one = signflip(x)
    rng = np.random.default_rng(9)
    boot = rng.choice(x, (20000, n)).mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    order = np.sort(x)[::-1]
    loo = [(x.sum() - v) / (n - 1) for v in x]
    print(f"{name}: n {n}, mean {x.mean():+,.0f}, SE {se:,.0f}, t {x.mean() / se:.2f}, median {np.median(x):+,.0f}, ahead {int((x > 0).sum())};"
          f" sign-flip p two-sided {two:.3f}, one-sided {one:.3f}; bootstrap 95% of the mean {lo:+,.0f} to {hi:+,.0f}, share of resamples at or below 0: {(boot <= 0).mean():.3f},"
          f" below 1,000: {(boot < 1000).mean():.3f}")
    print(f"    largest day {order[0]:+,.0f} = {order[0] / x.sum():.0%} of the sum, two largest {order[:2].sum() / x.sum():.0%}; leave one day out: mean from {min(loo):+,.0f} to {max(loo):+,.0f};"
          f" without the best and the worst day {(x.sum() - x.max() - x.min()) / (n - 2):+,.0f}")


for name, sl in (("days 30-36", (30, 36)), ("days 22-29", (22, 29)), ("days 22-36", (22, 36))):
    report(name, R.loc[sl[0]:sl[1], "diff"])
if len(sys.argv) > 2:
    D = pd.read_csv(sys.argv[2])
    parts = ["diff", "cheaper", "drift", "unmatched", "other_takes", "resting", "position"]
    day = D.groupby("day")[parts].sum()
    day["cheaper+drift"] = day.cheaper + day.drift
    day["takes (cheaper+drift+one arm only)"] = day.cheaper + day.drift + day.unmatched
    day["rest (other takes, resting, position)"] = day.other_takes + day.resting + day.position
    for name, sl in (("days 30-36", (30, 36)), ("days 22-29", (22, 29)), ("days 22-36", (22, 36))):
        v = day.loc[sl[0]:sl[1]]
        print(f"\n{name}: mean (SE) [min, max] of each part, a day")
        for c in v.columns:
            x = v[c]
            print(f"    {c:42s} {x.mean():+8,.0f} ({x.std(ddof=1) / np.sqrt(len(x)):,.0f})  [{x.min():+,.0f}, {x.max():+,.0f}]  ahead {int((x > 0).sum())} of {len(x)}")
