"""Two of the checks registered in sections 16 and 17 for a new live day that the main scripts do not print.

usage: HARVEST_LIVE_DAY=38 temperature_live_checks.py LIVE_DIR TAPE.csv CACHE_DIR OUT_DIR
1. Section 16: the lots-weighted correlation between the side of far-futures takes at the bots' quotes and the
   10-tick temperature forecast, with the forecast shifted by -5 to +5 ticks (registered: peaks at no shift).
2. Section 17: for CARROT and the basket, the share of other days' temperature paths (days 22-37 without the live
   day) whose frozen prediction correlates with the live day's 250-tick changes at least as well as the live day's
   own temperature does. When the live day is 38, Day 37's readings come from $HARVEST_DAY37.
Nothing is refitted: the lag weights and T0 are read from results/temperature-lag-weights.csv and the drift fit from
results/temperature-drift-fit.csv. Writes temperature-shift-dayN.csv and temperature-drift-placebo-dayN.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import weather_common as wc  # noqa: E402

LIVE_DIR, TAPE, CACHE, OUT = sys.argv[1:5]
RES = os.path.join(HERE, "..", "..", "results")
LIVE = wc.LIVE


def forecast(T, T0, w, H, span=50):
    """As in temperature_lag.py."""
    x = (T - T0) ** 2 / 2
    level = pd.Series(x).ewm(span=span, adjust=False).mean().values
    ww = np.concatenate([w, np.zeros(H)])
    k = ww[H:H + len(w)] - w
    p = np.zeros(len(T))
    for i, ki in enumerate(k):
        p[i:] += ki * x[:len(T) - i]
    p -= k.sum() * level
    p[:60] = 0
    return p


W = pd.read_csv(f"{RES}/temperature-lag-weights.csv")
MODEL = {c: (g.T0.iloc[0], g.sort_values("lag").weight.values) for c, g in W.groupby("crop")}

# ---- 1. take side against the shifted forecast
P, t, o = wc.panel(LIVE, LIVE_DIR, TAPE, CACHE)
bid, ask, mid = wc.quotes(P)
T = o["temperature"].astype(float).values
rows = []
for crop in wc.CROPS:
    fut = wc.far_futures(mid.columns, crop, LIVE)
    g = t[t.symbol.isin(fut)].copy()
    k = g.tick.values.astype(int)
    a = np.array([ask[s].values[i] for s, i in zip(g.symbol, k)])
    b = np.array([bid[s].values[i] for s, i in zip(g.symbol, k)])
    g["side"] = np.where(g.price.values >= a, 1, np.where(g.price.values <= b, -1, 0))
    g = g[g.side != 0]
    k = g.tick.values.astype(int)
    F = forecast(T, *MODEL[crop], 10)
    for sh in range(-5, 6):
        f = F[np.clip(k + sh, 0, 9999)]
        c = np.cov(g.side.values, f, aweights=g.quantity.values)
        rows.append(dict(day=LIVE, crop=crop, shift_ticks=sh, corr_side_forecast=c[0, 1] / np.sqrt(c[0, 0] * c[1, 1]), lots=int(g.quantity.sum())))
pd.DataFrame(rows).round(4).to_csv(f"{OUT}/temperature-shift-day{LIVE}.csv", index=False)
print(pd.DataFrame(rows).pivot(index="shift_ticks", columns="crop", values="corr_side_forecast").round(3).to_string())

# ---- 2. other days' temperature paths against the live day's prices
H, SPAN, START = 250, 50, 200
fit = pd.read_csv(f"{RES}/temperature-drift-fit.csv").set_index("product")
i = np.arange(START, 10000 - H, 50)


def S_of(obs):
    return obs["temperature"].astype(float).ewm(span=SPAN, adjust=False).mean().values


rows = []
for prod in ("CARROT", "VEGGIE_BASKET"):
    m = mid[prod].values
    y = m[i + H] - m[i]
    a, b, c = fit.loc[prod, ["a", "b", "c"]]
    S = S_of(o)
    real = np.corrcoef(a + b * S[i] + c * S[i] ** 2, y)[0, 1]
    others = []
    for d in [*range(22, 38)]:
        if d == LIVE:
            continue
        if d == 37:                                     # the other live day's readings, from its own folder
            S2 = S_of(pd.read_csv(f"{os.environ.get('HARVEST_DAY37', '/home/user/data/raw/day37')}/observations_day_37.csv", sep=";"))
        else:
            S2 = S_of(wc.panel(d, LIVE_DIR, TAPE, CACHE)[2])
        others.append(np.corrcoef(a + b * S2[i] + c * S2[i] ** 2, y)[0, 1])
    others = np.array(others)
    rows.append(dict(day=LIVE, product=prod, real_corr=real, placebo_days=len(others), placebo_mean=others.mean(),
                     placebo_max=others.max(), share_at_least_real=(others >= real).mean()))
pd.DataFrame(rows).round(4).to_csv(f"{OUT}/temperature-drift-placebo-day{LIVE}.csv", index=False)
print(pd.DataFrame(rows).round(3).to_string())
