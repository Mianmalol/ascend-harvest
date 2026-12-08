"""Section 19: a local replay's P&L by crop and family, from the fill logs replay_named.py writes with --fills DIR.

usage: python3 by_crop.py FILLS_DIR [OUT.csv]     (FILLS_DIR holds day_<day>.csv; positions valued at the closing mid)
"""
import sys

import pandas as pd

from common import CROPS, RESULTS, col

src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else f"{RESULTS}/listen-v1-local-by-crop.csv"
rows = []
for d in range(22, 37):
    f = pd.read_csv(f"{src}/day_{d}.csv", sep=";")
    f["cash"] = -f.quantity * f.price
    r = {"day": d}
    for name, sel in [(f"{c}_{k}", (f["product"] == c) if k == "spot" else f["product"].str.startswith(c + "_F") & ~f["product"].str.endswith(f"_F{d}"))
                      for c in CROPS for k in ("spot", "futures")] + [("basket", f["product"] == "VEGGIE_BASKET")]:
        g = f[sel].groupby("product").agg(cash=("cash", "sum"), pos=("quantity", "sum"))
        r[name] = round(sum(row.cash + row.pos * col(d, s)[-1] for s, row in g.iterrows()))
    rows.append(r)
R = pd.DataFrame(rows)
R.to_csv(out, index=False)
print(R.to_string(index=False))
print(R.drop(columns="day").mean().round().to_string())
