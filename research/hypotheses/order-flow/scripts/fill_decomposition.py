"""Split flow v1's spot P&L on the player days into spread captured at the fill and what the inventory then did.

Writes results/fill-decomposition.csv: one row per player day, fill assumption and spot product.
  edge   sum over fills of quantity x (two-level fair value at the fill - fill price): what the quote earned on the spot
  carry  replay P&L minus edge: what holding the resulting inventory to the close added or cost
  lots   total quantity filled; the gap between "us" and "inside" is fills taken from prints at the bots' quotes

usage: python3 fill_decomposition.py [TRADER.py]
"""
import csv, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("HARVEST_REPLAY", os.path.join(HERE, "..", "..", "..", "execution", "player-days")))
import replay
from features import fair_book
from load import DATAMODEL_DIR, SPOT, raw_path, round_of

TRADER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_flow_v1.py")
SCEN = {"us": ("us", 1.0, True), "others": ("others", 1.0, True), "inside": ("us", 1.0, False)}


def one(job):
    day, scen = job
    ties, share, touch = SCEN[scen]
    rnd = round_of(day)
    path = os.path.join(tempfile.gettempdir(), f"fills_{day}_{scen}.csv")
    res = replay.run(TRADER, raw_path("prices", rnd, day), raw_path("trades", rnd, day), raw_path("observations", rnd, day),
                     DATAMODEL_DIR, ties, share, (), path, touch, True)
    fills = pd.read_csv(path, sep=";")
    rows = []
    for prod in SPOT:
        g = fills[fills["product"] == prod]
        pnl = res["by_product"].get(prod, {}).get("pnl", 0.0)
        if len(g):
            fair, _ = fair_book(day, prod)
            q = g.quantity.values
            edge = float(np.nansum(q * (fair.reindex(g.timestamp // 100).values - g.price.values)))
            pos = np.cumsum(q)
            rows.append([rnd, day, scen, prod, round(pnl), round(edge), round(pnl - edge), int(np.abs(q).sum()), int(np.abs(pos).max()), int(pos[-1])])
        else:
            rows.append([rnd, day, scen, prod, round(pnl), 0, round(pnl), 0, 0, 0])
    return rows


if __name__ == "__main__":
    jobs = [(d, s) for d in (1, 2, 3, 19, 20, 21) for s in SCEN]
    with ProcessPoolExecutor(4) as ex:
        rows = [r for part in ex.map(one, jobs) for r in part]
    with open(os.path.join(HERE, "..", "results", "fill-decomposition.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["round", "day", "fills", "product", "pnl", "edge", "carry", "lots", "max_abs_position", "closing_position"])
        w.writerows(rows)
    d = pd.DataFrame(rows, columns=["round", "day", "fills", "product", "pnl", "edge", "carry", "lots", "maxpos", "end"])
    print((d.groupby(["round", "fills"])[["pnl", "edge", "carry", "lots"]].sum() / 1000).round(1).to_string())
