"""Where do prints inside the bots' spread happen, measured from the two-level fair? Writes results/tape-distance.csv."""
import csv, os
import numpy as np
import pandas as pd

from features import prints
from load import SPOT

rows = []
for name, days in {"Round 1 player days": (1, 2, 3), "Round 2 player days": (19, 20, 21), "bot days 22-36": tuple(range(22, 37))}.items():
    for prod in SPOT:
        parts = []
        for d in days:
            t, f, b = prints(d, prod)
            t["dist"] = (t.price - f.reindex(t.tick).values).abs()
            parts.append(t[["quantity", "touch", "dist"]])
        t = pd.concat(parts)
        ins = t[~t.touch]
        tot = t.quantity.sum()
        share = lambda m: round(float(ins.quantity[m].sum() / ins.quantity.sum()), 3) if len(ins) else ""
        rows.append([name, prod, round(tot / len(days)), round(float(ins.quantity.sum() / tot), 3),
                     share(ins.dist <= 0.75), share(ins.dist <= 1.25), share(ins.dist <= 1.75)])
        print(rows[-1])
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "tape-distance.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["sample", "product", "lots_per_day", "share_inside_spread", "inside_within_0.75_of_fair", "inside_within_1.25", "inside_within_1.75"])
    w.writerows(rows)
