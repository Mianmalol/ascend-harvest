"""Review 8, items A1 and A2: the tape without our fills, split "at the bots" / "inside", takers and makers.

usage: python3 -I a1_tape.py OUT_DIR
Independent of scripts/live/makers_takers.py (own readers, own loops). Writes
  a1_tape.csv      per day, family, part, variant: lots, taker paid, taker and maker totals at 100, 500 ticks and the close
  a1_totals.csv    the same summed over families
  a1_timing.csv    which tick's quotes the prints sit on (own tick, previous, next), bot days 34-36 and live days
Variants (item A2):
  own      part and side from the bots' quotes at the print's own tick, marks at tick+h          (the author's)
  prev     part and side from the previous tick's quotes, marks at tick+h
  prevmark own-tick classes, marks at tick-1+h (results "from the previous tick's mid")
  prevboth previous tick's quotes and marks at tick-1+h
  next     part and side from the NEXT tick's quotes (a deliberately look-ahead class, to show the size of the effect)
  stable   only prints whose part and side are the same under own and prev quotes
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FAMS, T, family, paths, read_book, read_trades, without_ours

H = (100, 500)


def arrays(prints, syms):
    col = {s: j for j, s in enumerate(syms)}
    t = np.array([p["tick"] for p in prints])
    j = np.array([col[p["symbol"]] for p in prints])
    px = np.array([p["price"] for p in prints])
    q = np.array([p["qty"] for p in prints], dtype=float)
    fam = np.array([family(p["symbol"]) for p in prints])
    return t, j, px, q, fam


def classify(px, b, a):
    """part: 1 at the bots (price at or through a best quote), 0 inside. side: +1 the taker bought (price above mid)."""
    m = (a + b) / 2
    part = ((px >= a) | (px <= b)).astype(int)
    side = np.sign(px - m)
    return part, side


def table(day, bid, ask, syms, prints, label):
    mid = (bid + ask) / 2
    t, j, px, q, fam = arrays(prints, syms)
    tp = np.maximum(t - 1, 0)
    tn = np.minimum(t + 1, T - 1)
    cls = {"own": classify(px, bid[t, j], ask[t, j]), "prev": classify(px, bid[tp, j], ask[tp, j]), "next": classify(px, bid[tn, j], ask[tn, j])}

    def mark(h, shift):
        if h == "close":
            return mid[T - 1, j]
        return mid[np.clip(t + shift + h, 0, T - 1), j]

    variants = {"own": ("own", 0, None), "prev": ("prev", 0, None), "prevmark": ("own", -1, None), "prevboth": ("prev", -1, None), "next": ("next", 0, None)}
    same = (cls["own"][0] == cls["prev"][0]) & (cls["own"][1] == cls["prev"][1])
    variants["stable"] = ("own", 0, same)
    variants["unstable_own"] = ("own", 0, ~same)
    variants["unstable_prev"] = ("prev", 0, ~same)
    rows = []
    for v, (c, shift, keep) in variants.items():
        part, side = cls[c]
        refmid = mid[np.clip(t + shift, 0, T - 1), j] if c == "own" else (mid[tp, j] if c == "prev" else mid[tn, j])
        for f in FAMS:
            for pt, name in ((1, "at the bots"), (0, "inside")):
                k = (fam == f) & (part == pt)
                if keep is not None:
                    k &= keep
                if not k.any():
                    continue
                r = dict(day=label, variant=v, family=f, part=name, prints=int(k.sum()), lots=q[k].sum(), lots_at_mid=q[k & (side == 0)].sum(),
                         taker_paid=(q * side * (px - refmid))[k].sum())
                for h in H + ("close",):
                    tk = (q * side * (mark(h, shift) - px))[k].sum()
                    r[f"taker_{h}"] = tk
                    r[f"maker_{h}"] = -tk
                rows.append(r)
    return rows


def timing(day, bid, ask, syms, prints, label):
    t, j, px, q, fam = arrays(prints, syms)
    rows = []
    for name, tt in (("previous tick", np.maximum(t - 1, 0)), ("own tick", t), ("next tick", np.minimum(t + 1, T - 1))):
        b, a = bid[tt, j], ask[tt, j]
        k = t > 0 if name == "previous tick" else (t < T - 1 if name == "next tick" else np.ones(len(t), bool))
        tot = q[k].sum()
        rows.append(dict(day=label, quotes_of=name, lots=tot, at_a_best_quote=q[k & ((px == a) | (px == b))].sum() / tot,
                         through=q[k & ((px > a) | (px < b))].sum() / tot, inside=q[k & (px < a) & (px > b)].sum() / tot))
    return rows


def write(path, rows):
    keys = []
    for r in rows:
        for c in r:
            if c not in keys:
                keys.append(c)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        for r in rows:
            w.writerow({c: (round(v, 3) if isinstance(v, float) else v) for c, v in r.items()})


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rows, tim = [], []
    for day in (37, 38):
        bid, ask, bv, av, syms = read_book(day)
        tape = read_trades(paths(day)["trades"])
        ours = read_trades(paths(day)["my_trades"])
        rest, missing = without_ours(tape, ours)
        print(f"day {day}: tape {len(tape)} prints {sum(p['qty'] for p in tape)} lots; ours {len(ours)} fills {sum(p['qty'] for p in ours)} lots, "
              f"{missing} not on the tape; others {len(rest)} prints {sum(p['qty'] for p in rest)} lots")
        rows += table(day, bid, ask, syms, rest, f"day {day}")
        tim += timing(day, bid, ask, syms, rest, f"day {day} others")
        tim += timing(day, bid, ask, syms, tape, f"day {day} whole tape")
    for day in (34, 35, 36):
        bid, ask, bv, av, syms = read_book(day)
        tape = read_trades(paths(day)["trades"])
        if np.isnan(bid).any() or np.isnan(ask).any():
            print(f"day {day}: {int(np.isnan(bid).sum())} empty bid cells, {int(np.isnan(ask).sum())} empty ask cells (prints there class as inside=False/NaN)")
        rows += table(day, bid, ask, syms, tape, f"bot day {day}")
        tim += timing(day, bid, ask, syms, tape, f"bot day {day}")
    write(f"{out}/a1_tape.csv", rows)
    write(f"{out}/a1_timing.csv", tim)
    tot = {}
    for r in rows:
        k = (r["day"], r["variant"], r["part"])
        d = tot.setdefault(k, dict(day=r["day"], variant=r["variant"], part=r["part"]))
        for c, v in r.items():
            if c not in ("day", "variant", "family", "part"):
                d[c] = d.get(c, 0) + v
    write(f"{out}/a1_totals.csv", list(tot.values()))
    for d in tot.values():
        print(f"{d['day']:11s} {d['variant']:14s} {d['part']:12s} lots {d['lots']:9.0f} at-mid {d['lots_at_mid']:6.0f} paid {d['taker_paid']:10.0f} "
              f"taker500 {d['taker_500']:10.1f} takerclose {d['taker_close']:10.1f} maker500 {d['maker_500']:10.1f} makerclose {d['maker_close']:10.1f}")
    print()
    for r in tim:
        print(f"{r['day']:22s} {r['quotes_of']:14s} lots {r['lots']:8.0f} at {r['at_a_best_quote']:.3f} through {r['through']:.3f} inside {r['inside']:.3f}")
