"""Review 9, item 5: the paper sizing of section 27 written again from its description. An independent calculation.

usage: size_indep.py NOJUMP_FILLS_DIR [--wait 5] [--quantile 0.5]
NOJUMP_FILLS_DIR is the --fills directory of replay_named.py on the entry with --set JUMP_BOT=None, days 22-36 (a
rerun of the author's replay; everything after that is the reviewer's code). Imports nothing of the author's.
Thresholds: the quantile of each group's cost (best ask - fv and fv - best bid, every tick, every product of the
group, pooled) on days 22-29 only, fv the mean of the four prices where four show.
Queue: the entry's takes join a first-in-first-out queue of lots; a take the other way cancels queued lots first;
on a tick whose cost on the queue's side is at or below the threshold, or once the oldest lot is WAIT ticks old,
lots fill oldest first at the best quote up to the size shown. Saving = the entry's price - the patient price in
the take's direction; for a cancelled pair, what the entry lost on the round trip.
Prints the thresholds next to CUT in the trader, the saving per block in three variants, and what differs from the trader:
  as written   every take of the entry may wait (the author's table)
  no handback  lots the entry hands back at the full limit trade at once, as in the trader
  left over    lots still queued at the close (the author's table counts no saving or loss for them)
"""
import argparse
import os
import re
from collections import deque

import numpy as np
import pandas as pd

NPZ = os.environ.get("HARVEST_NPZ", "/home/user/data/npz")
LIMIT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUT_LIMIT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
CROPS = ("CARROT", "POTATO", "BROCCOLI")
CUT_IN_TRADER = (2.75, 2.25, 3.25, 6.0, 3.0, 2.5, 3.25)


def day_books(d):
    z = np.load(f"{NPZ}/d{d}.npz", allow_pickle=True)
    prods = [str(x) for x in z["prods"]]
    out = {}
    for i, s in enumerate(prods):
        m = re.fullmatch(r"([A-Z]+)_F(\d+)", s)
        if s in CROPS:
            g, L = CROPS.index(s), LIMIT[s]
        elif s == "VEGGIE_BASKET":
            g, L = 3, LIMIT[s]
        elif m and int(m.group(2)) > d:
            g, L = 4 + CROPS.index(m.group(1)), FUT_LIMIT[m.group(1)]
        else:
            continue
        b1, a1, b2, a2 = (z[k][:, i].astype(float) for k in ("bid_price_1", "ask_price_1", "bid_price_2", "ask_price_2"))
        out[s] = dict(g=g, L=L, b1=b1, a1=a1, fv=(b1 + a1 + b2 + a2) / 4, vb=z["bid_volume_1"][:, i], va=z["ask_volume_1"][:, i])
    return out


def thresholds(days, q):
    pool = {g: [] for g in range(7)}
    for d in days:
        for b in day_books(d).values():
            pool[b["g"]] += [b["a1"] - b["fv"], b["fv"] - b["b1"]]
    return [float(np.nanquantile(np.concatenate(pool[g]), q)) for g in range(7)], [float(np.mean(np.concatenate(pool[g])[~np.isnan(np.concatenate(pool[g]))] <= np.nanquantile(np.concatenate(pool[g]), q))) for g in range(7)]


def queue_day(takes, b, cut, wait, hold_handback):
    """takes: [(tick, signed lots, price, handed back?)] of one product. Returns saving, lots, lots left over, lot-ticks waited, lots cancelled."""
    by = {}
    for t, q, px, hb in takes:
        by.setdefault(t, []).append((q, px, hb))
    Q = deque()                                          # one entry per lot: (tick, direction, the entry's price)
    saving = waited = 0.0
    cancelled = 0
    for t in range(10000):
        for q, px, hb in by.get(t, ()):
            d = 1 if q > 0 else -1
            if hb and not hold_handback:                 # traded at once at the entry's own price: no saving, never queued
                continue
            for _ in range(abs(q)):
                if Q and Q[0][1] != d:
                    _, _, p0 = Q.popleft()
                    saving += d * (px - p0)              # the entry paid the round trip, the patient trader made neither trade
                    cancelled += 1
                else:
                    Q.append((t, d, px))
        if not Q:
            continue
        d = Q[0][1]
        price, cost, room = (b["a1"][t], b["a1"][t] - b["fv"][t], b["va"][t]) if d > 0 else (b["b1"][t], b["fv"][t] - b["b1"][t], b["vb"][t])
        if np.isnan(price):
            continue
        if cost <= cut or t - Q[0][0] >= wait:           # a cost that is not a number (one level on a side) is never "at or below"
            for _ in range(min(int(room), len(Q))):
                t0, _, p0 = Q.popleft()
                saving += d * (p0 - price)
                waited += t - t0
    return saving, sum(abs(q) for _, q, _, _ in takes), len(Q), waited, cancelled


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("fills")
    ap.add_argument("--wait", type=int, default=5)
    ap.add_argument("--quantile", type=float, default=0.5)
    a = ap.parse_args()
    cut, share = thresholds(range(22, 30), a.quantile)
    cut_test, _ = thresholds(range(30, 37), a.quantile)
    print("thresholds from days 22-29:", cut, " in the trader:", list(CUT_IN_TRADER), " equal:", cut == list(CUT_IN_TRADER) if a.quantile == 0.5 else "n/a")
    print("the same quantile on days 30-36 (not used):", cut_test)
    print("share of ticks with a cost at or below the threshold, days 22-29:", [round(x, 3) for x in share])
    rows = []
    for d in range(22, 37):
        bk = day_books(d)
        f = pd.read_csv(f"{a.fills}/day_{d}.csv", sep=";")
        f["tick"] = f.timestamp // 100
        for s, b in bk.items():
            x = f[f["product"] == s]
            pos = np.cumsum(np.bincount(x.tick, weights=x.quantity, minlength=10000))
            before = np.r_[0, pos[:-1]]
            tk = x[x.counterparty == "BOOK"]
            takes = [(int(t), int(q), float(px), bool(abs(before[t]) >= b["L"] and np.sign(q) == -np.sign(before[t]))) for t, q, px in zip(tk.tick, tk.quantity, tk.price)]
            for variant, hold in (("as written", True), ("no handback", False)):
                sav, lots, left, waited, canc = queue_day(takes, b, cut[b["g"]], a.wait, hold)
                rows.append(dict(day=d, g=b["g"], variant=variant, saving=sav, lots=lots, left=left, waited=waited, cancelled=canc,
                                 handback_lots=sum(abs(q) for _, q, _, hb in takes if hb)))
    R = pd.DataFrame(rows)
    for name, lo, hi in (("22-29", 22, 29), ("30-36", 30, 36)):
        for variant in ("as written", "no handback"):
            v = R[R.day.between(lo, hi) & (R.variant == variant)]
            day = v.groupby("day").saving.sum()
            nd = len(day)
            print(f"days {name}, {variant:11s}: saving {day.mean():+,.1f} a day, ahead {int((day > 0).sum())} of {nd}, worst {day.min():+,.0f}, best {day.max():+,.0f};"
                  f" lots {v.lots.sum() / nd:,.1f} a day (handed back {v.handback_lots.sum() / nd:,.1f}), cancelled {v.cancelled.sum() / nd:.1f}, left over at the close {v.left.sum() / nd:.2f},"
                  f" mean wait {v.waited.sum() / v.lots.sum():.2f} ticks; by group {[round(x, 1) for x in v.groupby('g').saving.sum() / nd]}")
