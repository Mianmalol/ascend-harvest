"""Edge and markout of a replay's own fills, per product group.

Usage: python3 fill_markouts.py OUT.csv PRICES.csv FILLS.csv LABEL [PRICES.csv FILLS.csv LABEL ...]

edge      side * (mid at the fill tick - fill price) per unit: the half-spread captured on entry
mo_5/50   side * (mid 5 or 50 ticks later - fill price) per unit: what the fill was worth after the price moved
A maker that is picked off shows positive edge but a smaller or negative mo_50.
"""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_tape import group, load_book  # noqa: E402


def one(prices, fills, label):
    day, book = load_book(prices)
    ts_all = sorted({t for t, _ in book})
    idx = {t: i for i, t in enumerate(ts_all)}
    mid = {(idx[t], s): (a + b) / 2 for (t, s), (b, a) in book.items()}
    acc = defaultdict(lambda: defaultdict(float))
    with open(fills, newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            s = r["product"]
            g = group(s)
            q = int(r["quantity"])
            p = float(r["price"])
            i = idx[int(r["timestamp"])]
            side = 1 if q > 0 else -1
            A = acc[g]
            A["volume"] += abs(q)
            m0 = mid.get((i, s))
            if m0 is not None:
                A["edge"] += side * (m0 - p) * abs(q)
                A["edge_q"] += abs(q)
            for k in (5, 50):
                m = mid.get((i + k, s))
                if m is not None:
                    A[f"mo_{k}"] += side * (m - p) * abs(q)
                    A[f"mo_{k}_q"] += abs(q)
    rows = []
    for g, A in sorted(acc.items()):
        row = {"label": label, "day": day, "group": g, "volume": int(A["volume"])}
        for k in ("edge", "mo_5", "mo_50"):
            row[k] = round(A[k] / A[k + "_q"], 3) if A[k + "_q"] else ""
        rows.append(row)
    return rows


def main():
    out = sys.argv[1]
    a = sys.argv[2:]
    rows = []
    for i in range(0, len(a), 3):
        rows += one(a[i], a[i + 1], a[i + 2])
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
