"""Build the per-day caches the other scripts read.

usage: build_cache.py OUT_DIR ROUND3_DIR FILLS_DIR [DAY37_DIR] [EARLIER_DIR]
ROUND3_DIR: prices/trades/observations_round_3_day_<22..36>.csv (the round 3 zip in the private release).
FILLS_DIR:  fill exports of saved official backtests, <study>/<arm>/day_<n>.csv with a counterparty column
            (release assets of the basket-flow, edge-study, issue 6 and day-37-validation runs).
DAY37_DIR:  prices_day_37.csv, trades_day_37.csv, observations_day_37.csv, my_trades_day_37.csv (kept out of the repository).
EARLIER_DIR: round_1 and round_2 folders of the earlier-rounds zip (days 1-3 and 19-21).
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

COLS = ["bid_price_1", "bid_volume_1", "bid_price_2", "bid_volume_2", "ask_price_1", "ask_volume_1",
        "ask_price_2", "ask_volume_2", "mid_price"]


def cache(out, d, prices, trades, observations):
    p = pd.read_csv(prices, sep=";")
    prods = list(p["product"].unique())
    n = p["timestamp"].nunique()
    ti = (p["timestamp"].values // 100).astype(int)
    si = p["product"].map({s: i for i, s in enumerate(prods)}).values
    arr = {}
    for c in COLS:
        a = np.full((n, len(prods)), np.nan)
        a[ti, si] = p[c].values
        arr[c] = a
    np.savez_compressed(f"{out}/d{d}.npz", prods=np.array(prods), **arr)
    pd.read_csv(trades, sep=";").to_pickle(f"{out}/t{d}.pkl")
    pd.read_csv(observations, sep=";").to_pickle(f"{out}/o{d}.pkl")


def main():
    out, r3, fills = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    for d in range(22, 37):
        cache(out, d, *(f"{r3}/{k}_round_3_day_{d}.csv" for k in ("prices", "trades", "observations")))
    if len(sys.argv) > 4:
        d37 = sys.argv[4]
        cache(out, 37, *(f"{d37}/{k}_day_37.csv" for k in ("prices", "trades", "observations")))
        pd.read_csv(f"{d37}/my_trades_day_37.csv", sep=";").to_pickle(f"{out}/my37.pkl")
    if len(sys.argv) > 5:
        for rnd, days in ((1, (1, 2, 3)), (2, (19, 20, 21))):
            for d in days:
                b = f"{sys.argv[5]}/round_{rnd}"
                cache(out, d, *(f"{b}/{k}_round_{rnd}_day_{d}.csv" for k in ("prices", "trades", "observations")))
    rows = []
    for f in glob.glob(f"{fills}/*/*/day_*.csv") + glob.glob(f"{fills}/*/*/*/day_*.csv"):
        t = pd.read_csv(f, sep=";")
        if "counterparty" not in t.columns:
            continue
        t["day"] = int(os.path.basename(f).split("_")[1].split(".")[0])
        t["run"] = os.path.relpath(f, fills)
        rows.append(t)
    F = pd.concat(rows).drop_duplicates(["day", "timestamp", "product", "counterparty", "price"])
    F["bot_side"] = -np.sign(F["quantity"])          # our quantity < 0: we sold, so the bot bought
    F.to_pickle(f"{out}/fills_named.pkl")


if __name__ == "__main__":
    main()
