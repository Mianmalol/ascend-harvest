"""Independent recomputation from a replay_named fills log and the raw price files (no repo imports)."""
import csv, re, sys
from collections import defaultdict
import pandas as pd, numpy as np

import os
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
MARKS = os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."), "research", "hypotheses", "derivatives", "futures-curve", "results", "close-marks.csv")
FILLS = os.environ.get("HARVEST_FILLS", "/home/user/data/raw/fills")
PREF = ("issue6/center", "edge-study/center", "basket-flow/control", "issue6/midpoint")
LIM = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FL = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
import os

def limit(sym):
    m = re.fullmatch(r"([A-Z]+)_F(\d+)", sym)
    return FL[m.group(1)] if m else LIM.get(sym)

def fam(sym, d):
    m = re.fullmatch(r"([A-Z]+)_F(\d+)", sym)
    if m: return "futures" if int(m.group(2)) > d else "expiring"
    if sym == "VEGGIE_BASKET": return "basket"
    return "spot" if sym in LIM else "other"

def check(d, log_path):
    px = pd.read_csv(f"{R3}/prices_round_3_day_{d}.csv", sep=";")
    px = px[px.bid_price_1.notna() & px.ask_price_1.notna()]
    book = {(int(t), s): (int(b), int(bv), int(a), int(av)) for t, s, b, bv, a, av in
            zip(px.timestamp, px["product"], px.bid_price_1, px.bid_volume_1, px.ask_price_1, px.ask_volume_1)}
    last = px.sort_values("timestamp").groupby("product").tail(1)
    lastmid = {s: (b + a) / 2 for s, b, a in zip(last["product"], last.bid_price_1, last.ask_price_1)}
    marks = {r["symbol"]: float(r["close_mark"]) for r in csv.DictReader(open(MARKS)) if int(r["day"]) == d}
    for p in PREF:
        f = f"{FILLS}/{p}/day_{d}.csv"
        if os.path.exists(f):
            saved = pd.read_csv(f, sep=";"); break
    # arrivals: (ts, product, taker side +1 buys from our ask, name) -> list of prices
    arr = defaultdict(list)
    for t, s, q, pr, cp in zip(saved.timestamp, saved["product"], saved.quantity, saved.price, saved.counterparty):
        arr[(int(t), s, 1 if q < 0 else -1, cp)].append(float(pr))
    L = pd.read_csv(log_path, sep=";")
    cash, pos = defaultdict(float), defaultdict(int)
    bad = defaultdict(int)
    take_tick = defaultdict(int); ear_tick = defaultdict(int)
    maxabs = defaultdict(int)
    # position path: end-of-tick positions, and intra-tick worst case (all buys first / all sells first)
    for ts, g in L.groupby("timestamp", sort=True):
        start = dict(pos)
        buys, sells = defaultdict(int), defaultdict(int)
        for s, q, pr, cp in zip(g["product"], g.quantity, g.price, g.counterparty):
            b, bv, a, av = book.get((ts, s), (None,) * 4)
            if cp == "BOOK":
                take_tick[(ts, s, np.sign(q))] += abs(q)
                if q > 0 and pr != a: bad["take buy not at best ask"] += 1
                if q < 0 and pr != b: bad["take sell not at best bid"] += 1
            else:
                if abs(q) != 1: bad["ear fill not one lot"] += 1
                ear_tick[(ts, s, np.sign(q))] += 1
                if q > 0 and pr != b + 1: bad["ear buy not at bid+1"] += 1
                if q < 0 and pr != a - 1: bad["ear sell not at ask-1"] += 1
                if a - b < 3: bad["ear fill with spread<3"] += 1
                key = (ts, s, 1 if q < 0 else -1, cp)
                prs = arr.get(key)
                if not prs: bad["ear fill without a saved-run arrival of that name/side/tick"] += 1
                else:
                    # taker would have paid: buys (q<0 for us) at >= our price; sells at <= our price
                    okp = any((p >= pr) if q < 0 else (p <= pr) for p in prs)
                    if not okp: bad["ear fill at a price worse for the taker than it paid"] += 1
            cash[s] -= q * pr; pos[s] += q
            (buys if q > 0 else sells)[s] += abs(q)
        for s in set(buys) | set(sells):
            lim = limit(s)
            if lim is None: bad["fill in unlisted product"] += 1; continue
            if start.get(s, 0) + buys[s] > lim or start.get(s, 0) - sells[s] < -lim: bad["start position + all fills of one side passes the limit"] += 1
            if abs(pos[s]) > lim: bad["end-of-tick position beyond limit"] += 1
            maxabs[s] = max(maxabs[s], abs(pos[s]))
    for (ts, s, sg), n in take_tick.items():
        b, bv, a, av = book[(ts, s)]
        if n > (av if sg > 0 else bv): bad["take lots above displayed size"] += 1
    for k, n in ear_tick.items():
        if n > 1: bad["more than one ear lot per side/product/tick"] += 1
    out = defaultdict(float); out_mid = defaultdict(float)
    for s in set(cash) | set(pos):
        f = fam(s, d)
        out[f] += cash[s] + pos[s] * marks.get(s, lastmid[s])
        out_mid[f] += cash[s] + pos[s] * lastmid[s]
    tot = out["spot"] + out["basket"] + out["futures"]
    totm = out_mid["spot"] + out_mid["basket"] + out_mid["futures"]
    endfut = {s: pos[s] for s in pos if fam(s, d) == "futures" and pos[s]}
    markgap = sum(pos[s] * (marks[s] - lastmid[s]) for s in pos if fam(s, d) == "futures" and s in marks)
    return dict(day=d, spot=round(out["spot"], 1), basket=round(out["basket"], 1), futures=round(out["futures"], 1), expiring=round(out["expiring"], 1),
                total=round(tot, 1), total_at_last_mid=round(totm, 1), futures_at_last_mid=round(out_mid["futures"], 1), mark_minus_mid_x_pos=round(markgap, 1),
                fills=len(L), ears=int((L.counterparty != "BOOK").sum()), take_lots=int(L[L.counterparty == "BOOK"].quantity.abs().sum()),
                max_pos_over_limit=max((maxabs[s] / limit(s) for s in maxabs), default=0), problems=dict(bad)), endfut

if __name__ == "__main__":
    d0 = sys.argv[1]; days = [int(x) for x in sys.argv[2:]]
    rows = []
    for d in days:
        r, endfut = check(d, f"{d0}/day_{d}.csv")
        rows.append(r)
    pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 200)
    print(pd.DataFrame(rows).set_index("day").to_string())
