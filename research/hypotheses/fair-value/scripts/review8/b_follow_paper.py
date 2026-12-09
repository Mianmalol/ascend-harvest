"""Review 8, part B(c): what does following a player by taking pay, straight from the raw files (no trader, no replay)?

usage: python3 -I b_follow_paper.py
For every fill where a player crossed the mid to hit our resting quote (live fills, Days 37 and 38; crops, basket,
futures), follow with one lot on the next tick at the bots' quote (buy at the ask if the player bought) and hold one
horizon (100 ticks crops and basket, 500 futures). Per lot:
  lead      the mid's move the player's way from the fill's tick to one horizon later (what the scorecard measures)
  in        what the follower pays to get in: next tick's quote against the fill tick's mid
  at mid    the follower's result valued at the mid one horizon after its entry
  out       the same after leaving at the bots' quote (a round trip by taking)
Fills in the last horizon of the day are left out. Nothing here is fitted.
"""
import os
import re
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import T, family, paths, read_book, read_trades

H = {"crops": 100, "basket": 100, "futures": 500}
for day in (37, 38):
    bid, ask, _, _, syms = read_book(day)
    mid = (bid + ask) / 2
    col = {s: j for j, s in enumerate(syms)}
    R = defaultdict(lambda: np.zeros(6))
    for o in read_trades(paths(day)["my_trades"]):
        we_buy = o["buyer"] == "SUBMISSION"
        name = o["seller"] if we_buy else o["buyer"]
        fam = family(o["symbol"])
        if re.fullmatch(r"B\d+", name) or fam not in H:
            continue
        s = -1 if we_buy else 1
        t, j = o["tick"], col[o["symbol"]]
        if not (bid[t, j] < o["price"] < ask[t, j]) or s * (o["price"] - mid[t, j]) <= 0:
            continue
        h = H[fam]
        if t + 1 + h > T - 1:
            continue
        q = o["qty"]
        entry = ask[t + 1, j] if s > 0 else bid[t + 1, j]
        exit_ = bid[t + 1 + h, j] if s > 0 else ask[t + 1 + h, j]
        v = np.array([q, q * s * (mid[t + h, j] - mid[t, j]), q * s * (entry - mid[t, j]), q * s * (mid[t + 1 + h, j] - entry), q * s * (exit_ - entry),
                      q * (ask[t, j] - bid[t, j]) / 2])
        for key in ((name, fam), (name, "all"), ("all players", fam), ("all players", "all")):
            R[key] += v
    print(f"== day {day}: one lot behind every fill of a player on our resting quote")
    print("   player       family    lots   lead   in    at mid   out  (half spread)")
    for key in sorted(R, key=lambda k: (k[0] == "all players", k[0], k[1])):
        v = R[key]
        if v[0] >= 50:
            print(f"   {key[0]:12s} {key[1]:8s} {v[0]:5.0f}  {v[1] / v[0]:+5.2f} {v[2] / v[0]:+5.2f}  {v[3] / v[0]:+6.2f} {v[4] / v[0]:+6.2f}   ({v[5] / v[0]:.2f})")
