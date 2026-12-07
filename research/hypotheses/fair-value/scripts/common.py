"""Loaders shared by the fair-value scripts.

HARVEST_NPZ (default /home/user/data/npz) holds one cache per day built by build_cache.py:
d<day>.npz (best two bid/ask levels and mid, 10,000 ticks x products), t<day>.pkl (public tape),
o<day>.pkl (observations) and fills_named.pkl (our fills from saved official backtests, with the bot named).
"""
import functools
import os
import re

import numpy as np
import pandas as pd

D = os.environ.get("HARVEST_NPZ", "/home/user/data/npz")
HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")
MARKS_CSV = os.path.join(HERE, "..", "..", "derivatives", "futures-curve", "results", "close-marks.csv")
CROPS = ["CARROT", "POTATO", "BROCCOLI"]
BOT_DAYS = range(22, 37)
LIM = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}   # spot and basket position limits
FUT_LIM = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}                      # per futures contract


@functools.lru_cache(None)
def day(d):
    z = np.load(f"{D}/d{d}.npz", allow_pickle=True)
    prods = [str(x) for x in z["prods"]]
    r = {"prods": prods, "ix": {s: i for i, s in enumerate(prods)}}
    for k in z.files:
        if k != "prods":
            r[k] = z[k]
    r["b1"], r["a1"], r["mid"] = r["bid_price_1"], r["ask_price_1"], r["mid_price"]
    return r


def col(d, sym, k="mid"):
    r = day(d)
    return r[k][:, r["ix"][sym]]


def futs(d, crop):
    """[(expiry day, symbol)] for one crop, nearest first."""
    out = []
    for s in day(d)["prods"]:
        m = re.fullmatch(crop + r"_F(\d+)", s)
        if m:
            out.append((int(m.group(1)), s))
    return sorted(out)


def far(d, crop):
    """Mean mid of the crop's futures with 7+ days left (they share one hidden mark)."""
    return np.nanmean([col(d, s) for e, s in futs(d, crop) if e + 1 - d >= 7], axis=0)


def near(d, crop):
    x = [col(d, s) for e, s in futs(d, crop) if e + 1 - d < 7]
    return np.nanmean(x, axis=0)


def crop_of(sym):
    for c in CROPS:
        if sym.startswith(c):
            return c
    return "BASKET"


def kind_of(sym):
    if sym == "VEGGIE_BASKET":
        return "basket"
    if "_F" in sym:
        return "futures"
    if "_C" in sym or "_P" in sym:
        return "options"
    return "spot"


def named_fills():
    """One row per fill a quoting trader received in a saved official backtest: bot_side = +1 if the bot bought."""
    f = pd.read_pickle(f"{D}/fills_named.pkl").drop_duplicates(["day", "timestamp", "product", "counterparty"]).copy()
    f["tick"] = f["timestamp"] // 100
    f["crop"] = f["product"].map(crop_of)
    f["kind"] = f["product"].map(kind_of)
    return f
