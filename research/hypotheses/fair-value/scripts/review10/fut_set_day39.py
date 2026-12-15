"""Review 10, item 2: futures position money while B47's side is set, from Day 39's REAL fills and positions.
Independent of the author's code (nothing imported); an approximation of the entry's futures side.

usage: python3 -I fut_set_day39.py [DAY39_DIR [CROP START_TICK END_TICK]]
Side of a crop's futures: B47's fading tally (weight 1, half-life 1000 ticks) over its fills on our resting quotes of
that crop's futures (price strictly inside the tick's best bid and ask), +1 when it bought from us; a fill at tick t is
heard at t + 1; the side is set while |tally| >= 0.5. Approximations against the entry: the tally is read every tick
(the entry reads it at a fill or every 4 ticks), and player-led and jump sides are not modelled.
pos_set = sum over ticks t with the side set of real position after t's fills x (mid(t+1) - mid(t)), per futures
contract, summed per crop; pos_unset the same over the other ticks. Also a split by the spot side, approximated
the same way from B45 (1, 200), B16 (1, 100), B04 (1/3, 50), B29 (1/3, 20) fills on the crop's spot quotes.
"""
import csv
import re
import sys
from collections import defaultdict

DIR = sys.argv[1] if len(sys.argv) > 1 else "/home/user/data/raw/day39"
TL = sys.argv[2:5] if len(sys.argv) > 4 else None    # optional: CROP START END, print the sides and the futures position on change
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
CROPS = ("CARROT", "POTATO", "BROCCOLI")
SPOTV = {"B45": (1.0, 200), "B16": (1.0, 100), "B04": (1 / 3, 50), "B29": (1 / 3, 20)}

book = defaultdict(dict)                                # sym -> tick -> (bid, ask, mid)
with open(f"{DIR}/prices_day_39.csv") as f:
    for r in csv.DictReader(f, delimiter=";"):
        if not r["bid_price_1"] or not r["ask_price_1"]:
            continue
        b, a = float(r["bid_price_1"]), float(r["ask_price_1"])
        book[r["product"]][int(r["timestamp"]) // 100] = (b, a, (b + a) / 2)

fills = defaultdict(list)                               # tick -> (sym, signed lots for us, price, other)
with open(f"{DIR}/my_trades_day_39.csv") as f:
    for r in csv.DictReader(f, delimiter=";"):
        we_buy = r["buyer"] == "SUBMISSION"
        fills[int(r["timestamp"]) // 100].append((r["symbol"], (1 if we_buy else -1) * abs(int(r["quantity"])),
                                                   float(r["price"]), r["seller"] if we_buy else r["buyer"]))

futs = sorted(s for s in book if FUT.match(s))
tally = {c: 0.0 for c in CROPS}
spot = {(c, v): 0.0 for c in CROPS for v in SPOTV}
pos = defaultdict(int)
mid = {}
acc = defaultdict(float)
heard, heard_s = defaultdict(float), defaultdict(float)
for t in range(10000):
    # what is heard at t: fills of t - 1 (added before t's sides are read)
    for c in CROPS:
        tally[c] = tally[c] * 0.5 ** (1 / 1000) + heard[c]
        for v, (w, hl) in SPOTV.items():
            spot[(c, v)] = spot[(c, v)] * 0.5 ** (1 / hl) + heard_s[(c, v)]
    heard, heard_s = defaultdict(float), defaultdict(float)
    side = {c: 1 if tally[c] >= 0.5 else -1 if tally[c] <= -0.5 else 0 for c in CROPS}
    sconf = {c: sum(spot[(c, v)] for v in SPOTV) for c in CROPS}
    sside = {c: 1 if sconf[c] >= 0.5 else -1 if sconf[c] <= -0.5 else 0 for c in CROPS}
    # the move from t - 1 to t on the position held after t - 1's fills, under t - 1's sides
    for s in futs:
        m = book[s].get(t, (None, None, mid.get(s)))[2]
        if s in mid and m is not None and pos[s]:
            c = FUT.match(s).group(1)
            sd, ss = prev_side[c], prev_sside[c]
            o = "none" if not ss else ("agree" if ss * pos[s] > 0 else "against")
            acc[(c, "set" if sd else "unset", o)] += pos[s] * (m - mid[s])
        if m is not None:
            mid[s] = m
    for s, q, px, other in fills.get(t, ()):
        pos[s] += q
        bk = book[s].get(t)
        if bk is None or not bk[0] < px < bk[1]:
            continue                                     # a take of ours, or no book
        sg = -1 if q > 0 else 1                         # +1 when the other side bought from us
        if FUT.match(s) and other == "B47":
            heard[FUT.match(s).group(1)] += sg
        elif s in CROPS and other in SPOTV:
            heard_s[(s, other)] += sg * SPOTV[other][0]
    if TL and int(TL[1]) <= t <= int(TL[2]):
        c = TL[0]
        key = (side[c], sside[c], sum(pos[s] for s in futs if s.startswith(c + "_")))
        if key != globals().get("_last"):
            print("timeline", c, t, "futures side", side[c], "spot side", sside[c], "futures position", key[2])
            globals()["_last"] = key
    prev_side, prev_sside = dict(side), dict(sside)

tot = defaultdict(float)
for (c, st, o), v in sorted(acc.items()):
    print(f"{c:9} {st:6} spot {o:8} {v:10.1f}")
    tot[st] += v
    tot[(st, o)] += v
print({k: round(v, 1) for k, v in tot.items()})
print("futures position money, all ticks:", round(tot["set"] + tot["unset"], 1))
