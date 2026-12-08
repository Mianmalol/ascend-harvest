"""Shared loading for the temperature scripts (sections 16 and 17). Reads the same per-day cache that signals.py writes.

panel(day) -> (P, trades, observations): P is a dict of wide frames (index tick 0..9999, columns product) for the first
two book levels. The live day ($HARVEST_LIVE_DAY, default 37) comes from LIVE_DIR and the tape with our own takes removed; other days from HARVEST_DATA.
"""
import os
import pickle
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "order-flow", "scripts"))
import load                      # noqa: E402

FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
CROPS = ("CARROT", "POTATO", "BROCCOLI")
SPOT = ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET")
COLS = ["bid_price_1", "ask_price_1", "bid_price_2", "ask_price_2", "bid_volume_1", "ask_volume_1", "bid_volume_2", "ask_volume_2"]
FIT, CHECK = range(22, 30), range(30, 37)
LIVE = int(os.environ.get("HARVEST_LIVE_DAY", "37"))     # the live day read from LIVE_DIR (37 or 38)


def block(day):
    return f"Day {LIVE}" if day == LIVE else ("fit 22-29" if day in FIT else "check 30-36")


def panel(day, live_dir, tape, cache):
    f = f"{cache}/signals_panel_{day}.pkl"
    if os.path.exists(f):
        return pickle.load(open(f, "rb"))
    if day == LIVE:
        p, t, o = (pd.read_csv(f"{live_dir}/prices_day_{LIVE}.csv", sep=";"), pd.read_csv(tape, sep=";"),
                   pd.read_csv(f"{live_dir}/observations_day_{LIVE}.csv", sep=";"))
    else:
        p, t, o = load.prices(day), load.trades(day), load.obs(day)
    p["tick"] = p.timestamp // 100
    P = {c: p.pivot(index="tick", columns="product", values=c).reindex(range(10000)).astype("float64") for c in COLS}
    t = t[["timestamp", "symbol", "price", "quantity"]].copy()
    t["tick"] = t.timestamp // 100
    out = (P, t, o.reset_index(drop=True))
    os.makedirs(cache, exist_ok=True)
    pickle.dump(out, open(f, "wb"))
    return out


def quotes(P):
    bid, ask = P["bid_price_1"].ffill().bfill(), P["ask_price_1"].ffill().bfill()
    return bid, ask, (bid + ask) / 2


def far_futures(columns, crop, day):
    """The crop's futures that do not expire on this day, nearest first."""
    fs = [s for s in columns if FUT.match(s) and s.startswith(crop) and int(FUT.match(s).group(2)) > day]
    return sorted(fs, key=lambda s: int(FUT.match(s).group(2)))
