"""Section 17: where should the one-lot quotes sit to be taken by B45, B16 and B47? Description from the saved runs.

usage: sentinels.py          (reads HARVEST_NPZ, HARVEST_FILLS; writes ../results/sentinel-distance.csv, sentinel-runs.csv,
                              sentinel-sweep.csv)

1. Fills by distance of our quote from the bots' mid, pooled over every saved official run of days 22-36: each look-ahead
   bot against the uninformed takers of the same products. The saved runs do not record how long a quote sat at each
   distance, so the comparison is the RATIO to the uninformed takers, whose own rate by distance the day-36 probe measured.
2. The same days quoted at two widths (edge-study/center and edge-study/width): fills a day for each name.
3. Does a look-ahead bot take only the best price? Its order also exists in the recorded bot-only tape of the same tick:
   was that print at the bots' best quote or beyond it, and was it larger than the size shown there?
"""
import glob
import os

import numpy as np
import pandas as pd

from common import D, RESULTS, col, kind_of

F = os.environ.get("HARVEST_FILLS", "/home/user/data/raw/fills")
LOOK = ("B45", "B16", "B04", "B29", "B47")
PLAIN = {"spot": ("B07", "B13", "B21", "B38"), "basket": ("B07", "B13", "B21", "B38"), "futures": ("B66", "B67")}
BINS = {"spot": [0, 0.75, 1.25, 1.75, 2.25, 2.75, 9], "futures": [0, 0.75, 1.25, 1.75, 2.25, 2.75, 9], "basket": [0, 2, 3, 4, 5, 6, 99]}

rows = []
for f in sorted(glob.glob(f"{F}/*/*/day_*.csv")):
    d = int(os.path.basename(f)[4:-4])
    if not 22 <= d <= 36:
        continue
    t = pd.read_csv(f, sep=";")
    t["run"], t["day"], t["tick"] = f[len(F) + 1:f.rindex("/")], d, t["timestamp"] // 100
    t["kind"] = t["product"].map(kind_of)
    t = t[t.kind.isin(BINS)].reset_index(drop=True)
    dist, gap = np.full(len(t), np.nan), np.full(len(t), np.nan)
    for sym, g in t.groupby("product"):
        tk = g["tick"].values
        m, b, a = col(d, sym)[tk], col(d, sym, "b1")[tk], col(d, sym, "a1")[tk]
        p, we_sold = g["price"].values, g["quantity"].values < 0
        dist[g.index] = np.abs(p - m)
        gap[g.index] = np.where(we_sold, a - p, p - b)            # ticks our quote was inside the bots' quote on that side
    t["dist"], t["inside"] = dist, gap
    rows.append(t)
A = pd.concat(rows, ignore_index=True)
A = A.drop_duplicates(["day", "timestamp", "product", "counterparty", "price", "quantity", "run"])
ndays = A.groupby("run")["day"].nunique()

out = []
for kind, edges in BINS.items():
    g = A[A.kind == kind].copy()
    g["bin"] = pd.cut(g["dist"], edges, right=False)
    plain = g[g.counterparty.isin(PLAIN[kind])].groupby("bin", observed=False).size()
    for bot in LOOK:
        b = g[g.counterparty == bot]
        if len(b) < 200:
            continue
        c = b.groupby("bin", observed=False).size()
        for k in c.index:
            out.append(dict(family=kind, bot=bot, distance_from_mid=str(k), bot_fills=int(c[k]), plain_taker_fills=int(plain[k]),
                            bot_per_100_plain=round(100 * c[k] / plain[k], 2) if plain[k] else np.nan,
                            share_of_bot_fills=round(c[k] / len(b), 3)))
Dd = pd.DataFrame(out)
Dd.to_csv(f"{RESULTS}/sentinel-distance.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(Dd.to_string(index=False))
ins = A[A.counterparty.isin(LOOK)].groupby(["kind", "counterparty"])["inside"].describe(percentiles=[.1, .5, .9]).round(2)
print(ins[["count", "10%", "50%", "90%", "min"]].to_string())
print("share of look-ahead fills at a price no better than the bots' own quote:", round((A[A.counterparty.isin(LOOK)]["inside"] <= 0).mean(), 4))

runs = []
for run in ("edge-study/center", "edge-study/width"):
    g = A[A.run == run]
    for kind in BINS:
        k = g[g.kind == kind]
        row = dict(run=run, family=kind, days=int(ndays[run]), quote_distance_10_to_90=f"{k.dist.quantile(.1):.2f} to {k.dist.quantile(.9):.2f}")
        for name in LOOK + ("plain takers",):
            sel = k.counterparty.isin(PLAIN[kind]) if name == "plain takers" else k.counterparty == name
            row[name] = round(sel.sum() / ndays[run], 1)
        runs.append(row)
Rr = pd.DataFrame(runs); Rr.to_csv(f"{RESULTS}/sentinel-runs.csv", index=False); print(Rr.to_string(index=False))

sw = []
E = A[A.run.isin(("issue6/center", "edge-study/center"))]
for bot in LOOK + ("plain takers",):
    e = E[E.counterparty.isin(PLAIN["spot"] + PLAIN["futures"])] if bot == "plain takers" else E[E.counterparty == bot]
    n = found = best = beyond = bigger = 0
    qty_ratio = []
    for d, g in e.groupby("day"):
        tape = pd.read_pickle(f"{D}/t{d}.pkl")
        tape["tick"] = tape["timestamp"] // 100
        tp = tape.groupby(["tick", "symbol"]).agg(q=("quantity", "sum"), hi=("price", "max"), lo=("price", "min"))
        for tk, sym, qty in zip(g["tick"], g["product"], g["quantity"]):
            n += 1
            if (tk, sym) not in tp.index:
                continue
            found += 1
            r = tp.loc[(tk, sym)]
            if qty < 0:                                           # the bot bought: compare with the bots' ask side
                a1, v1 = col(d, sym, "a1")[tk], col(d, sym, "ask_volume_1")[tk]
                best += r.hi <= a1; beyond += r.hi > a1
            else:
                b1, v1 = col(d, sym, "b1")[tk], col(d, sym, "bid_volume_1")[tk]
                best += r.lo >= b1; beyond += r.lo < b1
            bigger += r.q > v1
            qty_ratio.append(abs(qty) / r.q)
    sw.append(dict(bot=bot, fills=n, with_a_print_same_tick=round(found / n, 3), print_at_or_inside_best=round(best / max(found, 1), 3),
                   print_beyond_best=round(beyond / max(found, 1), 3), print_larger_than_size_shown=round(bigger / max(found, 1), 3),
                   our_fill_over_print_size_median=round(float(np.median(qty_ratio)), 2) if qty_ratio else np.nan))
Sw = pd.DataFrame(sw); Sw.to_csv(f"{RESULTS}/sentinel-sweep.csv", index=False); print(Sw.to_string(index=False))

# 4. Is a fill on a far quote, or a fill whose order went beyond the bots' best price, a stronger signal?
STOP = {"B45": 200, "B16": 100, "B04": 50, "B29": 20, "B47": 1000}
lead = []
P = A[A.counterparty.isin(LOOK)].drop_duplicates(["day", "timestamp", "product", "counterparty"]).copy()
mv, deep = np.full(len(P), np.nan), np.full(len(P), np.nan)
P = P.reset_index(drop=True)
for d, gd in P.groupby("day"):
    tape = pd.read_pickle(f"{D}/t{d}.pkl"); tape["tick"] = tape["timestamp"] // 100
    tp = tape.groupby(["tick", "symbol"]).agg(q=("quantity", "sum"), hi=("price", "max"), lo=("price", "min"))
    for sym, g in gd.groupby("product"):
        m, a1, b1 = col(d, sym), col(d, sym, "a1"), col(d, sym, "b1")
        for i, tk, q, bot in zip(g.index, g["tick"], g["quantity"], g["counterparty"]):
            h, s = STOP[bot], (1 if q < 0 else -1)
            if tk + h <= 9999:
                mv[i] = s * (m[tk + h] - m[tk])
            if (tk, sym) in tp.index:
                r = tp.loc[(tk, sym)]
                deep[i] = (r.hi > a1[tk]) if s > 0 else (r.lo < b1[tk])
P["move"], P["beyond_best"] = mv, deep
for (bot, kind), g in P.groupby(["counterparty", "kind"]):
    if len(g) < 300:
        continue
    g = g.dropna(subset=["move"])
    g["bin"] = pd.cut(g["dist"], BINS[kind], right=False)
    for k, b in g.groupby("bin", observed=True):
        if len(b) >= 40:
            lead.append(dict(bot=bot, family=kind, split="distance of our quote from the mid", group=str(k), fills=len(b),
                             mean_move=round(b.move.mean(), 2), share_right=round((b.move > 0).mean(), 3)))
    for k, b in g.dropna(subset=["beyond_best"]).groupby("beyond_best"):
        lead.append(dict(bot=bot, family=kind, split="its order in the bot-only tape", group="went beyond the best price" if k else "stopped at the best price",
                         fills=len(b), mean_move=round(b.move.mean(), 2), share_right=round((b.move > 0).mean(), 3)))
L = pd.DataFrame(lead); L.to_csv(f"{RESULTS}/sentinel-lead.csv", index=False); print(L.to_string(index=False))
