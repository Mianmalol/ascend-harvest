import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, pandas as pd
from load import *
from rule import run_day

_tv = {}
def tape_touch_volume(d):
    """per symbol: (volume printed at ask1 at tick i, volume printed at bid1 at tick i) on the bot-only tape"""
    if d in _tv: return _tv[d]
    P = prices(d); T = tape(d); out = {}
    for sym, g in T.groupby("symbol"):
        if sym not in P: continue
        a, b = P[sym]["ask_price_1"], P[sym]["bid_price_1"]
        tk, px, q = g.tick.values, g.price.values, g.quantity.values
        va = np.zeros(N); vb = np.zeros(N)
        np.add.at(va, tk[px == a[tk]], q[px == a[tk]])
        np.add.at(vb, tk[px == b[tk]], q[px == b[tk]])
        out[sym] = (va, vb)
    _tv[d] = out
    return out

def avail_after_tape(d, sym):
    P = prices(d)[sym]; va, vb = tape_touch_volume(d).get(sym, (np.zeros(N), np.zeros(N)))
    return np.maximum(P["ask_volume_1"] - va, 0), np.maximum(P["bid_volume_1"] - vb, 0)

def avail_half(d, sym):
    P = prices(d)[sym]
    return np.floor(P["ask_volume_1"] / 2), np.floor(P["bid_volume_1"] / 2)

def avail_min(d, sym):
    (a1, b1), (a2, b2) = avail_after_tape(d, sym), avail_half(d, sym)
    return np.minimum(a1, a2), np.minimum(b1, b2)

if __name__ == "__main__":
    base = pd.read_pickle(__import__("os").environ.get("REVIEW_SCRATCH", "/tmp/review") + "/mine_base.pkl")
    res = {"full displayed (author)": base}
    for name, fn in (("left after tape at that price", avail_after_tape), ("half displayed", avail_half), ("min(left after tape, half)", avail_min)):
        res[name] = pd.DataFrame([run_day(d, avail_fn=fn) for d in range(22, 37)]).set_index("day")
    tab = pd.DataFrame({k: v.total.round(0) for k, v in res.items()})
    print(tab.to_string())
    for k, v in res.items():
        print(f"{k:32s} 22-29 {v.loc[22:29,'total'].mean():9.0f}  30-36 {v.loc[30:36,'total'].mean():9.0f}  days>0 {(v.total>0).sum()}/15  lots/day {v.lots.mean():.0f}"
              f" | fut {v.loc[22:29,'futures'].mean():.0f}/{v.loc[30:36,'futures'].mean():.0f} spot {v.loc[22:29,'spot'].mean():.0f}/{v.loc[30:36,'spot'].mean():.0f} basket {v.loc[22:29,'basket'].mean():.0f}/{v.loc[30:36,'basket'].mean():.0f}")
    pd.to_pickle(res, __import__("os").environ.get("REVIEW_SCRATCH", "/tmp/review") + "/realism.pkl")
