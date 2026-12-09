"""B: independent delay calculation for days 22 and 25 from the replay's fill log (positions rebuilt from fills) and
mids from the raw price file; compared with spread-lag.csv (all groups summed, options/expiring excluded as in the probe)."""
import sys, os, re
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/ascend-harvest/research/hypotheses/fair-value/scripts")
import replay_named
ENTRY = "/home/user/ascend-harvest/strategies/forward-test/harvest_listen_v1_jump.py"
lag = pd.read_csv("/home/user/ascend-harvest/research/hypotheses/fair-value/results/spread-lag.csv")
for d in (22, 25):
    f = f"/tmp/review7/fills_{d}.csv"
    if not os.path.exists(f):
        replay_named.run(ENTRY, d, (), fills_out=f)
    F = pd.read_csv(f, sep=";"); F["tick"] = F.timestamp // 100
    p = pd.read_csv(f"/home/user/data/raw/round_3/round_3/prices_round_3_day_{d}.csv", sep=";"); p["tick"] = p.timestamp // 100
    mid = ((p.pivot(index="tick", columns="product", values="bid_price_1") + p.pivot(index="tick", columns="product", values="ask_price_1")) / 2).reindex(range(10000)).ffill()
    keep = [s for s in F["product"].unique() if s in ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET") or (re.match(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$", s) and int(s.split("_F")[1]) > d)]
    q = F[F["product"].isin(keep)].pivot_table(index="tick", columns="product", values="quantity", aggfunc="sum").reindex(range(10000)).fillna(0)
    pos = q.cumsum()                                   # position after fills at tick t
    dm = mid[keep].diff().shift(-1).fillna(0)          # mid[t+1] - mid[t]
    take = F[(F.counterparty == "BOOK") & F["product"].isin(keep)]
    spread = (np.sign(take.quantity) * 0 + take.quantity * (mid.lookup(take.tick, take["product"]) if hasattr(mid, "lookup") else np.array([mid.at[k, s] for k, s in zip(take.tick, take["product"])])) - take.quantity * take.price).sum()
    out = {}
    for L in (0, 1, 5, 10, 100):
        pl = pos[keep].shift(L).fillna(0)
        out[L] = round(float((pl.values * dm.values).sum()))
    ref = lag[(lag.day == d)].groupby("lag").pnl.sum().round(0).to_dict()
    print(f"day {d}: mine", out, " spread", round(spread), "| repo", {k: ref[k] for k in (0, 1, 5, 10, 100)}, "spread", ref[-1])
