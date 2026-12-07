"""Independent loaders from raw CSVs (no import of the author's code)."""
import os, re, csv
import numpy as np, pandas as pd

RAW = "/home/user/data/raw/round_3/round_3"
FILLS = "/home/user/data/raw/fills"
MARKS_CSV = "/home/user/ascend-harvest/research/hypotheses/derivatives/futures-curve/results/close-marks.csv"
N = 10000
CROPS = ["CARROT", "POTATO", "BROCCOLI"]
SPOT_LIM = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40}
BASKET_LIM = 30
FUT_LIM = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
PREF = ("issue6/center", "edge-study/center", "basket-flow/control", "issue6/midpoint")
_cache = {}

def prices(d):
    if d in _cache:
        return _cache[d]
    p = pd.read_csv(f"{RAW}/prices_round_3_day_{d}.csv", sep=";")
    assert (p["timestamp"] % 100 == 0).all()
    p["tick"] = p["timestamp"] // 100
    out = {}
    for sym, g in p.groupby("product"):
        g = g.set_index("tick").reindex(range(N))
        out[sym] = {k: g[k].to_numpy(dtype=float) for k in
                    ("bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1", "mid_price",
                     "bid_price_2", "bid_volume_2", "ask_price_2", "ask_volume_2")}
    _cache[d] = out
    return out

def tape(d):
    t = pd.read_csv(f"{RAW}/trades_round_3_day_{d}.csv", sep=";")
    t["tick"] = t["timestamp"] // 100
    return t

def ears(d, pref=PREF):
    for p in pref:
        f = f"{FILLS}/{p}/day_{d}.csv"
        if os.path.exists(f):
            t = pd.read_csv(f, sep=";")
            t["tick"] = t["timestamp"] // 100
            t["bot_side"] = -np.sign(t["quantity"])
            return t, p
    raise FileNotFoundError(d)

def marks():
    m = {}
    for r in csv.DictReader(open(MARKS_CSV)):
        m[(int(r["day"]), r["symbol"])] = float(r["close_mark"])
    return m

def futures_of(d, crop):
    out = []
    for s in prices(d):
        mm = re.fullmatch(crop + r"_F(\d+)", s)
        if mm:
            out.append((int(mm.group(1)), s))
    return sorted(out)
