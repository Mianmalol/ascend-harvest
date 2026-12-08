"""Paper estimate of "listen and follow" on bot days 22-36. Nothing here is tuned.

usage: follow.py             (reads HARVEST_NPZ and HARVEST_FILLS, writes ../results/follow-per-day.csv, follow-controls.csv)

Rule v0, written before the first run:
  ears     the fills a quoting trader really received in one saved official backtest of that day (the first of
           issue6/center, edge-study/center, basket-flow/control, issue6/midpoint that exists). Each names the bot.
  scores   per crop c:  A_c = sum of B45's fill sides in c's spot, decaying with a 200-tick half-life;
                        U_c = sum of B47's fill sides in c's futures, decaying with a 1,000-tick half-life;
           basket:      K   = B45's basket fills (200-tick half-life) + 0.5 x (A_CARROT + A_POTATO + A_BROCCOLI).
           The half-lives are the two bots' own measured look-ahead (results/horizons.csv, same on days 22-29 and 30-36).
  target   score >= +0.5: full long limit; <= -0.5: full short limit; in between: keep the position.
           A_c steers c's spot, U_c every future of c except the one expiring today, K the basket.
  orders   take the bots' best quote, up to the size shown, starting the tick after the fill (when a trader first sees it).
  P&L      cash + final position x the exchange's own close mark for futures (close-marks.csv), closing mid otherwise.
Prices are the recorded bot-only days, which is also what the official backtest replays (they do not react to us).
"""
import csv
import os
import sys

import numpy as np
import pandas as pd

from common import CROPS, FUT_LIM, LIM, MARKS_CSV, RESULTS, col, futs

FILLS = os.environ.get("HARVEST_FILLS", "/home/user/data/raw/fills")
MARKS = {(int(r["day"]), r["symbol"]): float(r["close_mark"]) for r in csv.DictReader(open(MARKS_CSV))}
N = 10000
PREF = ("issue6/center", "edge-study/center", "basket-flow/control", "issue6/midpoint")


def ears(d):
    for p in PREF:
        f = f"{FILLS}/{p}/day_{d}.csv"
        if os.path.exists(f):
            t = pd.read_csv(f, sep=";")
            t["tick"] = t["timestamp"] // 100
            t["side"] = -np.sign(t["quantity"])      # +1: the bot bought from us
            return t, p
    raise FileNotFoundError(d)


def decay_sum(ticks, sides, half_life, late):
    x = np.zeros(N)
    for tk, s in zip(ticks, sides):
        if tk + late < N:
            x[tk + late] += s
    a, acc, out = 0.5 ** (1 / half_life), 0.0, np.zeros(N)
    for i in range(N):
        acc = acc * a + x[i]
        out[i] = acc
    return out


def trade(d, sym, score, limit, thr, hold):
    b, a, m = col(d, sym, "b1"), col(d, sym, "a1"), col(d, sym)
    bv, av = col(d, sym, "bid_volume_1"), col(d, sym, "ask_volume_1")
    pos, cash, lots, spread = 0, 0.0, 0, 0.0
    for i in range(N):
        s = score[i]
        tgt = limit if s >= thr else -limit if s <= -thr else pos if hold else 0
        if tgt > pos and not np.isnan(a[i]):
            q = int(min(tgt - pos, av[i])); pos += q; cash -= q * a[i]; lots += q; spread += q * (a[i] - m[i])
        elif tgt < pos and not np.isnan(b[i]):
            q = int(min(pos - tgt, bv[i])); pos -= q; cash += q * b[i]; lots += q; spread += q * (m[i] - b[i])
    last = MARKS.get((d, sym), m[~np.isnan(m)][-1])
    return cash + pos * last, lots, spread


def run(d, t=None, late=1, hold=True, hl_spot=200, hl_fut=1000, thr=0.5, spot_names=("B45",), fut_names=("B47",),
        flip=1, keep=1.0, seed=0):
    if t is None:
        t, _ = ears(d)
    if keep < 1.0:                                    # hear only a random share of the fills
        t = t[np.random.default_rng(seed + d).random(len(t)) < keep]
    ts, tf = t[t.counterparty.isin(spot_names)], t[t.counterparty.isin(fut_names)]
    A, U = {}, {}
    for c in CROPS:
        g = ts[ts["product"] == c]
        A[c] = flip * decay_sum(g["tick"], g["side"], hl_spot, late)
        g = tf[tf["product"].str.startswith(c + "_F")]
        U[c] = flip * decay_sum(g["tick"], g["side"], hl_fut, late)
    g = ts[ts["product"] == "VEGGIE_BASKET"]
    K = flip * decay_sum(g["tick"], g["side"], hl_spot, late) + 0.5 * (A["CARROT"] + A["POTATO"] + A["BROCCOLI"])
    out = dict(day=d, spot=0.0, futures=0.0, basket=0.0, lots=0, spread_paid=0.0,
               heard_spot=len(ts), heard_futures=len(tf))
    for c in CROPS:
        p, v, x = trade(d, c, A[c], LIM[c], thr, hold)
        out["spot"] += p; out[f"spot_{c}"] = p; out["lots"] += v; out["spread_paid"] += x
        tot = 0.0
        for e, s in futs(d, c):
            if e + 1 - d <= 1:
                continue                              # the contract expiring today settles at spot: left alone
            p, v, x = trade(d, s, U[c], FUT_LIM[c], thr, hold)
            tot += p; out["lots"] += v; out["spread_paid"] += x
        out["futures"] += tot; out[f"futures_{c}"] = tot
    p, v, x = trade(d, "VEGGIE_BASKET", K, LIM["VEGGIE_BASKET"], thr, hold)
    out["basket"] = p; out["lots"] += v; out["spread_paid"] += x
    out["total"] = out["spot"] + out["futures"] + out["basket"]
    return out


CONTROLS = [
    ("rule v0", {}),
    ("direction flipped", dict(flip=-1)),
    ("placebo names (B07, B13 spot; B66, B67 futures)", dict(spot_names=("B07", "B13"), fut_names=("B66", "B67"))),
    ("3 ticks late", dict(late=3)),
    ("10 ticks late", dict(late=10)),
    ("50 ticks late", dict(late=50)),
    ("half-lives halved (100 / 500)", dict(hl_spot=100, hl_fut=500)),
    ("half-lives doubled (400 / 2000)", dict(hl_spot=400, hl_fut=2000)),
    ("threshold 1.0", dict(thr=1.0)),
    ("flat when quiet instead of hold", dict(hold=False)),
    ("B16 added to the spot names", dict(spot_names=("B45", "B16"))),
    ("hear 1 fill in 2", dict(keep=0.5)),
    ("hear 1 fill in 4", dict(keep=0.25)),
    ("hear 1 fill in 5 (Day 37's rate: 41 heard against 220)", dict(keep=1 / 5)),
    ("hear 1 fill in 10", dict(keep=1 / 10)),
]

if __name__ == "__main__":
    base = pd.DataFrame([run(d) for d in range(22, 37)]).set_index("day")
    base.round(0).to_csv(f"{RESULTS}/follow-per-day.csv")
    rows = []
    for name, kw in CONTROLS:
        seeds = range(5) if "keep" in kw else [0]
        R = pd.concat([pd.DataFrame([run(d, seed=s * 100, **kw) for d in range(22, 37)]).set_index("day") for s in seeds])
        R = R.groupby(level=0).mean()
        row = dict(variant=name)
        for blk, sl in (("22-29", slice(22, 29)), ("30-36", slice(30, 36))):
            for leg in ("total", "spot", "futures", "basket"):
                row[f"{leg}_{blk}"] = round(R.loc[sl, leg].mean())
        row["days_positive"] = f"{int((R['total'] > 0).sum())}/15"
        row["lots_per_day"] = round(R["lots"].mean()); row["spread_paid_per_day"] = round(R["spread_paid"].mean())
        row["heard_per_day"] = round((R["heard_spot"] + R["heard_futures"]).mean())
        rows.append(row); print(row, flush=True)
    pd.DataFrame(rows).to_csv(f"{RESULTS}/follow-controls.csv", index=False)
    print(base[["total", "spot", "futures", "basket", "lots", "heard_spot", "heard_futures"]].round(0).astype(int).to_string())
