"""Section 17: do spot crops and the basket drift with the level of temperature?

usage: temperature_drift.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR
Fit on days 22-29 only: forward 250-tick mid change = a + b S + c S^2, S = EMA (span 50) of the readings up to the tick.
Then, with those coefficients frozen, per day and product: correlation of the prediction with the realised change
(sampled every 50 ticks), the realised change by temperature band, and a paper rule that holds the limit long when the
prediction is above +theta and short below -theta, taking the best displayed quote, marked at the day's last mid.
Writes temperature-drift.csv (per day and product), temperature-drift-bands.csv and temperature-drift-fit.csv.
"""
import sys

import numpy as np
import pandas as pd

import weather_common as wc

LIVE_DIR, TAPE, CACHE, OUT = sys.argv[1:5]
H, SPAN, START = 250, 50, 200
LIMIT = dict(CARROT=80, POTATO=100, BROCCOLI=40, VEGGIE_BASKET=30)
THETA = {"main": dict(CARROT=1, POTATO=1, BROCCOLI=1, VEGGIE_BASKET=5),          # registered arm
         "wide": dict(CARROT=4, POTATO=4, BROCCOLI=4, VEGGIE_BASKET=20)}        # robustness arm
BANDS = [0, 13, 16, 19, 22, 25, 60]


def smooth(o):
    return o["temperature"].astype(float).ewm(span=SPAN, adjust=False).mean().values


def load(day):
    P, _, o = wc.panel(day, LIVE_DIR, TAPE, CACHE)
    return P, smooth(o)


def fit():
    X, Y = [], {p: [] for p in wc.SPOT}
    for d in wc.FIT:
        P, S = load(d)
        mid = wc.quotes(P)[2]
        i = np.arange(START, 10000 - H)
        X.append(np.column_stack([np.ones(len(i)), S[i], S[i] ** 2]))
        for p in wc.SPOT:
            m = mid[p].values
            Y[p].append(m[i + H] - m[i])
    X = np.vstack(X)
    return {p: np.linalg.lstsq(X, np.concatenate(Y[p]), rcond=None)[0] for p in wc.SPOT}


def paper(P, p, f, theta, delay=0):
    bid, ask = P["bid_price_1"][p].ffill().bfill().values, P["ask_price_1"][p].ffill().bfill().values
    bv, av = P["bid_volume_1"][p].fillna(0).values, P["ask_volume_1"][p].fillna(0).values
    pos, cash, target, lots, turns = 0, 0.0, 0, 0, 0
    for i in range(START + delay, 10000):
        j = i - delay
        new = LIMIT[p] if f[j] > theta else (-LIMIT[p] if f[j] < -theta else target)
        if new != target:
            target, turns = new, turns + 1
        if pos < target:
            q = int(min(target - pos, av[i])); cash -= q * ask[i]; pos += q; lots += q
        elif pos > target:
            q = int(min(pos - target, bv[i])); cash += q * bid[i]; pos -= q; lots += q
    return cash + pos * (bid[-1] + ask[-1]) / 2, lots, turns


coef = fit()
pd.DataFrame([dict(product=p, a=c[0], b=c[1], c=c[2], centre=-c[1] / (2 * c[2])) for p, c in coef.items()]).round(4).to_csv(
    f"{OUT}/temperature-drift-fit.csv", index=False)
rows, bands = [], []
for d in list(wc.FIT) + list(wc.CHECK) + [wc.LIVE]:
    P, S = load(d)
    mid = wc.quotes(P)[2]
    i = np.arange(START, 10000 - H, 50)
    for p in wc.SPOT:
        m = mid[p].values
        f = coef[p][0] + coef[p][1] * S + coef[p][2] * S ** 2
        y = m[i + H] - m[i]
        r = dict(day=d, block=wc.block(d), product=p, mean_temperature=round(S[START:].mean(), 2),
                 corr=np.corrcoef(f[i], y)[0, 1], day_move=m[-1] - m[START])
        for arm, th in THETA.items():
            r[f"paper_{arm}"], r[f"lots_{arm}"], r[f"turns_{arm}"] = paper(P, p, f, th[p])
            r[f"flipped_{arm}"] = paper(P, p, -f, th[p])[0]
        r["paper_main_3_ticks_late"] = paper(P, p, f, THETA["main"][p], delay=3)[0]
        rows.append(r)
        b = pd.cut(S[i], BANDS)
        for band, g in pd.Series(y).groupby(b, observed=True):
            bands.append(dict(day=d, block=wc.block(d), product=p, band=str(band), samples=len(g), mean_move=g.mean()))
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/temperature-drift.csv", index=False)
pd.DataFrame(bands).round(3).to_csv(f"{OUT}/temperature-drift-bands.csv", index=False)
