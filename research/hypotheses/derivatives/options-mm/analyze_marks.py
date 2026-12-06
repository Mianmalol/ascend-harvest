"""Compare the exchange's option close marks with the market's own implied volatility.

Inputs: results/option-close-marks.txt (from the one-lot probe, see README) and the round 3 archive directory.
Output: results/mark-vol.csv, one row per crop, expiry and day.

    python3 research/hypotheses/derivatives/options-mm/analyze_marks.py data/raw/round_3 \
        research/hypotheses/derivatives/options-mm/results
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

RATE = 0.185
CROP = {"C": "CARROT", "P": "POTATO", "B": "BROCCOLI"}


def b76(F, K, T, v, df, call):
    s = v * math.sqrt(T)
    d1 = (math.log(F / K) + 0.5 * s * s) / s
    d2 = d1 - s
    return df * (F * norm.cdf(d1) - K * norm.cdf(d2)) if call else df * (K * norm.cdf(-d2) - F * norm.cdf(-d1))


def iv(p, F, K, T, df, call):
    if p <= b76(F, K, T, 1e-4, df, call) + 1e-9:
        return float("nan")
    try:
        return brentq(lambda v: b76(F, K, T, v, df, call) - p, 1e-4, 20)
    except ValueError:
        return float("nan")


def b76v(F, K, T, v, DF, call):
    s = v * np.sqrt(T)
    d1 = (np.log(F / K) + 0.5 * s * s) / s
    d2 = d1 - s
    return np.where(call, DF * (F * norm.cdf(d1) - K * norm.cdf(d2)), DF * (K * norm.cdf(-d2) - F * norm.cdf(-d1)))


def ivv(p, F, K, T, DF, call):
    lo, hi = np.full_like(p, 0.01), np.full_like(p, 8.0)
    for _ in range(60):
        mid = (lo + hi) / 2
        v = b76v(F, K, T, mid, DF, call)
        hi = np.where(v > p, mid, hi)
        lo = np.where(v > p, lo, mid)
    return (lo + hi) / 2


def sym(crop, e, cp, K):
    return f"{crop}_{cp}{'' if e == 33 else e}_{K}"


def load_marks(path):
    rows = []
    for line in open(path):
        day, rest = line.strip().split("|")
        for ser in rest.split():
            key, F, DF, ks = ser.split(":")
            for kv in ks.split(","):
                k, c = kv.split("=")
                rows.append(dict(day=int(day), crop=CROP[key[0]], exp=int(key[1:]), K=int(k), F_mark=float(F),
                                 DF=float(DF), C_mark=float(c)))
    return pd.DataFrame(rows)


def mark_vs_close(marks, data):
    """Per strike: implied vol of the close mark and of the last market midpoints."""
    out = []
    for day, g in marks.groupby("day"):
        px = pd.read_csv(data / f"prices_round_3_day_{day}.csv", sep=";")
        last = px[px.timestamp == px.timestamp.max()].set_index("product")
        for (crop, e), s in g.groupby(["crop", "exp"]):
            T = (e + 1 - day - 0.9999) / 365
            if T < 0.5 / 365:
                continue
            DFm = s.DF.iloc[0]
            fk = [r.K + (last.loc[sym(crop, e, "C", r.K)].mid_price - last.loc[sym(crop, e, "P", r.K)].mid_price) / DFm
                  for r in s.itertuples()]
            Fmid = float(np.nanmedian(fk))
            for r in s.itertuples():
                cm = last.loc[sym(crop, e, "C", r.K)].mid_price
                pm = last.loc[sym(crop, e, "P", r.K)].mid_price
                if r.K >= r.F_mark:
                    ivm = iv(r.C_mark, r.F_mark, r.K, T, DFm, True)
                else:
                    ivm = iv(r.C_mark - DFm * (r.F_mark - r.K), r.F_mark, r.K, T, DFm, False)
                ivq = iv(cm, Fmid, r.K, T, DFm, True) if r.K >= Fmid else iv(pm, Fmid, r.K, T, DFm, False)
                out.append(dict(day=day, crop=crop, exp=e, K=r.K, F_mark=r.F_mark, F_mid=Fmid, iv_mark=ivm, iv_mid=ivq))
    return pd.DataFrame(out)


def atm_paths(data, days):
    """At-the-money implied vol of each series every 20 ticks."""
    rows = []
    for day in days:
        px = pd.read_csv(data / f"prices_round_3_day_{day}.csv", sep=";",
                         usecols=["timestamp", "product", "mid_price"])
        px = px[px.timestamp % 2000 == 0]
        opt = px[px["product"].str.contains(r"_[CP]\d*_")].copy()
        pr = opt["product"].str.extract(r"([A-Z]+)_([CP])(\d*)_(\d+)")
        opt["crop"], opt["cp"] = pr[0], pr[1]
        opt["exp"] = pr[2].replace("", "33").astype(int)
        opt["K"] = pr[3].astype(int)
        for (crop, e), g in opt.groupby(["crop", "exp"]):
            if e <= day:
                continue
            w = g.pivot_table(index=["timestamp", "K"], columns="cp", values="mid_price").dropna().reset_index()
            T = (e + 1 - day - w.timestamp / 1e6) / 365
            DF = np.exp(-RATE * T)
            w["F"] = w.timestamp.map((w.K + (w.C - w.P) / DF).groupby(w.timestamp).median())
            w["T"], w["DF"] = T, DF
            w["dist"] = (w.K - w.F).abs()
            w = w.sort_values(["timestamp", "dist"]).groupby("timestamp").head(2)
            call = (w.K >= w.F).values
            w["iv"] = ivv(np.where(call, w.C, w.P).astype(float), w.F.values, w.K.values.astype(float),
                          w["T"].values, w.DF.values, call)
            a = w.groupby("timestamp").iv.mean()
            rows.append(dict(day=day, crop=crop, exp=e, ivopen=a.iloc[0], ivclose=a.iloc[-1], ivmean=a.mean()))
    return pd.DataFrame(rows)


def main():
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    marks = load_marks(out / "option-close-marks.txt")
    per = mark_vs_close(marks, data)
    per["dist"] = (per.K - per.F_mark).abs()
    atm = (per.sort_values("dist").groupby(["crop", "exp", "day"]).head(2)
           .groupby(["crop", "exp", "day"]).agg(iv_mark=("iv_mark", "mean"), F_mark=("F_mark", "first"),
                                                F_mid=("F_mid", "first")).reset_index())
    x = atm.merge(atm_paths(data, sorted(marks.day.unique())), on=["crop", "exp", "day"]).sort_values(["crop", "exp", "day"])
    x["next_open"] = x.groupby(["crop", "exp"])["ivopen"].shift(-1)
    x["gap"] = x.iv_mark - x.ivclose
    x["next_jump"] = x.next_open - x.ivclose
    x.round(5).to_csv(out / "mark-vol.csv", index=False)
    print(x.groupby("crop").gap.agg(["mean", "std", "count"]).mul([100, 100, 1]).round(2))
    y = x.dropna(subset=["next_jump"])
    print("corr(gap, next_jump) =", round(np.corrcoef(y.gap, y.next_jump)[0, 1], 3))


if __name__ == "__main__":
    main()
