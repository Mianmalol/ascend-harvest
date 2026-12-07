import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, pandas as pd
from load import *
from rule import run_day

DAYS = list(range(22, 37))
E = {d: ears(d)[0] for d in DAYS}
E = {d: t[t.counterparty.isin(["B45", "B47"])].copy() for d, t in E.items()}   # only these names are read by rule v0

def summarize(name, R):
    R = R.groupby("day").total.mean()
    print(f"{name:52s} 22-29 {R.loc[22:29].mean():9.0f}  30-36 {R.loc[30:36].mean():9.0f}  days>0 {(R>0).sum()}/15", flush=True)
    return R

out = {}
# baseline for reference
out["rule v0"] = summarize("rule v0 (own-day ears)", pd.DataFrame([run_day(d, t=E[d]) for d in DAYS]))

# 1. ears from every other day applied to this day's prices (14 x 15 runs)
rows = []
for d in DAYS:
    for o in DAYS:
        if o == d: continue
        r = run_day(d, t=E[o]); r["ears_day"] = o; rows.append(r)
W = pd.DataFrame(rows); W.to_pickle(__import__("os").environ.get("REVIEW_SCRATCH", "/tmp/review") + "/wrongday.pkl")
out["wrong day"] = summarize("ears from each other day (mean of 14)", W)
print("   wrong-day runs: %d, share positive %.2f, mean %.0f, sd across runs %.0f, min %.0f, max %.0f" %
      (len(W), (W.total > 0).mean(), W.total.mean(), W.total.std(), W.total.min(), W.total.max()))
print("   per price day: share of 14 wrong-day ears beating the own-day ears:",
      {d: int((W[W.day == d].total > out["rule v0"].loc[d]).sum()) for d in DAYS})

# 2. circular time shift by a large random offset (same offset for every fill of the day), 10 seeds
rows = []
for seed in range(10):
    rng = np.random.default_rng(1000 + seed)
    for d in DAYS:
        t = E[d].copy(); off = int(rng.integers(1000, 9001)); t["tick"] = (t["tick"] + off) % N
        r = run_day(d, t=t); r["seed"] = seed; rows.append(r)
S = pd.DataFrame(rows)
out["shift"] = summarize("times shifted by random 1,000-9,000 ticks, wrapped", S)
print("   per-seed 15-day means:", S.groupby("seed").total.mean().round(0).tolist())

# 3. sides shuffled within day x bot x crop (times kept), 10 seeds
rows = []
for seed in range(10):
    rng = np.random.default_rng(2000 + seed)
    for d in DAYS:
        t = E[d].copy()
        t["crop"] = t["product"].str.extract(r"^(CARROT|POTATO|BROCCOLI|VEGGIE_BASKET)")[0]
        for _, idx in t.groupby(["counterparty", "crop"]).groups.items():
            t.loc[idx, "bot_side"] = rng.permutation(t.loc[idx, "bot_side"].values)
        r = run_day(d, t=t); r["seed"] = seed; rows.append(r)
H = pd.DataFrame(rows)
out["shuffle"] = summarize("sides shuffled within day/bot/crop", H)
print("   per-seed 15-day means:", H.groupby("seed").total.mean().round(0).tolist())

# 4. time reversed within the day
rows = []
for d in DAYS:
    t = E[d].copy(); t["tick"] = (N - 2) - t["tick"]; t = t[t.tick >= 0]
    rows.append(run_day(d, t=t))
out["reverse"] = summarize("fill times reversed within the day", pd.DataFrame(rows))

# 5. placebo names thinned to the same number of fills as B45 / B47 (count-matched), 10 seeds
FULL = {d: ears(d)[0] for d in DAYS}
rows = []
for seed in range(10):
    rng = np.random.default_rng(3000 + seed)
    for d in DAYS:
        f = FULL[d]
        is_fut = f["product"].str.contains(r"_F\d+$")
        n45 = (f.counterparty == "B45").sum(); n47 = (f.counterparty == "B47").sum()
        sp = f[f.counterparty.isin(["B07", "B13"]) & ~is_fut]; fu = f[f.counterparty.isin(["B66", "B67"]) & is_fut]
        sp = sp.iloc[rng.choice(len(sp), n45, replace=False)].copy(); sp["counterparty"] = "B45"
        fu = fu.iloc[rng.choice(len(fu), n47, replace=False)].copy(); fu["counterparty"] = "B47"
        r = run_day(d, t=pd.concat([sp, fu])); r["seed"] = seed; rows.append(r)
Pl = pd.DataFrame(rows)
out["placebo"] = summarize("placebo names, thinned to B45/B47's fill counts", Pl)
print("   per-seed 15-day means:", Pl.groupby("seed").total.mean().round(0).tolist(), " lots/day %.0f" % Pl.lots.mean())
pd.to_pickle(out, __import__("os").environ.get("REVIEW_SCRATCH", "/tmp/review") + "/breakit.pkl")
