"""A2: takes at the bots' quotes on Day 38 with our takes removed; result after 500 ticks and at close (mid prices)."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
from common import *
d = int(sys.argv[1]) if len(sys.argv) > 1 else 38
W = load_book(f"{live_dir(d)}/prices_day_{d}.csv")
t, t_all, m, info = tape_minus_ours(d, W)
print(info)
mid = W["mid"]; col = {s: j for j, s in enumerate(mid.columns)}; M = mid.values
for name, tape in (("ours removed", t), ("published", t_all)):
    side, at, aa, bb = classify(tape.symbol.values, tape.tick.values, tape.price.values.astype(float), W)
    j = np.array([col[s] for s in tape.symbol]); k = tape.tick.values; px = tape.price.values.astype(float); q = tape.quantity.values
    paid = side * (px - (aa + bb) / 2) * q
    g100 = side * (M[np.minimum(k + 100, 9999), j] - px) * q
    g500 = side * (M[np.minimum(k + 500, 9999), j] - px) * q
    gcl = side * (M[9999, j] - px) * q
    df = pd.DataFrame(dict(kind=[kind(s) for s in tape.symbol], at=at, through=(side != 0) & ~at, lots=q, paid=paid, g100=g100, g500=g500, gcl=gcl))
    for lab, sel in (("at best only", df["at"]), ("at or through", df["at"] | df["through"])):
        s = df[sel].groupby("kind")[["lots", "paid", "g100", "g500", "gcl"]].sum()
        out = pd.DataFrame(dict(lots=s.lots, paid_per_lot=(s.paid / s.lots).round(2), r100=(s.g100 / s.lots).round(2), r500=(s.g500 / s.lots).round(2),
                                total500=s.g500.round(0), total_close=s.gcl.round(0)))
        print(f"\n== {name}, {lab}"); print(out.to_string()); print("ALL total500", round(s.g500.sum()), " close", round(s.gcl.sum()), " lots", s.lots.sum())
