"""Section 14: the frozen basket follower (player-day-winners/scripts/follower_sim.py, score 2.0) on Day 37,
and the same rule carried to futures without tuning.

usage: follow_futures.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT.csv
LIVE_DIR holds prices_day_37.csv; TAPE_37.csv is the Day 37 public tape (as published, or with our own takes removed
by day37_replay.py). CACHE_DIR is a scratch folder for parquet copies. Needs HARVEST_DATA for days 22-36.

Arms per futures contract (limits 30 / 40 / 15): own = the contract's own slow flow score; crop = the score of the
crop's pooled futures flow. Variants: on time, 1 / 3 / 5 ticks late, losing every same-tick race, score flipped.
"""
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "player-day-winners", "scripts"))
import common                    # noqa: E402,F401  (puts the order-flow loaders on the path)
import load                      # noqa: E402
import features                  # noqa: E402
import follower_sim as fs        # noqa: E402

LIVE_DIR, TAPE, CACHE, OUT = sys.argv[1:5]
load.DAYS[3] = tuple(range(22, 38))
_raw = load.raw_path
load.raw_path = lambda kind, rnd, day: (TAPE if kind == "trades" else f"{LIVE_DIR}/{kind}_day_37.csv") if day == 37 else _raw(kind, rnd, day)
_cache_default = load.CACHE
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
FLIM = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
A = features.A_SLOW


def use_cache(day):
    load.CACHE = CACHE if day == 37 else _cache_default


def crop_score(day, syms):
    k = sum(features.per_tick(features.prints(day, s)[0]) for s in syms).shift(1).fillna(0.0)
    var = (k ** 2).ewm(alpha=features.A_VAR, adjust=False).mean().shift(1)
    var.iloc[:1] = np.nan
    sd = np.sqrt(var.bfill().clip(lower=1.0))
    return (k.ewm(alpha=A, adjust=False).mean() / (sd * np.sqrt(A / (2 - A)))).clip(-3, 3).values


VARIANTS = [("on time", {}), ("1 tick late", dict(delay=1)), ("3 ticks late", dict(delay=3)), ("5 ticks late", dict(delay=5)),
            ("20 ticks late", dict(delay=20)), ("losing every race", dict(lose_races=True)), ("flipped", dict(flip=True))]

rows = []
for day in list(range(22, 38)):
    use_cache(day)
    names = sorted(load.prices(day)["product"].unique())
    if day == 37:
        for var, kw in VARIANTS:
            kw = dict(kw); flip = kw.pop("flip", False)
            sc = -fs.data(37, "VEGGIE_BASKET")["score"] if flip else None
            pnl, lots = fs.run(37, 2.0, score=sc, **kw)
            rows.append(dict(day=day, product="VEGGIE_BASKET", crop="BASKET", arm="own", variant=var, pnl=round(pnl, 1), lots=lots))
    for crop in FLIM:
        syms = [s for s in names if FUT.match(s) and s.startswith(crop)]
        pooled = crop_score(day, syms)
        for s in syms:
            fs.LIMIT[s] = FLIM[crop]
            own = fs.data(day, s)["score"]
            for arm, sc in (("own", own), ("crop", pooled)):
                for var, kw in VARIANTS:
                    kw = dict(kw); flip = kw.pop("flip", False)
                    pnl, lots = fs.run(day, 2.0, prod=s, score=-sc if flip else sc, **kw)
                    rows.append(dict(day=day, product=s, crop=crop, arm=arm, variant=var, pnl=round(pnl, 1), lots=lots))
    fs._cache.clear()
R = pd.DataFrame(rows)
R.to_csv(OUT, index=False)
R["sample"] = np.where(R.day == 37, "Day 37", np.where(R.day <= 29, "bot 22-29", "bot 30-36"))
g = R.groupby(["sample", "crop", "arm", "variant", "day"], sort=False).agg(pnl=("pnl", "sum"), lots=("lots", "sum")).reset_index()
t = g.groupby(["crop", "arm", "variant", "sample"], sort=False).agg(pnl=("pnl", "mean"), lots=("lots", "mean")).round(0)
print(t.unstack("sample").to_string())
