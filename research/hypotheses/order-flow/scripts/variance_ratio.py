"""Is the fair a random walk, and does it move more on player days? Writes results/variance-ratio.csv.

If players' trades pushed prices around on top of the bots' own process, variance per tick at long horizons
would be higher on player days. It is not: the variance per tick is the same at 5 ticks and lower, not higher,
at 1,000 ticks.
"""
import csv, os
import numpy as np

from features import fair_book
from load import SPOT

SAMPLES = {"bot days 22-36": tuple(range(22, 37)), "Round 1 player days": (1, 2, 3), "Round 2 player days": (19, 20, 21)}
HS = (5, 50, 200, 1000)
rows = []
for prod in SPOT:
    for name, days in SAMPLES.items():
        v = {h: [] for h in HS}
        for d in days:
            x = fair_book(d, prod)[0].values
            for h in HS:
                v[h].append(np.var(x[h:] - x[:-h]) / h)
        base = float(np.mean(v[5]))
        rows.append([prod, name, len(days), round(base, 3)] + [round(float(np.mean(v[h])) / base, 3) for h in HS[1:]])
        print(rows[-1], flush=True)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "variance-ratio.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["product", "sample", "days", "variance_per_tick_at_5", "ratio_at_50", "ratio_at_200", "ratio_at_1000"])
    w.writerows(rows)
