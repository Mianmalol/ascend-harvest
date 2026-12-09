"""Review 9, item 4: are the replay's takes ones the exchange's book could have given? An independent check.

usage: fillcheck.py NAME=FILLS_DIR [NAME=FILLS_DIR ...] [--days 22-38] [--skips SKIPS.csv]
Reads the fill logs and the exchange's price files (HARVEST_ROUND3, HARVEST_DAY37, HARVEST_DAY38; read only).
For every take (counterparty BOOK) of each arm:
  at_best      lots taken at that tick's best quote; deeper = lots at the second level (the jump rule's orders)
  over_size    lots beyond the size shown at that price on that tick (must be 0)
  off_book     lots at a price the book did not show (must be 0)
  again        lots taken on a tick whose previous tick had a take of ours on the same side of the same product:
               these rely on the bots showing fresh size the tick after we took it
  cost         price against the mean of the four prices, in the take's direction, lots-weighted (where four prices show)
With --skips (run_twin.py --out) for the arm named "on": resting fills the candidate received on its waiting ticks.
"""
import argparse
import os

import numpy as np
import pandas as pd

R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
LIVE = {37: os.environ.get("HARVEST_DAY37", "/home/user/data/raw/day37"), 38: os.environ.get("HARVEST_DAY38", "/home/user/data/raw/day38")}


def prices(d):
    p = pd.read_csv(f"{LIVE[d]}/prices_day_{d}.csv" if d in LIVE else f"{R3}/prices_round_3_day_{d}.csv", sep=";")
    return p[~p["product"].str.contains("_C|_P")].set_index(["timestamp", "product"])


ap = argparse.ArgumentParser()
ap.add_argument("arms", nargs="+")
ap.add_argument("--days", default="22-38")
ap.add_argument("--skips")
a = ap.parse_args()
lo, _, hi = a.days.partition("-")
days = range(int(lo), int(hi or lo) + 1)
skips = pd.read_csv(a.skips) if a.skips else None
rows, extra = [], []
for d in days:
    P = prices(d)
    for arm in a.arms:
        name, folder = arm.split("=", 1)
        f = pd.read_csv(f"{folder}/day_{d}.csv", sep=";")
        t = f[f.counterparty == "BOOK"].copy()
        t["side"] = np.sign(t.quantity)
        g = t.groupby(["timestamp", "product", "side", "price"], as_index=False).quantity.sum()
        g = g.join(P, on=["timestamp", "product"])
        buy = g.side > 0
        p1, v1 = np.where(buy, g.ask_price_1, g.bid_price_1), np.where(buy, g.ask_volume_1, g.bid_volume_1)
        p2, v2 = np.where(buy, g.ask_price_2, g.bid_price_2), np.where(buy, g.ask_volume_2, g.bid_volume_2)
        lots = g.quantity.abs().to_numpy()
        at1, at2 = g.price.to_numpy() == p1, g.price.to_numpy() == p2
        shown = np.where(at1, v1, np.where(at2, v2, 0))
        fv = (g.bid_price_1 + g.ask_price_1 + g.bid_price_2 + g.ask_price_2) / 4
        cost = (g.side * (g.price - fv)).to_numpy()
        ok = ~np.isnan(cost) & at1
        took = set(zip(g.timestamp, g["product"], g.side))
        again = np.array([(ts - 100, s, sd) in took for ts, s, sd in zip(g.timestamp, g["product"], g.side)])
        rows.append(dict(day=d, arm=name, lots=lots.sum(), at_best=lots[at1].sum(), deeper=lots[at2 & ~at1].sum(), off_book=lots[~at1 & ~at2].sum(),
                         over_size=np.maximum(lots - shown, 0).sum(), again=lots[again].sum(), cost_sum=(cost * lots)[ok].sum(), cost_lots=lots[ok].sum(),
                         share_of_size=lots[at1].sum() / v1[at1].sum()))
        if skips is not None and name == "on":
            s = skips[(skips.day == d) & (skips.seed == 0)]
            key = {(tk * 100, pr): dr for tk, pr, dr in zip(s.tick, s["product"], s.direction)}
            r = f[f.counterparty != "BOOK"].join(P[["bid_price_1", "ask_price_1", "bid_price_2", "ask_price_2"]], on=["timestamp", "product"])
            r["want"] = [key.get(k, 0) for k in zip(r.timestamp, r["product"])]
            r = r[r.want != 0]
            fvr = (r.bid_price_1 + r.ask_price_1 + r.bid_price_2 + r.ask_price_2) / 4
            edge = r.quantity * (fvr - r.price)
            against = np.sign(r.quantity) != r.want                      # we wanted to buy and our ask was taken, or the reverse
            extra.append(dict(day=d, skip_ticks=len(s), fills_on_skip_ticks=len(r), on_the_wanted_side=int((~against).sum()), on_the_other_side=int(against.sum()),
                              edge_wanted_side=edge[~against].sum(), edge_other_side=edge[against].sum()))
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
for name, sl in (("22-29", (22, 29)), ("30-36", (30, 36)), ("37", (37, 37)), ("38", (38, 38))):
    v = R[R.day.between(*sl)]
    if not len(v):
        continue
    s = v.groupby("arm").sum(numeric_only=True)
    nd = v.day.nunique()
    s["cost_a_lot"] = s.cost_sum / s.cost_lots
    s["again_share"] = s.again / s.lots
    s["share_of_size"] = s.at_best / (s.at_best / v.groupby("arm").share_of_size.mean())
    for c in ("lots", "at_best", "deeper", "off_book", "over_size", "again"):
        s[c] = s[c] / nd
    print(f"days {name}, a day:")
    print(s[["lots", "at_best", "deeper", "off_book", "over_size", "again", "again_share", "cost_a_lot", "share_of_size"]].round(3).to_string())
if extra:
    X = pd.DataFrame(extra).set_index("day")
    print("\nresting fills of the candidate on its waiting ticks (the entry would have left out the quote on the other side of its take):")
    for name, sl in (("22-29", (22, 29)), ("30-36", (30, 36)), ("37", (37, 37)), ("38", (38, 38))):
        v = X.loc[sl[0]:sl[1]]
        if len(v):
            print(f"  days {name}, a day:", (v.sum() / len(v)).round(1).to_dict())
