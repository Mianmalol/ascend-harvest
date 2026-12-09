"""Review 8, item A5: the inventory paragraph's runs, a bot baseline for them, the bands, the inventory ranges, the
moving-average sentence, and the players' result against us.

usage: python3 -I a5_runs_bands.py
 1. per player and crop on Day 38 (lots where it crossed the mid to hit our quote): share of fills on the same side
    as that player's previous fill, net and range of the running net -- and the same for each named taker bot and
    for all named bots pooled. If the bots show the same runs, the runs come from where our quote sat.
 2. inside prints by thirds of the half spread (the author's bands table).
 3. inventory ranges, live days against bot days 34-36, from the oi_ columns.
 4. "their side agrees with the sign of (average - mid) on 50 to 78% of lots across spans of 20 to 1,000 ticks".
 5. what the players made against us (all our fills with a player, at 500 ticks and the close, mids).
"""
import csv
import os
import re
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FAMS, T, family, paths, read_book, read_trades, without_ours

isbot = lambda n: bool(re.fullmatch(r"B\d+", n))


def run_stats(fs):
    fs = sorted(fs, key=lambda f: f[0])          # stable: file order within a tick
    q = np.array([f[1] for f in fs])
    c = np.zeros(T + 1)
    np.add.at(c, np.array([f[0] for f in fs]) + 1, q)
    c = np.cumsum(c)
    same = float(np.mean(np.sign(q[1:]) == np.sign(q[:-1]))) if len(q) > 1 else float("nan")
    return int(np.abs(q).sum()), int(q.sum()), same, c.max() - c.min()


for day in (37, 38):
    bid, ask, _, _, syms = read_book(day)
    mid = (bid + ask) / 2
    col = {s: j for j, s in enumerate(syms)}
    ours = read_trades(paths(day)["my_trades"])
    rest, _ = without_ours(read_trades(paths(day)["trades"]), ours)
    seq = defaultdict(list)
    vs_us = defaultdict(lambda: [0.0, 0.0, 0.0])
    ma_rows = defaultdict(lambda: [0.0, 0.0])
    csum = np.vstack([np.zeros((1, mid.shape[1])), np.cumsum(mid, axis=0)])
    for o in ours:
        we_buy = o["buyer"] == "SUBMISSION"
        name = o["seller"] if we_buy else o["buyer"]
        s = -1 if we_buy else 1
        t, j = o["tick"], col[o["symbol"]]
        if not isbot(name):
            v = vs_us[name]
            v[0] += o["qty"]
            v[1] += o["qty"] * s * (mid[min(t + 500, T - 1), j] - o["price"])
            v[2] += o["qty"] * s * (mid[T - 1, j] - o["price"])
        if s * (o["price"] - mid[t, j]) > 0:
            seq[(name, o["symbol"])].append((t, s * o["qty"]))
            if isbot(name):
                seq[("named bots", o["symbol"])].append((t, s * o["qty"]))
            elif name in ("Attis", "Susie", "Frank", "Thomas"):
                for n in (20, 50, 100, 200, 500, 1000):
                    lo = max(t - n + 1, 0)
                    avg = (csum[t + 1, j] - csum[lo, j]) / (t + 1 - lo)      # the mids of ticks lo..t, nothing later
                    d = np.sign(avg - mid[t, j])
                    if d != 0:
                        r = ma_rows[(name, family(o["symbol"]), n)]
                        r[0] += o["qty"]
                        r[1] += o["qty"] * (d == s)
    print(f"== day {day}: runs in the crops (lots where the other side crossed the mid to hit our quote)")
    for (name, sym), fs in sorted(seq.items()):
        if family(sym) != "crops" and not (name == "Thomas" and family(sym) == "futures"):
            continue
        lots, net, same, rng = run_stats(fs)
        if lots >= 60:
            print(f"  {name:10s} {sym:14s} lots {lots:5d} net {net:+5d} same side as previous {same:.2f} range {rng:.0f}")
    for name in ("Attis", "Susie", "Frank", "Thomas", "named bots"):
        tot = [0, 0]
        for (n, sym), fs in seq.items():
            if n == name and family(sym) == "crops":
                fs = sorted(fs, key=lambda f: f[0])
                q = np.array([f[1] for f in fs])
                tot[0] += int((np.sign(q[1:]) == np.sign(q[:-1])).sum())
                tot[1] += len(q) - 1
        if tot[1] > 0:
            print(f"  {name:10s} all three crops pooled: same side as previous {tot[0] / tot[1]:.3f} over {tot[1]} fills")
    print(f"== day {day}: side against a moving average (share of lots where the player's side is the sign of average - mid)")
    for name in ("Attis", "Susie", "Frank", "Thomas"):
        for fam in FAMS:
            r = [ma_rows.get((name, fam, n)) for n in (20, 50, 100, 200, 500, 1000)]
            if r[0] and r[0][0] >= 50:
                print(f"  {name:7s} {fam:8s} lots {r[0][0]:5.0f}: " + " ".join(f"{x[1] / x[0]:.0%}" for x in r))
    print(f"== day {day}: the players against us, all fills (mids)")
    a = [0.0, 0.0, 0.0]
    for name, v in sorted(vs_us.items()):
        print(f"  {name:7s} lots {v[0]:5.0f}  at 500 ticks {v[1]:+9.1f}  at the close {v[2]:+9.1f}")
        a = [x + y for x, y in zip(a, v)]
    print(f"  all     lots {a[0]:5.0f}  at 500 ticks {a[1]:+9.1f}  at the close {a[2]:+9.1f}")
    # bands
    print(f"== day {day}: inside prints by thirds of the half spread, the non-crossing side's result")
    B = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for p in rest:
        t, j = p["tick"], col[p["symbol"]]
        b, a_, m = bid[t, j], ask[t, j], mid[t, j]
        if not (b < p["price"] < a_) or p["price"] == m:
            continue
        s = np.sign(p["price"] - m)
        x = abs(p["price"] - m) / ((a_ - b) / 2)
        band = "inner third" if x <= 0.34 else ("middle third" if x <= 0.67 else "outer third")
        r = B[(family(p["symbol"]), band)]
        r[0] += p["qty"]
        r[1] += p["qty"] * abs(p["price"] - m)
        r[2] += -p["qty"] * s * (mid[min(t + 500, T - 1), j] - p["price"])
        r[3] += -p["qty"] * s * (mid[T - 1, j] - p["price"])
    for k in sorted(B):
        r = B[k]
        print(f"  {k[0]:8s} {k[1]:12s} lots {r[0]:6.0f} edge {r[1] / r[0]:.3f} maker a lot at 500 {r[2] / r[0]:+.3f} total 500 {r[2]:+9.1f} close {r[3]:+9.1f}")

print("== inventory ranges (oi_ columns of futures not expiring that day)")
means = {}
for day in (34, 35, 36, 37, 38):
    with open(paths(day)["observations"]) as f:
        r = csv.DictReader(f, delimiter=";")
        cols = [c for c in r.fieldnames if re.fullmatch(r"oi_[A-Z]+_F\d+", c) and int(c.rsplit("F", 1)[1]) > day]
        data = np.array([[float(row[c]) for c in cols] for row in r])
    rng = data.max(0) - data.min(0)
    means[day] = rng.mean()
    print(f"  day {day}: {len(cols)} contracts, range mean {rng.mean():.0f} median {np.median(rng):.0f} min {rng.min():.0f} max {rng.max():.0f}; sum of |tick changes| mean {np.abs(np.diff(data, axis=0)).sum(0).mean():.0f}")
bot = np.mean([means[d] for d in (34, 35, 36)])
print(f"  live over bot days: day 37 {means[37] / bot:.2f}x, day 38 {means[38] / bot:.2f}x")
