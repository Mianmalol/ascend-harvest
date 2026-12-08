"""Section 14b: exit rules for rule v0, on bot days 22-36. Variants and pass rule fixed in the note before the run.

usage: exits.py check        (engine check: X0 must equal follow-per-day.csv, X1 must equal follow.run(hold=False))
       exits.py              (writes ../results/exits-by-day.csv, exits-summary.csv)

Entry is rule v0's in every variant: full limit while the tally is beyond the threshold. Variants differ in what
happens once the tally is back inside the threshold ("quiet"). T is in units of the look-ahead: 200 ticks for spot and
the basket, 1,000 for futures. An exit only ever reduces the position.
"""
import sys

import numpy as np
import pandas as pd

import follow
import weights
from common import CROPS, FUT_LIM, LIM, RESULTS, col, futs

N, THR = follow.N, 0.5


def plan(s, limit, unit, mult=None, tiers=1):
    """Per tick: (target, reduce_only). NaN target = keep the position. mult None = never exit (rule v0)."""
    tgt, red = np.full(N, np.nan), np.zeros(N, bool)
    sign, quiet = 0, 0
    for i in range(N):
        if s[i] >= THR or s[i] <= -THR:
            sign, quiet = (1 if s[i] > 0 else -1), 0
            tgt[i] = sign * limit
        elif sign and mult is not None:
            quiet += 1
            T = mult * unit
            k = tiers if T == 0 else min(tiers, quiet // T)
            if k >= 1:
                tgt[i], red[i] = sign * round(limit * (1 - k / tiers)), True
    return tgt, red


def trade(d, sym, tgt, red):
    b, a, m = col(d, sym, "b1"), col(d, sym, "a1"), col(d, sym)
    bv, av = col(d, sym, "bid_volume_1"), col(d, sym, "ask_volume_1")
    pos, cash, lots = 0, 0.0, 0
    for i in range(N):
        t = tgt[i]
        if np.isnan(t):
            continue
        if red[i]:                                           # an exit never adds: cap the size held at the tier's size
            t = np.sign(pos) * min(abs(pos), abs(t))
        if t > pos and not np.isnan(a[i]):
            q = int(min(t - pos, av[i])); pos += q; cash -= q * a[i]; lots += q
        elif t < pos and not np.isnan(b[i]):
            q = int(min(pos - t, bv[i])); pos -= q; cash += q * b[i]; lots += q
    return cash + pos * follow.MARKS.get((d, sym), m[~np.isnan(m)][-1]), lots


def run(d, **kw):
    A, U, K, _ = weights.tallies(d, weights.V0)
    out = dict(day=d, spot=0.0, futures=0.0, basket=0.0, lots=0)
    for c in CROPS:
        p, v = trade(d, c, *plan(A[c], LIM[c], 200, **kw)); out["spot"] += p; out["lots"] += v
        for e, s in futs(d, c):
            if e + 1 - d <= 1:
                continue
            p, v = trade(d, s, *plan(U[c], FUT_LIM[c], 1000, **kw)); out["futures"] += p; out["lots"] += v
    p, v = trade(d, "VEGGIE_BASKET", *plan(K, LIM["VEGGIE_BASKET"], 200, **kw)); out["basket"] = p; out["lots"] += v
    out["total"] = out["spot"] + out["futures"] + out["basket"]
    return out


VARIANTS = [
    ("X0 hold until the confidence turns (rule v0)", {}),
    ("X1 exit as soon as the confidence is back inside the threshold", dict(mult=0)),
    ("X2 exit all at once, 1 look-ahead after it went quiet", dict(mult=1)),
    ("X2 exit all at once, 2 look-aheads after", dict(mult=2)),
    ("X2 exit all at once, 5 look-aheads after", dict(mult=5)),
    ("X3 exit in thirds at 1, 2 and 3 look-aheads after", dict(mult=1, tiers=3)),
]

if __name__ == "__main__":
    if "check" in sys.argv:
        ref = pd.read_csv(f"{RESULTS}/follow-per-day.csv").set_index("day")["total"]
        for d in (22, 29, 33):
            print(d, round(run(d)["total"]), round(ref.loc[d]), "|", round(run(d, mult=0)["total"]), round(follow.run(d, hold=False)["total"]))
        sys.exit()
    days, by = range(22, 37), {}
    for name, kw in VARIANTS:
        by[name] = pd.DataFrame([run(d, **kw) for d in days]).set_index("day")
    pd.DataFrame({k: v["total"].round(0) for k, v in by.items()}).to_csv(f"{RESULTS}/exits-by-day.csv")
    base, rows = by[VARIANTS[0][0]]["total"], []
    for name, _ in VARIANTS:
        R = by[name]
        rows.append(dict(variant=name, total_22_29=round(R.loc[22:29, "total"].mean()), total_30_36=round(R.loc[30:36, "total"].mean()),
                         spot=round(R["spot"].mean()), futures=round(R["futures"].mean()), basket=round(R["basket"].mean()),
                         days_positive=int((R["total"] > 0).sum()), days_above_v0=int((R["total"] > base).sum()),
                         worst_day=round(R["total"].min()), sd_across_days=round(R["total"].std(ddof=1)), lots_per_day=round(R["lots"].mean())))
    S = pd.DataFrame(rows); S.to_csv(f"{RESULTS}/exits-summary.csv", index=False)
    pd.set_option("display.width", 250); print(S.to_string(index=False))
