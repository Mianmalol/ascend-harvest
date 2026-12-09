"""Review 8, item A4: when our one-lot crop quote is hit, was ours the only print in that product, tick and direction?

usage: python3 -I a4_alone.py
For Day 38 crop fills where the other side crossed the mid to hit our quote, by counterparty:
  alone      no take at the bots' quote and no other lot inside the spread in the same cell on the rest of the tape
  inside     other lots inside, no take at the bots
  take       a take at the bots on the rest of the tape
An order priced at the bots' quote with more than one lot cannot be "alone": after our lot it goes on to the bots.
Also the size of taker orders in crops on bot days 34-36 (lots per product, tick and direction).
"""
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import family, paths, read_book, read_trades, without_ours

for day in (34, 35, 36):
    bid, ask, _, _, syms = read_book(day)
    col = {s: j for j, s in enumerate(syms)}
    cell = defaultdict(int)
    for p in read_trades(paths(day)["trades"]):
        if family(p["symbol"]) == "crops":
            t, j = p["tick"], col[p["symbol"]]
            cell[(t, p["symbol"], 1 if p["price"] >= ask[t, j] else -1)] += p["qty"]
    v = np.array(list(cell.values()))
    print(f"bot day {day}: crop taker orders {len(v)}, lots a cell: 1 lot {np.mean(v == 1):.1%}, 2 lots {np.mean(v == 2):.1%}, median {np.median(v):.0f}, mean {v.mean():.1f}")

for day in (37, 38):
    bid, ask, _, _, syms = read_book(day)
    mid = (bid + ask) / 2
    col = {s: j for j, s in enumerate(syms)}
    ours = read_trades(paths(day)["my_trades"])
    rest, _ = without_ours(read_trades(paths(day)["trades"]), ours)
    takes, inside = defaultdict(int), defaultdict(int)
    for p in rest:
        t, j = p["tick"], col[p["symbol"]]
        if p["price"] >= ask[t, j]:
            takes[(t, p["symbol"], 1)] += p["qty"]
        elif p["price"] <= bid[t, j]:
            takes[(t, p["symbol"], -1)] += p["qty"]
        else:
            sd = int(np.sign(p["price"] - mid[t, j]))
            inside[(t, p["symbol"], sd)] += p["qty"]
    # our own fills in the cell (a cell can hold more than one fill of ours)
    own = Counter()
    for o in ours:
        we_buy = o["buyer"] == "SUBMISSION"
        own[(o["tick"], o["symbol"], -1 if we_buy else 1)] += 1
    res = defaultdict(Counter)
    for o in ours:
        if family(o["symbol"]) != "crops":
            continue
        we_buy = o["buyer"] == "SUBMISSION"
        name = o["seller"] if we_buy else o["buyer"]
        who = name if not re.fullmatch(r"B\d+", name) else "named bots"
        t, j = o["tick"], col[o["symbol"]]
        s = -1 if we_buy else 1
        if s * (o["price"] - mid[t, j]) <= 0:
            continue
        c = (t, o["symbol"], s)
        k = "take" if takes.get(c, 0) else ("inside" if inside.get(c, 0) else "alone")
        res[who][k] += 1
        res[who]["n"] += 1
        res[who]["gap1"] += (o["price"] == (ask[t, j] - 1 if s == 1 else bid[t, j] + 1))
        res[who]["several_of_ours"] += own[c] > 1
    print(f"day {day}: crop fills where the other side crossed the mid")
    for who, c in sorted(res.items(), key=lambda kv: -kv[1]["n"]):
        n = c["n"]
        print(f"  {who:10s} fills {n:5d}: alone {c['alone'] / n:.1%}, other lots inside only {c['inside'] / n:.1%}, with a take at the bots {c['take'] / n:.1%}; "
              f"price one tick inside the bots' quote {c['gap1'] / n:.1%}; more than one fill of ours in the cell {c['several_of_ours'] / n:.1%}")
