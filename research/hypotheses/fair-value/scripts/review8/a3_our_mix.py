"""Review 8, item A3/A5: what kind of order of OURS met each player?

usage: python3 -I a3_our_mix.py
The share of a player's lots where "it crossed the mid" depends on which of our orders it could meet. This counts our
lots by our own role (we rested inside the spread and were hit / we crossed the mid) and, for the lots where we
crossed the mid, where the price sat (at or through the bots' quote, or inside) and who was on the other side.
It also asks the A4 question of the named bots: when a taker bot is filled by our quote in a crop, how often does the
rest of the tape show a take at the bots' quote on that tick, and how many lots print inside the spread beside ours?
"""
import os
import re
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import T, family, paths, read_book, read_trades, without_ours

for day in (37, 38):
    bid, ask, _, _, syms = read_book(day)
    mid = (bid + ask) / 2
    col = {s: j for j, s in enumerate(syms)}
    ours = read_trades(paths(day)["my_trades"])
    rest, _ = without_ours(read_trades(paths(day)["trades"]), ours)
    take_cells, inside_lots = set(), defaultdict(int)
    for p in rest:
        t, j = p["tick"], col[p["symbol"]]
        if p["price"] >= ask[t, j]:
            take_cells.add((t, p["symbol"], 1))
        elif p["price"] <= bid[t, j]:
            take_cells.add((t, p["symbol"], -1))
        else:
            sd = int(np.sign(p["price"] - mid[t, j]))
            inside_lots[(t, p["symbol"], sd)] += p["qty"]
    mix = defaultdict(lambda: defaultdict(int))
    crop = defaultdict(lambda: [0, 0, 0, 0])      # who -> fills, with a take, lots inside beside ours, cells with any inside lots beside ours
    for o in ours:
        we_buy = o["buyer"] == "SUBMISSION"
        name = o["seller"] if we_buy else o["buyer"]
        who = name if not re.fullmatch(r"B\d+", name) else "bots"
        t, j = o["tick"], col[o["symbol"]]
        us = 1 if we_buy else -1
        e = us * (o["price"] - mid[t, j])
        at = (o["price"] >= ask[t, j]) or (o["price"] <= bid[t, j])
        if e > 0:
            k = "we crossed the mid, at the bots' quote" if at else "we crossed the mid, inside"
        elif e < 0:
            k = "it crossed the mid, at the bots' quote" if at else "it crossed the mid, inside"
        else:
            k = "at the mid"
        mix[who][k] += o["qty"]
        if e < 0 and family(o["symbol"]) == "crops":
            c = crop[who]
            cell = (t, o["symbol"], -us)
            c[0] += 1
            c[1] += cell in take_cells
            c[2] += inside_lots.get(cell, 0)
            c[3] += inside_lots.get(cell, 0) > 0
    print(f"day {day}: our lots by our role and the other side")
    keys = ["we crossed the mid, at the bots' quote", "we crossed the mid, inside", "it crossed the mid, inside", "it crossed the mid, at the bots' quote", "at the mid"]
    for who in sorted(mix, key=lambda w: -sum(mix[w].values())):
        print(f"  {who:7s} " + "; ".join(f"{k}: {mix[who][k]}" for k in keys))
    tot = {k: sum(mix[w][k] for w in mix) for k in keys}
    pl = {k: sum(mix[w][k] for w in mix if w != "bots") for k in keys}
    print("  all     " + "; ".join(f"{k}: {tot[k]}" for k in keys))
    print("  players " + "; ".join(f"{k}: {pl[k]}" for k in keys))
    print(f"day {day}: crop fills where the other side crossed the mid to hit our quote")
    for who, c in sorted(crop.items(), key=lambda kv: -kv[1][0]):
        print(f"  {who:7s} fills {c[0]:5d}  with a take at the bots on the rest of the tape {c[1] / c[0]:.1%}  "
              f"other lots printed inside in the same cell {c[2] / c[0]:.2f} a fill, in {c[3] / c[0]:.1%} of fills")
