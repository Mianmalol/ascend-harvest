"""Day 37 (the first live day) as a test only: the same fixed rule, with the fills we really received as ears.

usage: day37.py              (reads HARVEST_NPZ with d37.npz and my37.pkl, writes ../results/day37-follow.csv,
                              day37-counterparties.csv). Nothing is fitted on this day.

1. follow.run with rule v0 unchanged; ears = our real Day 37 fills (flow v5's quotes), which name bots and players.
   Futures have no published close mark for Day 37 here, so every leg is valued at closing mids.
2. For each counterparty: where the price was before, and went after, it traded against our quotes.
   move = (mid h ticks from the fill - mid at the fill) x (+1 if they bought from us). For options the direction is
   the bet on the crop (buying a call or selling a put = +1) and the price is the crop's 7+ day futures.
"""
import numpy as np
import pandas as pd

import follow
from common import CROPS, D, RESULTS, col, crop_of, far, kind_of

my = pd.read_pickle(f"{D}/my37.pkl")
ours_buy = my["buyer"] == "SUBMISSION"
my["counterparty"] = np.where(ours_buy, my["seller"], my["buyer"])
my["product"] = my["symbol"]
my["tick"] = my["timestamp"] // 100
my["side"] = np.where(ours_buy, -1, 1)               # +1: the counterparty bought from us
my["kind"] = my["product"].map(kind_of)
my["crop"] = my["product"].map(crop_of)

rows = []
for name, kw in [("rule v0", {}), ("direction flipped", dict(flip=-1)), ("3 ticks late", dict(late=3)),
                 ("10 ticks late", dict(late=10)), ("B16 added to the spot names", dict(spot_names=("B45", "B16")))]:
    o = follow.run(37, t=my, **kw)
    rows.append(dict(variant=name, **{k: round(v) for k, v in o.items() if k != "day"}))
pd.DataFrame(rows).to_csv(f"{RESULTS}/day37-follow.csv", index=False)
print(pd.DataFrame(rows)[["variant", "total", "spot", "futures", "basket", "lots", "heard_spot", "heard_futures"]].to_string(index=False))

HS = [-500, -200, -100, -50, -20, 20, 50, 100, 200, 500, 1000, 2000]
GROUPS = [("B45", ["B45"], "direct"), ("B47", ["B47"], "direct"), ("B16, B04, B29", ["B16", "B04", "B29"], "direct"),
          ("uninformed bots (B07, B13, B21, B38, B66, B67)", ["B07", "B13", "B21", "B38", "B66", "B67"], "direct"),
          ("Susie", ["Susie"], "direct"), ("Attis", ["Attis"], "direct"), ("Thomas", ["Thomas"], "direct"),
          ("Frank", ["Frank"], "direct"), ("Susie", ["Susie"], "options"), ("Attis", ["Attis"], "options")]
rows = []
for label, names, mode in GROUPS:
    sub = my[my.counterparty.isin(names) & ((my.kind == "options") == (mode == "options"))]
    acc = {h: [] for h in HS}
    for _, r in sub.iterrows():
        if mode == "options":
            if r["crop"] not in CROPS:
                continue
            m, s = far(37, r["crop"]), r["side"] * (1 if "_C" in r["product"] else -1)
        else:
            m, s = col(37, r["product"]), r["side"]
        for h in HS:
            if 0 <= r["tick"] + h <= 9999:
                acc[h].append(s * (m[r["tick"] + h] - m[r["tick"]]))
    row = dict(counterparty=label, fills="options, measured on the crop's far futures" if mode == "options"
               else "spot, basket and futures", n=len(sub))
    for h in HS:
        row[f"move_{h}"] = round(float(np.nanmean(acc[h])), 2) if acc[h] else np.nan
    row["se_100"] = round(float(np.nanstd(acc[100]) / np.sqrt(len(acc[100]))), 2) if acc[100] else np.nan
    rows.append(row)
C = pd.DataFrame(rows)
C.to_csv(f"{RESULTS}/day37-counterparties.csv", index=False)
print(C.to_string(index=False))

# 3. How tight do other players rest? Prints inside the bots' spread, by distance from the bots' midpoint (share of lots).
r, t = __import__("common").day(37), pd.read_pickle(f"{D}/t37.pkl")
ti, si = (t["timestamp"].values // 100).astype(int), t["symbol"].map(r["ix"]).values.astype(int)
b1, a1 = r["b1"][ti, si], r["a1"][ti, si]
t = t.assign(tick=ti, kind=t["symbol"].map(kind_of), crop=t["symbol"].map(crop_of), dist=(t["price"].values - (a1 + b1) / 2),
             half=(a1 - b1) / 2, side=np.where(t["price"].values >= a1, 1, np.where(t["price"].values <= b1, -1, 0)))
BINS = [-0.1, 0.25, 0.75, 1.25, 1.75, 2.25, 3.25, 4.25, 6.25, 99]
rows = []
for kind in ("spot", "basket", "futures"):
    x = t[(t.side == 0) & (t.kind == kind)]
    h = x.groupby(pd.cut(x["dist"].abs(), BINS), observed=False)["quantity"].sum()
    for k, v in (h / h.sum()).items():
        rows.append(dict(kind=kind, distance_up_to=k.right, share_of_lots=round(float(v), 3),
                         mean_half_spread=round(float(x["half"].mean()), 2), lots=int(x["quantity"].sum())))
pd.DataFrame(rows).to_csv(f"{RESULTS}/day37-inside-prints.csv", index=False)
print(pd.DataFrame(rows).pivot(index="distance_up_to", columns="kind", values="share_of_lots").to_string())

# 4. After a named counterparty trades with us, do others take the bots' quotes the same way in that crop's spot and
#    futures? Lots per tick at or through a bot quote, signed by the counterparty's side, by ticks from our fill.
#    (Flow v5 itself takes only the basket, so these lots are other entrants' and bots'.)
flow = {}
for c in CROPS:
    g = t[(t.crop == c) & (t.side != 0) & t.kind.isin(("spot", "futures"))]
    f = np.zeros(10000)
    np.add.at(f, g["tick"].values, (g["side"] * g["quantity"]).values)
    flow[c] = f
OFFS = list(range(-10, 21))
rows = []
for label, names in [("B45 and B47", ["B45", "B47"]), ("B45, B47, B16, B04, B29", ["B45", "B47", "B16", "B04", "B29"]),
                     ("uninformed bots", ["B07", "B13", "B21", "B38", "B66", "B67"]), ("Susie", ["Susie"]),
                     ("Attis", ["Attis"]), ("Thomas", ["Thomas"])]:
    sub = my[my.counterparty.isin(names) & my.crop.isin(CROPS)]
    for o in OFFS:
        v = [s * flow[c][tk + o] for tk, s, c in zip(sub["tick"], sub["side"], sub["crop"]) if 0 <= tk + o < 10000]
        rows.append(dict(counterparty=label, n=len(sub), ticks_from_fill=o, lots_same_way=round(float(np.mean(v)), 2)))
A = pd.DataFrame(rows)
A.to_csv(f"{RESULTS}/day37-taking-after.csv", index=False)
print(A.pivot(index="ticks_from_fill", columns="counterparty", values="lots_same_way").to_string())
