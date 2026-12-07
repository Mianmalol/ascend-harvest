"""Option prints on Round 2 player days and Round 3 bot days: where they print and what the taker earns.

Writes results/option-tape.csv. A taker's edge is the option midpoint's move in their direction over the next
50 ticks minus what they paid away from the midpoint. Makers earn the opposite.
"""
import csv, os, re
import numpy as np
import pandas as pd

from load import book, prices, trades

OPT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_([CP])(\d*)_(\d+)$")


def study(d):
    p = prices(d)
    p = p[p["product"].str.match(OPT)].copy()
    p["tick"] = p.timestamp // 100
    tr = trades(d)
    tr = tr[tr.symbol.str.match(OPT)].copy()
    tr["tick"] = tr.timestamp // 100
    crop_mid = {}
    for c in ("CARROT", "POTATO", "BROCCOLI"):
        b = book(d, c)
        crop_mid[c] = ((b.bid_price_1 + b.ask_price_1) / 2).ffill()
    rows = []
    for sym, b in p.groupby("product"):
        t = tr[tr.symbol == sym]
        if not len(t):
            continue
        b = b.set_index("tick").reindex(range(10000))
        mid = ((b.bid_price_1 + b.ask_price_1) / 2).ffill().bfill()
        m = OPT.match(sym)
        bb = b.bid_price_1.reindex(t.tick).values
        ba = b.ask_price_1.reindex(t.tick).values
        md = mid.reindex(t.tick).values
        side = np.where(t.price.values >= ba, 1, np.where(t.price.values <= bb, -1, np.sign(t.price.values - md)))
        idx = np.minimum(t.tick.values + 50, 9999)
        und = (crop_mid[m.group(1)].values[idx] - crop_mid[m.group(1)].reindex(t.tick).values) * side * (1 if m.group(2) == "C" else -1)
        rows.append(pd.DataFrame({"q": t.quantity.values, "touch": (t.price.values >= ba) | (t.price.values <= bb), "hs": (ba - bb) / 2,
                                  "paid": np.abs(t.price.values - md), "mo50": (mid.values[idx] - md) * side, "und50": und}))
    return pd.concat(rows).dropna()


out = []
for name, days in {"Round 2 player days 19-21": (19, 20, 21), "Round 3 bot days 30-36": tuple(range(30, 37))}.items():
    e = pd.concat([study(d) for d in days])
    for lab, g in (("at the bots' quotes", e[e.touch]), ("inside the spread", e[~e.touch])):
        if not len(g):
            continue
        w = g.q
        out.append([name, lab, round(w.sum() / len(days)), round(float(np.average(g.hs, weights=w)), 2), round(float(np.average(g.paid, weights=w)), 2),
                    round(float(np.average(g.mo50, weights=w)), 2), round(float(np.average(g.und50, weights=w)), 2),
                    round(float(((g.mo50 - g.paid) * w).sum() / len(days)))])
        print(out[-1], flush=True)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "option-tape.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["sample", "where", "lots_per_day", "mean_half_spread", "paid_from_mid", "option_mid_move_50_ticks", "crop_move_in_options_favour_50_ticks", "taker_edge_per_day"])
    w.writerows(out)
