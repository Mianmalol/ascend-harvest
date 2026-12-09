"""Review 8 (mechanism-anomalies section 19, fair-value section 26): shared readers, written from the raw files.

Nothing here imports the author's code. Run every script with `python3 -I`.
Live days: /home/user/data/raw/day{D}/..._day_{D}.csv ; bot days: round_3/..._round_3_day_{D}.csv
"""
import csv
import os
import re

import numpy as np

LIVE = os.environ.get("REVIEW_LIVE", "/home/user/data/raw")
BOTS = os.environ.get("REVIEW_BOTS", "/home/user/data/raw/round_3/round_3")
T = 10000
FAMS = ("basket", "crops", "futures", "options")


def family(sym):
    if sym == "VEGGIE_BASKET":
        return "basket"
    if sym in ("CARROT", "POTATO", "BROCCOLI"):
        return "crops"
    if re.fullmatch(r"[A-Z]+_F\d+", sym):
        return "futures"
    if re.fullmatch(r"[A-Z]+_[CP]\d+_\d+", sym):
        return "options"
    raise ValueError(sym)


def paths(day):
    if day >= 37:
        d = f"{LIVE}/day{day}"
        return {k: f"{d}/{k}_day_{day}.csv" for k in ("prices", "trades", "observations", "my_trades")}
    return {k: f"{BOTS}/{k}_round_3_day_{day}.csv" for k in ("prices", "trades", "observations")}


def read_book(day):
    """bid, ask, bid volume, ask volume as (T, n) arrays plus the symbol list. Missing cells stay NaN (none on 37/38)."""
    rows = {}
    with open(paths(day)["prices"]) as f:
        r = csv.reader(f, delimiter=";")
        h = next(r)
        ix = {c: i for i, c in enumerate(h)}
        for row in r:
            rows[(int(row[ix["timestamp"]]) // 100, row[ix["product"]])] = (
                row[ix["bid_price_1"]], row[ix["ask_price_1"]], row[ix["bid_volume_1"]], row[ix["ask_volume_1"]])
    syms = sorted({k[1] for k in rows})
    col = {s: j for j, s in enumerate(syms)}
    out = [np.full((T, len(syms)), np.nan) for _ in range(4)]
    for (t, s), v in rows.items():
        for a, x in zip(out, v):
            if x != "":
                a[t, col[s]] = float(x)
    return out[0], out[1], out[2], out[3], syms


def read_trades(path):
    """List of dicts: tick, buyer, seller, symbol, price, qty."""
    out = []
    with open(path) as f:
        r = csv.DictReader(f, delimiter=";")
        for row in r:
            out.append(dict(tick=int(row["timestamp"]) // 100, buyer=row["buyer"], seller=row["seller"], symbol=row["symbol"],
                            price=float(row["price"]), qty=int(row["quantity"])))
    return out


def without_ours(tape, ours):
    """Remove one tape print for each fill of ours with the same tick, symbol, price and quantity.

    Returns (rest, fills of ours that found no print)."""
    from collections import Counter
    need = Counter((o["tick"], o["symbol"], o["price"], o["qty"]) for o in ours)
    rest = []
    for p in tape:
        k = (p["tick"], p["symbol"], p["price"], p["qty"])
        if need.get(k, 0) > 0:
            need[k] -= 1
        else:
            rest.append(p)
    return rest, sum(need.values())
