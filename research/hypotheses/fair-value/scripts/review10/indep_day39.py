"""Review 10, item 2: an independent account of Day 39's REAL fills. Imports nothing from the author's scripts.

usage: python3 -I indep_day39.py [DAY39_DIR] [--horizon 500]
Reads my_trades_day_39.csv and prices_day_39.csv (semicolon CSVs; our side is "SUBMISSION").
For each of our fills at tick t on symbol s, the book is the price file's row (t, s): best bid b, best ask a,
mid m = (b + a) / 2 (the file's mid_price where a side is missing).
  take     we bought at or above a, or sold at or below b
  resting  otherwise
  edge     signed lots x (m - price): what the fill made at the mid of its own tick (negative for takes = spread paid)
  edge_h   signed lots x (m(t + h ticks) - price), h = 500 ticks of 100 timestamps, last mid if beyond the close
Counterparties are split into bot codes (B + digits) and other names. Also: cash + position x last mid per
product family, which section 29 gives as +15,007.
"""
import csv
import re
import sys
from collections import defaultdict

DIR = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/home/user/data/raw/day39"
H = int(sys.argv[sys.argv.index("--horizon") + 1]) if "--horizon" in sys.argv else 500
BOT = re.compile(r"^B\d+$")
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")


def fam(sym):
    if sym in ("CARROT", "POTATO", "BROCCOLI"):
        return "spot"
    if sym == "VEGGIE_BASKET":
        return "basket"
    if FUT.match(sym):
        return "futures"
    return "options"


def num(x):
    return float(x) if x not in ("", None) else None


book = {}                                               # (ts, sym) -> (bid, ask, mid)
mids = defaultdict(dict)                                # sym -> ts -> mid
with open(f"{DIR}/prices_day_39.csv") as f:
    for r in csv.DictReader(f, delimiter=";"):
        ts, s = int(r["timestamp"]), r["product"]
        b, a, m = num(r["bid_price_1"]), num(r["ask_price_1"]), num(r["mid_price"])
        mm = (b + a) / 2 if b is not None and a is not None else m
        book[(ts, s)] = (b, a, mm)
        if mm:
            mids[s][ts] = mm
last_ts = {s: max(v) for s, v in mids.items()}


def mid_at(s, ts):
    if ts > last_ts[s]:
        ts = last_ts[s]
    v = mids[s]
    while ts not in v and ts > 0:                       # a tick with no two-sided book: the last mid before it
        ts -= 100
    return v.get(ts)


acc = defaultdict(lambda: [0, 0.0, 0.0])                 # key -> lots, edge at fill, edge at horizon
cash, pos = defaultdict(float), defaultdict(int)
missing = 0
with open(f"{DIR}/my_trades_day_39.csv") as f:
    for r in csv.DictReader(f, delimiter=";"):
        ts, s, px, q = int(r["timestamp"]), r["symbol"], float(r["price"]), abs(int(r["quantity"]))
        we_buy = r["buyer"] == "SUBMISSION"
        other = r["seller"] if we_buy else r["buyer"]
        sg = 1 if we_buy else -1
        pos[s] += sg * q
        cash[s] -= sg * q * px
        bk = book.get((ts, s))
        if bk is None or bk[0] is None and bk[1] is None:
            missing += 1
            continue
        b, a, m = bk
        take = (we_buy and a is not None and px >= a) or (not we_buy and b is not None and px <= b)
        mh = mid_at(s, ts + 100 * H)
        who = "bot" if BOT.match(other) else "other"
        e, eh = sg * q * (m - px), sg * q * (mh - px)
        for key in (("take" if take else "rest", who, "all"), ("take" if take else "rest", who, fam(s)),
                    ("take" if take else "rest", "all", "all"), ("take" if take else "rest", "name", other)):
            x = acc[key]
            x[0] += q; x[1] += e; x[2] += eh

print(f"fills with no book row: {missing}")
print(f"{'kind':5} {'who':6} {'family':14} {'lots':>7} {'edge@fill':>11} {'per lot':>8} {'edge@' + str(H):>11}")
for k in sorted(acc, key=lambda k: (k[0], k[1] == "name", k[1], k[2])):
    if k[1] == "name" and acc[k][0] < 30:
        continue
    l, e, eh = acc[k]
    print(f"{k[0]:5} {k[1]:6} {k[2]:14} {l:7d} {e:11.1f} {e / l:8.2f} {eh:11.1f}")
tot = defaultdict(float)
for s in pos:
    tot[fam(s)] += cash[s] + pos[s] * mid_at(s, last_ts[s])
print("cash + position x last mid:", {k: round(v, 1) for k, v in tot.items()}, "total", round(sum(tot.values()), 1))
lots = sum(v[0] for k, v in acc.items() if k[1:] == ("all", "all"))
print("all lots", lots)
