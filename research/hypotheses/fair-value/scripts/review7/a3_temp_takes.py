"""A3: Day 38 lots-weighted correlation of far-futures take side with the frozen 10-tick temperature forecast, by crop;
shifted -5..+5; 5-tick forecast correlation. Forecast written independently (direct sum), frozen weights/T0 from the CSV."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
from common import *
MODEL = frozen_lag_model()
print({c: (T0, round(w.sum(), 5), len(w), int(np.argmax(w))) for c, (T0, w) in MODEL.items()})

def wcorr(a, b, w):
    a = a - np.average(a, weights=w); b = b - np.average(b, weights=w)
    return np.sum(w * a * b) / np.sqrt(np.sum(w * a * a) * np.sum(w * b * b))

def run(d, tape_kind="ours removed"):
    W = load_book(f"{live_dir(d)}/prices_day_{d}.csv")
    t, t_all, m, info = tape_minus_ours(d, W)
    tape = t if tape_kind == "ours removed" else t_all
    o = pd.read_csv(f"{live_dir(d)}/observations_day_{d}.csv", sep=";")
    assert (o.timestamp.values == np.arange(10000) * 100).all()
    T = o.temperature.astype(float).values
    cols = list(W["ask_price_1"].columns)
    res = {}
    for crop in CROPS:
        T0, w = MODEL[crop]
        F10 = forecast_direct(T, T0, w, 10)
        F5 = forecast_direct(T, T0, w, 5)
        fs = far_futures(cols, crop, d)
        avg = W["mid"][fs].mean(axis=1).values
        i = np.arange(100, 10000 - 5)
        c5 = np.corrcoef(F5[i], avg[i + 5] - avg[i])[0, 1]
        g = tape[tape.symbol.isin(fs)]
        side, at, _, _ = classify(g.symbol.values, g.tick.values, g.price.values.astype(float), W)
        keep = side != 0
        k = g.tick.values[keep]; s = side[keep]; q = g.quantity.values[keep].astype(float)
        shifts = {}
        for sh in range(-5, 6):
            kk = np.clip(k + sh, 0, 9999)
            f = F10[kk]; ok = ~np.isnan(f)
            shifts[sh] = wcorr(s[ok].astype(float), f[ok], q[ok])
        # buy share by forecast band (pooled over crops later)
        res[crop] = dict(c5=c5, lots=q.sum(), shifts=shifts, k=k, s=s, q=q, f=F10[k], fs=fs)
    return res

for d in (38, 37):
    R = run(d)
    print(f"\nDay {d} (ours removed)")
    for c, r in R.items():
        sh = r["shifts"]; best = max(sh, key=sh.get)
        print(f" {c}: 5-tick forecast corr {r['c5']:.3f}; lots {int(r['lots'])}; side~forecast(10) {sh[0]:+.3f}; peak at shift {best}; "
              + " ".join(f"{k:+d}:{v:+.2f}" for k, v in sh.items()))
    if d == 38:
        k = np.concatenate([r["k"] for r in R.values()]); s = np.concatenate([r["s"] for r in R.values()])
        q = np.concatenate([r["q"] for r in R.values()]); f = np.concatenate([r["f"] for r in R.values()])
        ok = ~np.isnan(f)
        bins = pd.cut(f[ok], [-99, -2, -1, -0.5, 0.5, 1, 2, 99])
        df = pd.DataFrame(dict(b=bins, buy=q[ok] * (s[ok] > 0), all=q[ok]))
        g = df.groupby("b", observed=True).sum()
        print(" buy shares by band:", (g.buy / g["all"]).round(2).tolist())
R = run(38, "published")
print("\nDay 38 published tape: side~forecast", {c: round(r["shifts"][0], 3) for c, r in R.items()})
