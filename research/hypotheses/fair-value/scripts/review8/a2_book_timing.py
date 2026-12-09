"""Review 8, item A2: is the price file's quote at a tick the book BEFORE that tick's trades?

usage: python3 -I a2_book_timing.py
Three checks, bot days 34-36 (every print there is a take of a bot quote) and the live days' at-the-bots prints:
 1. lots printed at the best quote of the own tick never exceed the size displayed at that quote (a book recorded
    after the trades would show the size left, and prints would exceed it);
 2. prints through the best quote sit on the second layer and come with the best level cleared;
 3. the mid's change into the tick (t-1 -> t) and out of it (t -> t+1), signed by the taker's side.
Also: the takers' result at the bots split into buys and sells (is it one direction of a trending day?).
"""
import csv
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import T, family, paths, read_trades, without_ours


def full_book(day):
    b = {}
    with open(paths(day)["prices"]) as f:
        for row in csv.DictReader(f, delimiter=";"):
            g = lambda c: float(row[c]) if row[c] != "" else np.nan
            b[(int(row["timestamp"]) // 100, row["product"])] = (g("bid_price_1"), g("bid_volume_1"), g("bid_price_2"), g("bid_volume_2"),
                                                               g("ask_price_1"), g("ask_volume_1"), g("ask_price_2"), g("ask_volume_2"))
    return b


for day in (34, 35, 36, 37, 38):
    book = full_book(day)
    tape = read_trades(paths(day)["trades"])
    if day >= 37:
        tape, _ = without_ours(tape, read_trades(paths(day)["my_trades"]))
    at = defaultdict(float)        # (tick, sym, side) -> lots printed exactly at the best quote
    thr = defaultdict(float)       # lots through it
    thr_l2 = 0.0
    into, outof, n = 0.0, 0.0, 0.0
    res = {1: [0.0, 0.0, 0.0], -1: [0.0, 0.0, 0.0]}
    for p in tape:
        t, s, px, q = p["tick"], p["symbol"], p["price"], p["qty"]
        b1, bv1, b2, bv2, a1, av1, a2, av2 = book[(t, s)]
        side = 1 if px >= a1 else (-1 if px <= b1 else 0)
        if side == 0:
            continue
        best, l2 = (a1, a2) if side == 1 else (b1, b2)
        if px == best:
            at[(t, s, side)] += q
        else:
            thr[(t, s, side)] += q
            thr_l2 += q * (px == l2)
        mid = (a1 + b1) / 2
        if 0 < t < T - 1:
            pb, nb = book[(t - 1, s)], book[(t + 1, s)]
            into += q * side * (mid - (pb[0] + pb[4]) / 2)
            outof += q * side * ((nb[0] + nb[4]) / 2 - mid)
            n += q
        fb = book[(min(t + 500, T - 1), s)]
        r = res[side]
        r[0] += q
        r[1] += q * side * ((fb[0] + fb[4]) / 2 - px)
        cb = book[(T - 1, s)]
        r[2] += q * side * ((cb[0] + cb[4]) / 2 - px)
    over = sum(max(0.0, v - (book[(k[0], k[1])][5] if k[2] == 1 else book[(k[0], k[1])][1])) for k, v in at.items())
    cells_over = sum(v > (book[(k[0], k[1])][5] if k[2] == 1 else book[(k[0], k[1])][1]) for k, v in at.items())
    cleared = sum(v for k, v in thr.items() if at.get(k, 0) >= (book[(k[0], k[1])][5] if k[2] == 1 else book[(k[0], k[1])][1]))
    tot_at, tot_thr = sum(at.values()), sum(thr.values())
    print(f"day {day}: lots at the best quote {tot_at:.0f} in {len(at)} cells; lots beyond the displayed size {over:.0f} ({over / tot_at:.2%}) in {cells_over} cells")
    print(f"        lots through the best {tot_thr:.0f}: on the second layer's price {thr_l2 / max(tot_thr, 1):.1%}; with the best level printed in full {cleared / max(tot_thr, 1):.1%}")
    print(f"        mid's move the taker's way, a lot: into the tick {into / n:+.3f}, out of it {outof / n:+.3f}")
    for sd, nm in ((1, "buys"), (-1, "sells")):
        r = res[sd]
        print(f"        takers' {nm}: {r[0]:.0f} lots, result at 500 ticks {r[1]:+.0f}, at the close {r[2]:+.0f}")
