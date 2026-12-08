"""Section 19: B47's lead by crop, BROCCOLI's jumps, and B33's fills before them, on bot days 22-36 and Day 37.

usage: python3 jumps_b33.py        (HARVEST_NPZ as in common.py)
Description after the fact, written to read the Day 37 bot-only backtest of listen v1. Not a test.

A jump is a one-tick change of 8 or more in BROCCOLI's spot midpoint (the other crops have none). Fills are our own
fills from one saved official backtest per bot day (the run with the most fills), as in follow.py.
Writes results/b47-lead-by-crop.csv, results/broccoli-jumps-by-day.csv and results/b33-before-jumps.csv.
"""
import numpy as np
import pandas as pd

from common import CROPS, D, RESULTS, col, futs

JUMP = 8
fn = pd.read_pickle(f"{D}/fills_named.pkl")
fn = fn[(fn.day >= 22) & (fn.day <= 36)]
keep = fn.groupby(["day", "run"]).size().reset_index(name="n").sort_values("n").groupby("day").tail(1)
f1 = fn.merge(keep[["day", "run"]], on=["day", "run"])


def lead(sub, h):
    out = []
    for r in sub.itertuples():
        m, t = col(r.day, r.product), r.timestamp // 100
        if t + h < len(m):
            out.append(r.bot_side * (m[t + h] - m[t]))
    return np.array(out)


# ---- B47's lead on each crop's futures
rows = []
for c in CROPS:
    s = f1[(f1.counterparty == "B47") & f1["product"].str.startswith(c + "_F")]
    for h in (200, 500, 1000, 2000):
        x = lead(s, h)
        rows.append(dict(crop=c, days="22-36", horizon=h, fills=len(x), mean=x.mean(), right=(x > 0).mean(), sd=x.std()))
    for d, g in s.groupby("day"):
        x = lead(g, 1000)
        rows.append(dict(crop=c, days=str(d), horizon=1000, fills=len(x), mean=x.mean(), right=(x > 0).mean(), sd=x.std()))
A = pd.DataFrame(rows).round(3)
A.to_csv(f"{RESULTS}/b47-lead-by-crop.csv", index=False)
print(A[A.days == "22-36"].to_string(index=False))
for c in CROPS:
    g = A[(A.crop == c) & (A.days != "22-36")]
    print(c, "by day at 1,000:", " ".join(f"{d}:{m:+.0f}" for d, m in zip(g.days, g["mean"])))

# ---- does B47 see jumps? its 1,000-tick move on BROCCOLI futures, split into jump ticks and the rest
jp, rest = [], []
for r in f1[(f1.counterparty == "B47") & f1["product"].str.startswith("BROCCOLI_F")].itertuples():
    m, sp, t = col(r.day, r.product), col(r.day, "BROCCOLI"), r.timestamp // 100
    if t + 1000 >= len(m):
        continue
    dm, js = np.diff(m[t:t + 1001]), np.abs(np.diff(sp[t:t + 1001])) >= JUMP
    jp.append(r.bot_side * dm[js].sum())
    rest.append(r.bot_side * dm[~js].sum())
print(f"B47 on BROCCOLI futures at 1,000 ticks: jump ticks {np.mean(jp):+.2f} (sd {np.std(jp):.1f}), the rest {np.mean(rest):+.2f}, fills {len(jp)}")

# ---- BROCCOLI's jumps by day, and B33's fills on our BROCCOLI quotes before them
b = f1[(f1.counterparty == "B33") & (f1["product"] == "BROCCOLI")]
J, timing = [], []
for d in list(range(22, 38)):
    sp = col(d, "BROCCOLI")
    dm = np.diff(sp)
    jt = np.where(np.abs(dm) >= JUMP)[0] + 1                 # the tick at which the new price shows
    fm = np.nanmean([col(d, s) for e, s in futs(d, "BROCCOLI") if e > d], axis=0)
    row = dict(day=d, jumps=len(jt), up=int((dm[jt - 1] > 0).sum()), jump_sum=dm[jt - 1].sum(), mean_size=np.abs(dm[jt - 1]).mean() if len(jt) else 0.0,
               spot_move=sp[-1] - sp[0], futures_move=fm[-1] - fm[0])
    if d <= 36:
        bd = b[b.day == d]
        ft, fs = bd.timestamp.values // 100, bd.bot_side.values
        gaps = []
        for t, s in zip(ft, fs):
            nxt = jt[jt > t]
            ok = len(nxt) and nxt[0] - t <= 3 and np.sign(dm[nxt[0] - 1]) == s
            gaps.append(int(nxt[0] - t) if ok else 0)
        warned = sum(((ft < j) & (ft >= j - 3)).any() for j in jt)
        early = sum(((ft <= j - 2) & (ft >= j - 3)).any() for j in jt)          # seen one tick before the new price shows
        row.update(b33_fills=len(ft), b33_then_jump=sum(g > 0 for g in gaps), jumps_with_b33=int(warned), jumps_with_a_tick_to_act=int(early))
        timing += gaps
    J.append(row)
J = pd.DataFrame(J).round(1)
J.to_csv(f"{RESULTS}/broccoli-jumps-by-day.csv", index=False)
print(J.to_string(index=False))
T = pd.Series(timing).value_counts().sort_index().rename_axis("ticks_from_fill_to_new_price").reset_index(name="fills")
T.to_csv(f"{RESULTS}/b33-before-jumps.csv", index=False)
print(T.to_string(index=False))
g = J[J.day <= 36]
print(f"bot days: {int(g.jumps.sum())} jumps, {int(g.jumps_with_b33.sum())} with a B33 fill in the three ticks before, {int(g.jumps_with_a_tick_to_act.sum())} with one tick left to act; "
      f"{int(g.b33_fills.sum())} B33 fills, {int(g.b33_then_jump.sum())} followed by a jump its way")
