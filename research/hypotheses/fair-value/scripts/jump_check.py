"""Section 20, check J3 and the firing table: what the jump rule did, read from a run's own fills.

usage: python3 jump_check.py FILLS_DIR [OUT.csv] [--days 22-36]
       FILLS_DIR holds day_<day>.csv (timestamp;product;quantity;price;counterparty; quantity signed, ours), as written by
       replay_named.py --fills or exported from an official backtest.

A firing is a tick after B33 traded on our BROCCOLI quote on which BROCCOLI's midpoint had not yet moved 8 points its
way: the tick the rule takes on. It is right if the midpoint moves 8 or more that way on the next tick. Lots are our
fills on that tick, that way, at or through the bots' best quote, in BROCCOLI, its futures not expiring that day and
the basket; their gain is counted to the next tick's midpoint, before the cost of handing them back.
"""
import sys

import numpy as np
import pandas as pd

from common import RESULTS, col, futs

JUMP_MIN = 8
args = [a for a in sys.argv[1:] if not a.startswith("--")]
src = args[0]
out = args[1] if len(args) > 1 else None
days = range(22, 37)
if "--days" in sys.argv:
    lo, _, hi = sys.argv[sys.argv.index("--days") + 1].partition("-")
    days = range(int(lo), int(hi or lo) + 1)
rows = []
for d in days:
    f = pd.read_csv(f"{src}/day_{d}.csv", sep=";")
    f["t"] = f.timestamp // 100
    sp = col(d, "BROCCOLI")
    dm = np.diff(sp)
    jt = np.where(np.abs(dm) >= JUMP_MIN)[0] + 1
    prods = {"BROCCOLI": "spot", "VEGGIE_BASKET": "basket"}
    prods.update({s: "futures" for e, s in futs(d, "BROCCOLI") if e > d})
    b = f[(f.counterparty == "B33") & (f["product"] == "BROCCOLI")]
    heard = b.groupby("t").quantity.sum()                       # our quantity: negative when B33 bought from us
    r = dict(day=d, jumps=len(jt), b33_fills=len(b), firings=0, right=0, late=0, lots_spot=0, lots_futures=0, lots_basket=0, gain=0.0, wrong_cost=0.0)
    fired = set()
    for t0, q in heard.items():
        t, w = t0 + 1, -np.sign(q)
        if not w or t >= len(sp) - 1:
            continue
        if w * (sp[t] - sp[t - 1]) >= JUMP_MIN:                 # the jump had already shown when the fill was seen
            r["late"] += 1
            continue
        r["firings"] += 1
        fired.add(t)
        ok = w * (sp[t + 1] - sp[t]) >= JUMP_MIN
        r["right"] += int(ok)
        g = f[(f.t == t) & f["product"].isin(prods) & (np.sign(f.quantity) == w)]
        for row in g.itertuples():
            bb, ba = col(d, row.product, "b1")[t], col(d, row.product, "a1")[t]
            if (w > 0 and row.price >= ba) or (w < 0 and row.price <= bb):
                r["lots_" + prods[row.product]] += abs(row.quantity)
                v = row.quantity * (col(d, row.product)[t + 1] - row.price)
                r["gain"] += v
                if not ok:
                    r["wrong_cost"] += v
    r["jumps_fired_on"] = int(sum((j - 1) in fired for j in jt))
    rows.append(r)
R = pd.DataFrame(rows).round(0)
print(R.to_string(index=False))
for name, g in (("22-29", R[R.day <= 29]), ("30-36", R[(R.day >= 30) & (R.day <= 36)]), ("37", R[R.day == 37])):
    if len(g):
        n = max(1, int(g.firings.sum()))
        print(f"days {name}: {int(g.jumps.sum())} jumps, fired before {int(g.jumps_fired_on.sum())}; {int(g.firings.sum())} firings, {int(g.right.sum())} right ({g.right.sum() / n:.0%}); "
              f"lots a firing: spot {g.lots_spot.sum() / n:.1f}, futures {g.lots_futures.sum() / n:.1f}, basket {g.lots_basket.sum() / n:.1f}; "
              f"gain {g.gain.sum() / len(g):,.0f} a day, {g.gain.sum() / n:,.0f} a firing")
if out:
    R.to_csv(out if "/" in out else f"{RESULTS}/{out}", index=False)
