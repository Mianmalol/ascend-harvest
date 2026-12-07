"""Load the exchange's semicolon CSVs (cached as parquet) as per-product book and trade frames.

Data root: $HARVEST_DATA, by default the repository's data/ folder, laid out as in the player-day study:
raw/round_3/ (days 22-36, with the exchange's datamodel.py) and raw/earlier/round_1/ and round_2/ (player days
1-3 and 19-21). $HARVEST_DATAMODEL overrides the folder that holds datamodel.py. Parquet copies go to cache/.
"""
import os
import sys
import pandas as pd
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("HARVEST_DATA", os.path.join(HERE, "..", "..", "..", "..", "data"))
RAW = f"{ROOT}/raw"
CACHE = f"{ROOT}/cache"
DAYS = {1: (1, 2, 3), 2: (19, 20, 21), 3: tuple(range(22, 37))}
SPOT = ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET")


def _folder(rnd):
    names = ("round_3", "round_3_x/round_3") if rnd == 3 else (f"earlier/round_{rnd}", f"earlier_x/round_{rnd}")
    for name in names:
        if os.path.isdir(f"{RAW}/{name}"):
            return f"{RAW}/{name}"
    return f"{RAW}/{names[0]}"


DATAMODEL_DIR = os.environ.get("HARVEST_DATAMODEL", _folder(3))


def raw_path(kind, rnd, day):
    return f"{_folder(rnd)}/{kind}_round_{rnd}_day_{day}.csv"


def round_of(day):
    for r, ds in DAYS.items():
        if day in ds:
            return r
    raise KeyError(day)


def prices(day):
    rnd = round_of(day)
    p = f"{CACHE}/prices_{day}.parquet"
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        df = pd.read_csv(raw_path("prices", rnd, day), sep=";")
        df = df.drop(columns=["profit_and_loss"])
        df.to_parquet(p)
    return pd.read_parquet(p)


def trades(day):
    rnd = round_of(day)
    p = f"{CACHE}/trades_{day}.parquet"
    if not os.path.exists(p):
        df = pd.read_csv(raw_path("trades", rnd, day), sep=";")
        df = df.drop(columns=["buyer", "seller", "currency"])
        df.to_parquet(p)
    return pd.read_parquet(p)


def obs(day):
    rnd = round_of(day)
    return pd.read_csv(raw_path("observations", rnd, day), sep=";")


def book(day, product):
    """Book of one product indexed by tick number (0..9999), NaN where missing."""
    df = prices(day)
    d = df[df["product"] == product].copy()
    d["tick"] = d["timestamp"] // 100
    d = d.set_index("tick").reindex(range(10000))
    return d


if __name__ == "__main__":
    for r, ds in DAYS.items():
        for d in ds:
            a = prices(d)
            b = trades(d)
            print(r, d, len(a), len(b), a["product"].nunique(), flush=True)
