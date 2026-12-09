"""Section 14: do the bots' futures prices follow taking, and what does the taking follow?

usage: flow_response.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR
Writes OUT_DIR/flow-response.csv (per day, crop and window: next return and next flow regressed on the last window's
return and flow together, all standardised) and OUT_DIR/burst-path.csv (price path of the crop's futures around the
first tick of a one-way burst of takes). Needs HARVEST_DATA for days 22-36.

Flow = lots taken from the makers, buys minus sells, summed over a crop's futures. For the regressions it is read from
the observations file: oi_<contract> is the makers' inventory, published two ticks late (on bot days its change equals
minus the signed prints two ticks earlier, correlation -1.00), so flow = -(change in oi), shifted back two ticks.
For bursts it is read from the tape (prints at or through a bot quote), which a trader sees one tick late.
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

LIVE_DIR, TAPE, CACHE, OUT = sys.argv[1:5]
LIVE = int(os.environ.get("HARVEST_LIVE_DAY", "37"))      # the live day read from LIVE_DIR (37 or 38)
load.DAYS[3] = (*range(22, 37), LIVE)
_raw = load.raw_path
load.raw_path = lambda kind, rnd, day: (TAPE if kind == "trades" else f"{LIVE_DIR}/{kind}_day_{LIVE}.csv") if day == LIVE else _raw(kind, rnd, day)
_default = load.CACHE
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
CROPS = ("CARROT", "POTATO", "BROCCOLI")
OFFSETS = (-200, -100, -50, -20, -10, -5, -2, -1, 0, 1, 2, 5, 10, 20, 50, 100, 200, 300, 500)
BURST, QUIET = 20, 20            # a burst starts with >= 20 lots one way in one tick, none that way in the 20 ticks before


def z(x):
    return (x - x.mean()) / x.std()


reg, path = [], []
for day in load.DAYS[3]:
    load.CACHE = CACHE if day == LIVE else _default
    o = load.obs(day)
    p = load.prices(day)
    names = sorted(p["product"].unique())
    for crop in CROPS:
        syms = [s for s in names if FUT.match(s) and s.startswith(crop) and int(FUT.match(s).group(2)) > day and f"oi_{s}" in o]
        books = [load.book(day, s).ffill().bfill() for s in syms]
        mid = np.mean([(b.bid_price_1.values + b.ask_price_1.values) / 2 for b in books], axis=0)
        ask = np.mean([b.ask_price_1.values for b in books], axis=0)
        bid = np.mean([b.bid_price_1.values for b in books], axis=0)
        F = -o[[f"oi_{s}" for s in syms]].sum(axis=1).values.astype(float)
        F = np.concatenate([F[2:], F[-2:]])
        for h in (5, 20, 100):
            i = np.arange(h, 10000 - h)
            rp, fp, rn, fn = z(mid[i] - mid[i - h]), z(F[i] - F[i - h]), z(mid[i + h] - mid[i]), z(F[i + h] - F[i])
            X = np.column_stack([rp, fp])
            a = np.linalg.lstsq(X, rn, rcond=None)[0]
            b = np.linalg.lstsq(X, fn, rcond=None)[0]
            raw = ((F[i] - F[i - h]) * (mid[i + h] - mid[i])).sum() / ((F[i] - F[i - h]) ** 2).sum()
            reg.append(dict(day=day, crop=crop, window=h, return_on_past_return=round(a[0], 4), return_on_past_flow=round(a[1], 4),
                            flow_on_past_return=round(b[0], 4), flow_on_past_flow=round(b[1], 4), points_per_lot=round(raw, 5),
                            lots_taken=int(np.abs(np.diff(F)).sum())))
        flow = sum(features.per_tick(features.prints(day, s)[0], only_touch=True).values for s in syms)
        last, ev = {1: -999, -1: -999}, []
        for i in np.where(np.abs(flow) >= BURST)[0]:
            s = int(np.sign(flow[i]))
            if i - last[s] > QUIET and 200 < i < 9490:
                ev.append(i)
            last[s] = i
        ev = np.array(ev, dtype=int)
        if len(ev):
            s = np.sign(flow[ev])
            c = np.concatenate([[0], np.cumsum(flow)])
            row = dict(day=day, crop=crop, bursts=len(ev), lots_first_tick=round(np.abs(flow[ev]).mean(), 1),
                       lots_next_5_ticks=round((s * (c[ev + 6] - c[ev + 1])).mean(), 1))
            for j in OFFSETS:
                row[f"mid_{j}"] = round((s * (mid[ev + j] - mid[ev])).sum(), 2)      # sums, so days can be pooled by burst
            for late in (1, 3):
                ent = np.where(s > 0, ask[ev + late], bid[ev + late])
                for H in (100, 300, 500):
                    row[f"follower_{late}_late_{H}"] = round((s * (mid[ev + late + H] - ent)).sum(), 2)
            ent0 = np.where(s > 0, ask[ev], bid[ev])
            for H in (100, 300, 500):
                row[f"first_taker_{H}"] = round((s * (mid[ev + H] - ent0)).sum(), 2)
            path.append(row)
pd.DataFrame(reg).to_csv(f"{OUT}/flow-response.csv", index=False)
pd.DataFrame(path).to_csv(f"{OUT}/burst-path.csv", index=False)
R = pd.DataFrame(reg)
R["sample"] = np.where(R.day == LIVE, f"Day {LIVE}", "bot days")
print(R.groupby(["window", "crop", "sample"]).mean(numeric_only=True).drop(columns="day").round(3).to_string())
print(R[R["sample"] == "bot days"].groupby(["window", "crop"])[["return_on_past_flow", "flow_on_past_return"]].agg(["min", "max", "std"]).round(3).to_string())
P = pd.DataFrame(path)
P["sample"] = np.where(P.day == LIVE, f"Day {LIVE}", "bot days")
g = P.groupby(["sample", "crop"]).sum(numeric_only=True)
print(g[[c for c in g if c.startswith(("mid_", "follower", "first"))]].div(g.bursts, axis=0).round(2).T.to_string())
print(g[["bursts"]].T.to_string())
