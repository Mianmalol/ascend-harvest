import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, pandas as pd
from load import *
from rule import run_day
auth = pd.read_csv("/home/user/ascend-harvest/research/hypotheses/fair-value/results/follow-controls.csv").set_index("variant")
def blk(kw):
    R = pd.DataFrame([run_day(d, **kw) for d in range(22, 37)]).set_index("day")
    return round(R.loc[22:29, "total"].mean()), round(R.loc[30:36, "total"].mean()), int((R.total > 0).sum())
for name, kw, key in (("flipped", dict(flip=-1), "direction flipped"), ("3 late", dict(late=3), "3 ticks late"), ("10 late", dict(late=10), "10 ticks late"),
                      ("50 late", dict(late=50), "50 ticks late"), ("hl 100/500", dict(hl_spot=100, hl_fut=500), "half-lives halved (100 / 500)"),
                      ("hl 400/2000", dict(hl_spot=400, hl_fut=2000), "half-lives doubled (400 / 2000)"),
                      ("same tick (late 0, not achievable)", dict(late=0), None), ("1 tick early (late -1)", dict(late=-1), None),
                      ("10 early", dict(late=-10), None), ("200 late", dict(late=200), None), ("1000 late", dict(late=1000), None)):
    a = (int(auth.loc[key, "total_22-29"]), int(auth.loc[key, "total_30-36"]), auth.loc[key, "days_positive"]) if key else None
    print(f"{name:36s} mine {blk(kw)}  author {a}", flush=True)
