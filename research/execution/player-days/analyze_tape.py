"""Describe one day's recorded market: volume, where prints sit against the book, price speed and taker markouts.

Usage: python3 analyze_tape.py OUT.csv PRICES.csv TRADES.csv [PRICES.csv TRADES.csv ...]

For each day and product group (each spot product; all options together; all futures together) it writes:
  volume, prints          recorded traded quantity and number of prints
  at_touch/inside/beyond  share of volume printed at the recorded best bid or ask, strictly inside the spread
                          (only players quote there) or past the touch (a sweep into deeper levels)
  inside_1/inside_2p      share of volume printed exactly one tick inside the touch (where our quotes sit) or two
                          or more ticks inside (better than our quotes)
  spread                  mean recorded best ask minus best bid
  move_1/move_10/move_100 mean absolute mid change over 1, 10 and 100 ticks
  vr_10                   variance ratio var(10-tick change) / (10 * var(1-tick change)); <1 means mean reversion
  taker_mo_5/_50          taker markout per unit: side * (mid k ticks later - print price), k = 5 and 50 ticks.
                          Negative means the taker paid for the spread and the maker side earned it.
  in_mo_5/_50             the same markout restricted to prints inside the spread (taker against a player quote)
  touch_mo_5/_50          the same markout restricted to prints at the recorded best bid or ask
Spot products only for the move and markout columns.
"""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from replay import FUT_RE, OPT_RE  # noqa: E402

SPOT = ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET", "SUNLIGHT_INDEX")


def group(sym):
    if sym in SPOT:
        return sym
    if OPT_RE.match(sym):
        return "OPTIONS"
    if FUT_RE.match(sym):
        return "FUTURES"
    return None


def load_book(path):
    book = {}
    day = None
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            day = int(r["day"])
            b, a = r["bid_price_1"], r["ask_price_1"]
            if b and a:
                book[(int(r["timestamp"]), r["product"])] = (int(float(b)), int(float(a)))
    return day, book


def analyze(prices, trades):
    day, book = load_book(prices)
    ts_all = sorted({t for t, _ in book})
    idx = {t: i for i, t in enumerate(ts_all)}
    mids = defaultdict(dict)
    spreads = defaultdict(list)
    for (t, s), (b, a) in book.items():
        mids[s][idx[t]] = (a + b) / 2
        g = group(s)
        if g:
            spreads[g].append(a - b)
    agg = defaultdict(lambda: defaultdict(float))
    with open(trades, newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            s = r["symbol"]
            g = group(s)
            if g is None:
                continue
            t, p, q = int(r["timestamp"]), int(float(r["price"])), int(float(r["quantity"]))
            A = agg[g]
            A["volume"] += q
            A["prints"] += 1
            ba = book.get((t, s))
            if ba is None:
                continue
            b, a = ba
            if p == a or p == b:
                A["at_touch"] += q
                place = "touch"
            elif b < p < a:
                A["inside"] += q
                place = "inside"
                if p == b + 1 or p == a - 1:
                    A["inside_1"] += q
                else:
                    A["inside_2p"] += q
            else:
                A["beyond"] += q
                place = "beyond"
            if g not in SPOT:
                continue
            side = 1 if p >= a else -1 if p <= b else (1 if p > (a + b) / 2 else -1 if p < (a + b) / 2 else 0)
            if side == 0:
                continue
            i = idx[t]
            for k in (5, 50):
                m = mids[s].get(i + k)
                if m is None:
                    continue
                mo = side * (m - p) * q
                A[f"taker_mo_{k}"] += mo
                A[f"taker_mo_{k}_q"] += q
                if place == "inside":
                    A[f"in_mo_{k}"] += mo
                    A[f"in_mo_{k}_q"] += q
                elif place == "touch":
                    A[f"touch_mo_{k}"] += mo
                    A[f"touch_mo_{k}_q"] += q
    rows = []
    for g in sorted(set(agg) | set(spreads)):
        A = agg[g]
        v = A["volume"] or 1.0
        row = {"day": day, "group": g, "volume": int(A["volume"]), "prints": int(A["prints"]),
               "at_touch": round(A["at_touch"] / v, 4), "inside": round(A["inside"] / v, 4),
               "beyond": round(A["beyond"] / v, 4), "inside_1": round(A["inside_1"] / v, 4),
               "inside_2p": round(A["inside_2p"] / v, 4),
               "spread": round(sum(spreads[g]) / max(1, len(spreads[g])), 3)}
        if g in SPOT:
            m = mids[g]
            for k in (1, 10, 100):
                d = [abs(m[i + k] - m[i]) for i in m if i + k in m]
                row[f"move_{k}"] = round(sum(d) / max(1, len(d)), 3)
            d1 = [m[i + 1] - m[i] for i in m if i + 1 in m]
            d10 = [m[i + 10] - m[i] for i in m if i + 10 in m]
            var = lambda x: sum(y * y for y in x) / max(1, len(x)) - (sum(x) / max(1, len(x))) ** 2
            row["vr_10"] = round(var(d10) / (10 * var(d1)), 3) if d1 and var(d1) else ""
            for k in (5, 50):
                row[f"taker_mo_{k}"] = round(A[f"taker_mo_{k}"] / A[f"taker_mo_{k}_q"], 3) if A[f"taker_mo_{k}_q"] else ""
                row[f"in_mo_{k}"] = round(A[f"in_mo_{k}"] / A[f"in_mo_{k}_q"], 3) if A[f"in_mo_{k}_q"] else ""
                row[f"touch_mo_{k}"] = round(A[f"touch_mo_{k}"] / A[f"touch_mo_{k}_q"], 3) if A[f"touch_mo_{k}_q"] else ""
        rows.append(row)
    return rows


def main():
    out = sys.argv[1]
    pairs = list(zip(sys.argv[2::2], sys.argv[3::2]))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(analyze, *zip(*pairs)))
    rows = [r for rs in res for r in rs]
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
