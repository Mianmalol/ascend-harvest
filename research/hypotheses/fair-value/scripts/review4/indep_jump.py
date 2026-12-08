"""Review 4 (section 20), independent calculation: the jump rule's trigger and guard from the raw files.

usage: python3 indep_jump.py      HARVEST_ROUND3 (default /home/user/data/raw/round_3/round_3): the exchange's price files;
                                  HARVEST_NPZ (default /home/user/data/npz): fills_named.pkl only.
Does not import the trader, common.py or jump_check.py. Triggers: B33's fills on BROCCOLI in one saved run a day (the
run with the most fills). A firing is a tick t = fill tick + 1 with at least one such fill strictly inside the bots'
quote of the fill tick (net direction non-zero) and w x (mid[t] - mid[t-1]) < 8. Upper bound: both of the bots' first
two levels on the firing tick, valued at the next tick's mid, with no position limit.
"""
import os
import re

import numpy as np
import pandas as pd

R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
NPZ = os.environ.get("HARVEST_NPZ", "/home/user/data/npz")
MIN = 8

fn = pd.read_pickle(f"{NPZ}/fills_named.pkl")
fn = fn[(fn.day >= 22) & (fn.day <= 36)]
best = fn.groupby(["day", "run"]).size().reset_index(name="n").sort_values(["day", "n"]).groupby("day").tail(1)
rows, fires = [], []
for d, run in zip(best.day, best.run):
    p = pd.read_csv(f"{R3}/prices_round_3_day_{d}.csv", sep=";")
    p["tick"] = p.timestamp // 100
    P = {s: g.set_index("tick") for s, g in p.groupby("product")}
    sp = P["BROCCOLI"]
    mid = (sp.bid_price_1 + sp.ask_price_1) / 2
    prods = [("spot", "BROCCOLI"), ("basket", "VEGGIE_BASKET")]
    for s in P:
        m = re.fullmatch(r"BROCCOLI_F(\d+)", s)
        if m and int(m.group(1)) > d:
            prods.append(("futures", s))
    f = fn[(fn.day == d) & (fn.run == run) & (fn.counterparty == "B33") & (fn["product"] == "BROCCOLI")]
    n_fill = len(f)
    net = {}
    for r in f.itertuples():
        t = r.timestamp // 100
        if t in sp.index and sp.bid_price_1[t] < r.price < sp.ask_price_1[t]:       # on a resting quote
            net[t] = net.get(t, 0) + r.bot_side
    row = dict(day=d, b33_fills=n_fill, resting=sum(1 for _ in net), fire=0, guard_blocked=0, jump_next=0, no_jump=0, spot=0.0, futures=0.0, basket=0.0,
               spot_l1=0.0, futures_l1=0.0, basket_l1=0.0)
    for t0, s in sorted(net.items()):
        t = t0 + 1
        if not s or t not in mid.index or t0 not in mid.index or np.isnan(mid[t]):
            continue
        w = 1 if s > 0 else -1
        if w * (mid[t] - mid[t0]) >= MIN:
            row["guard_blocked"] += 1
            continue
        row["fire"] += 1
        nxt = w * (mid[t + 1] - mid[t]) if t + 1 in mid.index else np.nan
        ok = nxt >= MIN
        row["jump_next" if ok else "no_jump"] += 1
        rec = dict(day=d, tick=t, w=w, next_move=nxt)
        for fam, sym in prods:
            b = P[sym]
            if t not in b.index or t + 1 not in b.index:
                continue
            x, y = b.loc[t], b.loc[t + 1]
            m1 = (y.bid_price_1 + y.ask_price_1) / 2
            side = "ask" if w > 0 else "bid"
            v = v1 = 0.0
            for lv in (1, 2):
                px, q = x[f"{side}_price_{lv}"], x[f"{side}_volume_{lv}"]
                if not np.isnan(px):
                    v += abs(q) * w * (m1 - px)
                    if lv == 1:
                        v1 = v
            row[fam] += v
            row[fam + "_l1"] += v1
            rec[fam] = rec.get(fam, 0.0) + v
        fires.append(rec)
    rows.append(row)
A = pd.DataFrame(rows)
print(A.round(0).to_string(index=False))
F = pd.DataFrame(fires)
for name, lo, hi in (("22-29", 22, 29), ("30-36", 30, 36)):
    g, ff = A[(A.day >= lo) & (A.day <= hi)], F[(F.day >= lo) & (F.day <= hi)]
    n = g.fire.sum()
    print(f"days {name}: B33 fills {g.b33_fills.sum()}, firings {n} ({n / len(g):.1f} a day), guard blocked {g.guard_blocked.sum()}, "
          f"jump 8+ next tick {g.jump_next.sum()} ({g.jump_next.sum() / n:.1%}); two levels to next mid per firing: "
          f"spot {g.spot.sum() / n:.0f}, futures {g.futures.sum() / n:.0f}, basket {g.basket.sum() / n:.0f}, all {(g.spot.sum() + g.futures.sum() + g.basket.sum()) / n:.0f}; "
          f"per day {(g.spot.sum() + g.futures.sum() + g.basket.sum()) / len(g):.0f}; best level only per firing: "
          f"spot {g.spot_l1.sum() / n:.0f}, futures {g.futures_l1.sum() / n:.0f}, basket {g.basket_l1.sum() / n:.0f}")
    print(f"   per-firing value: min {ff[['spot','futures','basket']].sum(axis=1).min():.0f}, firings with a losing product: "
          f"spot {(ff.spot < 0).sum()}, futures {(ff.futures < 0).sum()}, basket {(ff.basket < 0).sum()}")
print(F[F.next_move < MIN].to_string(index=False))
if os.environ.get("INDEP_OUT"):
    F.to_csv(os.environ["INDEP_OUT"], index=False)
