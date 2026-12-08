"""Null check: can the informed bots be picked out of the anonymous public tape by the size of the print?

usage: tape_size.py          (reads HARVEST_NPZ, writes ../results/tape-size.csv)
Prints at or through a bot quote on days 22-36, by lots in the print: move in the taker's direction after 200 and
1,000 ticks. If the bots that know the price traded a size of their own, some size would stand out. None does.
"""
import numpy as np
import pandas as pd

from common import BOT_DAYS, D, RESULTS, col, day, kind_of

rows = []
for d in BOT_DAYS:
    r, t = day(d), pd.read_pickle(f"{D}/t{d}.pkl")
    ti, si = (t["timestamp"].values // 100).astype(int), t["symbol"].map(r["ix"]).values.astype(int)
    side = np.where(t["price"].values >= r["a1"][ti, si], 1, np.where(t["price"].values <= r["b1"][ti, si], -1, 0))
    t = t.assign(tick=ti, side=side, kind=t["symbol"].map(kind_of))
    t = t[(t.side != 0) & (t.kind != "options")]
    for sym, g in t.groupby("symbol"):
        m, tk = col(d, sym), g["tick"].values
        for h in (200, 1000):
            ok = tk + h <= 9999
            rows.append(pd.DataFrame(dict(kind=g["kind"].values[ok], lots=np.minimum(g["quantity"].values[ok], 13),
                                          horizon=h, move=g["side"].values[ok] * (m[tk[ok] + h] - m[tk[ok]]))))
R = pd.concat(rows).dropna()
out = R.groupby(["kind", "horizon", "lots"])["move"].agg(mean="mean", n="count",
                                                          se=lambda v: v.std() / np.sqrt(len(v))).round(3).reset_index()
out["lots"] = out["lots"].map(lambda q: "13+" if q == 13 else str(q))
out.to_csv(f"{RESULTS}/tape-size.csv", index=False)
print(out[out.horizon == 200].pivot(index="lots", columns="kind", values="mean").to_string())
