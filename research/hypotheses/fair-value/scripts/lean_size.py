"""Section 25: size a temperature lean on the entry's stale positions before building it. Paper, design days only.

usage: lean_size.py [--days 22-29] [--out FILE.csv] [--every]
For each spot crop and the basket, two paper position paths are run on the entry's own sides and confidence (from
the local replay, as in spread_bill.py) and the day's mids:
  entry  aim = side x (limit - 2) while a side is set; otherwise keep the position.
  lean   the same, but once the lapsed side's confidence has faded below THR/8 (the slow exit's condition, section 23)
         and the temperature drift prediction of the mechanism note's section 17 (frozen fit, days 22-29) is beyond
         its registered threshold (1 for crops, 5 for the basket), aim at the prediction's sign; inside it, keep.
         A trusted bot's side always wins.
Moves are instant and pay half the bots' spread a lot. The paths are not the trader's (no listening constraints, no
partial fills), so only the difference between the two is read.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay_named  # noqa: E402
from spread_bill import ENTRY, Probe, days_arg  # noqa: E402

FIT = os.path.join(HERE, "..", "..", "mechanism-anomalies", "results", "temperature-drift-fit.csv")
THETA = {"CARROT": 1.0, "POTATO": 1.0, "BROCCOLI": 1.0, "VEGGIE_BASKET": 5.0}
AIM = {"CARROT": 78, "POTATO": 98, "BROCCOLI": 38, "VEGGIE_BASKET": 28}
GROUP = {"CARROT": 0, "POTATO": 1, "BROCCOLI": 2, "VEGGIE_BASKET": 3}
OUT_FRACTION, THR = 1 / 8, 0.5


def one(job):
    d, every = job                                   # every: lean on every tick with no side set, not only stale ones
    r = replay_named.run(ENTRY, d, (), probe=Probe())
    p = pd.read_csv(f"{replay_named.R3}/prices_round_3_day_{d}.csv", sep=";", usecols=["timestamp", "product", "bid_price_1", "ask_price_1"])
    o = pd.read_csv(f"{replay_named.R3}/observations_round_3_day_{d}.csv", sep=";")
    S = o.sort_values("timestamp")["temperature"].astype(float).ewm(span=50, adjust=False).mean().values
    fit = pd.read_csv(FIT).set_index("product")
    rows = []
    for prod, g in GROUP.items():
        j = list(r["grp"]).index(g)                      # spot crops and the basket are one product per group
        m = pd.Series(r["mid"][:, j]).ffill().bfill().values
        dm = np.append(np.diff(m), 0.0)
        q = p[p["product"] == prod].sort_values("timestamp")
        hs = ((q.ask_price_1 - q.bid_price_1) / 2).ffill().bfill().values
        a, b, c = fit.loc[prod, ["a", "b", "c"]]
        f = a + b * S + c * S ** 2
        side, conf = r["side"][:, g], r["conf"][:, g]
        res = {}
        for arm in ("entry", "lean"):
            pos, was, cost, pnl = 0.0, 0, 0.0, 0.0
            for t in range(len(m)):
                if side[t] in (1, -1):
                    tgt, was = side[t] * AIM[prod], side[t]
                else:
                    tgt = pos
                    if arm == "lean" and (every or (was and was * conf[t] < OUT_FRACTION * THR)) and abs(f[t]) > THETA[prod]:
                        tgt = np.sign(f[t]) * AIM[prod]
                cost += abs(tgt - pos) * hs[t]
                pos = tgt
                pnl += pos * dm[t]
            res[arm] = pnl - cost
        rows.append(dict(day=d, product=prod, entry=round(res["entry"]), lean=round(res["lean"]), lean_minus_entry=round(res["lean"] - res["entry"])))
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-29")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "results", "lean-size.csv"))
    ap.add_argument("--every", action="store_true")
    a = ap.parse_args()
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        t = pd.DataFrame([x for rows in ex.map(one, [(d, a.every) for d in days_arg(a.days)]) for x in rows])
    t.to_csv(a.out, index=False)
    print(t.pivot(index="day", columns="product", values="lean_minus_entry").to_string())
    print(t.groupby("product")[["entry", "lean", "lean_minus_entry"]].mean().round(0).to_string())
