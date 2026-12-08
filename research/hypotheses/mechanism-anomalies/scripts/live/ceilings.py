"""Section 16, background: how large is the prize for knowing direction, and how much of a crop moves as one factor?

usage: ceilings.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR        (bot days 22-29 only)
ceilings.csv: a trader that knows each product's mid H ticks ahead, holds the position limit by the sign of that move
when it exceeds the full spread, and pays half the spread per lot traded. An upper bound, not a strategy.
shared-factor.csv: for each crop's spot and five far futures, the first factor's share of variance, the correlation of
spot with the futures average and among the futures, at changes over 1, 20, 100 and 500 ticks; basket against its parts.
"""
import sys

import numpy as np
import pandas as pd

import weather_common as wc

LIVE_DIR, TAPE, CACHE, OUT = sys.argv[1:5]
LIMIT = dict(CARROT=80, POTATO=100, BROCCOLI=40, VEGGIE_BASKET=30)
FUT_LIMIT = dict(CARROT=30, POTATO=40, BROCCOLI=15)
PARTS = dict(CARROT=2, POTATO=3, BROCCOLI=1)


def oracle(m, half, lim, H):
    n = len(m)
    ahead = np.empty(n)
    ahead[:n - H] = m[H:] - m[:n - H]
    ahead[n - H:] = m[-1] - m[n - H:]
    pos, pnl = 0, 0.0
    for t in range(n - 1):
        target = lim if ahead[t] > 2 * half[t] else (-lim if ahead[t] < -2 * half[t] else pos)
        if target != pos:
            pnl -= abs(target - pos) * half[t]
            pos = target
        pnl += pos * (m[t + 1] - m[t])
    return pnl


ceil, fac = [], []
for d in wc.FIT:
    P, _, _ = wc.panel(d, LIVE_DIR, TAPE, CACHE)
    bid, ask, mid = wc.quotes(P)
    half = (ask - bid) / 2
    for H in (20, 200, 1000):
        for p in wc.SPOT:
            ceil.append(dict(day=d, ticks_ahead=H, leg="basket" if p == "VEGGIE_BASKET" else "spot", pnl=oracle(mid[p].values, half[p].values, LIMIT[p], H)))
        for crop in wc.CROPS:
            for s in wc.far_futures(mid.columns, crop, d):
                ceil.append(dict(day=d, ticks_ahead=H, leg="futures", pnl=oracle(mid[s].values, half[s].values, FUT_LIMIT[crop], H)))
    for crop in wc.CROPS:
        fs = wc.far_futures(mid.columns, crop, d)
        for h in (1, 20, 100, 500):
            R = mid[[crop] + fs].diff(h).iloc[h::max(1, h // 2)].dropna()
            ev = np.linalg.eigvalsh(np.corrcoef(R.values.T))[::-1]
            fac.append(dict(day=d, group=crop, ticks=h, first_factor_share=ev[0] / ev.sum(),
                            corr_spot_futures=np.corrcoef(R[crop], R[fs].mean(axis=1))[0, 1],
                            corr_among_futures=np.mean([np.corrcoef(R[a], R[b])[0, 1] for i, a in enumerate(fs) for b in fs[i + 1:]])))
    parts = sum(k * mid[c] for c, k in PARTS.items())
    for h in (1, 20, 100):
        a, b = mid["VEGGIE_BASKET"].diff(h).iloc[h::max(1, h // 2)].dropna(), parts.diff(h).iloc[h::max(1, h // 2)].dropna()
        fac.append(dict(day=d, group="basket vs its parts", ticks=h, corr_spot_futures=np.corrcoef(a, b)[0, 1]))
c = pd.DataFrame(ceil).groupby(["ticks_ahead", "leg", "day"]).pnl.sum().reset_index()
c.groupby(["ticks_ahead", "leg"]).pnl.agg(["mean", "min", "max"]).round(0).reset_index().to_csv(f"{OUT}/ceilings.csv", index=False)
pd.DataFrame(fac).groupby(["group", "ticks"]).mean(numeric_only=True).drop(columns="day").round(3).reset_index().to_csv(f"{OUT}/shared-factor.csv", index=False)
