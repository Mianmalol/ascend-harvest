"""Section 14a: could the players' Day 37 leads be luck? Checks fixed in the note before the run. Description of one day.

usage: luck37.py             (reads HARVEST_NPZ; writes ../results/luck37.csv)

For every name and product family with at least 30 scored fills on Day 37 (crops, basket: 100 ticks on the product
traded; futures: 500 ticks; options: 500 ticks on the crop's far futures), x = the move the name's way in half-spreads.
  interval   95% bootstrap over clusters (a cluster = that name's fills in the family less than one horizon apart,
             whose outcome windows overlap and so count once)
  null A     "the price just wandered": every cluster gets a random direction
  null B     "anyone who hit our quotes would look the same": names shuffled among all named fills of the same product
  null C     "right direction for the day, not right timing": the name's whole fill series moved to another time of day
  halves     the same mean in ticks 0-4,999 and 5,000-9,999
"""
import numpy as np
import pandas as pd

import scorecard
from common import CROPS, D, RESULTS, col, crop_of, far, futs, kind_of

DRAWS, MIN_FILLS = 5000, 30
rng = np.random.default_rng(37)
my = pd.read_pickle(f"{D}/my37.pkl")
buy = my["buyer"] == "SUBMISSION"
my = pd.DataFrame(dict(tick=my["timestamp"] // 100, product=my["symbol"], side=np.where(buy, -1, 1),
                       counterparty=np.where(buy, my["seller"], my["buyer"])))
my["kind"] = my["product"].map(kind_of)
S = scorecard.scored(37, my).dropna(subset=["x"]).reset_index(drop=True)     # option sides become crop sides in here
S["fam"] = S["kind"].replace({"spot": "crops"})
S["h"] = S["family"].map(scorecard.H)


def forward(sym, fam):
    """Forward move in half-spreads from every tick, for moving a fill to another time of day (null C)."""
    h = scorecard.H["spot" if fam in ("crops", "basket") else fam]
    if fam == "options":
        c = crop_of(sym)
        fs = [f for e, f in futs(37, c) if e + 1 - 37 >= 7]
        m, half = far(37, c), np.nanmean([(col(37, f, "a1") - col(37, f, "b1")) / 2 for f in fs], axis=0)
    else:
        m, half = col(37, sym), (col(37, sym, "a1") - col(37, sym, "b1")) / 2
    return (m[h:] - m[:-h]) / half[:-h]


FWD = {}
rows = []
for (name, fam), g in S.groupby(["counterparty", "fam"]):
    if len(g) < MIN_FILLS:
        continue
    g = g.sort_values("tick")
    h, x, tk = int(g["h"].iloc[0]), g["x"].values, g["tick"].values
    cl = np.concatenate([[0], np.cumsum(np.diff(tk) >= h)])
    cs, cn = np.bincount(cl, weights=x), np.bincount(cl)
    obs, k = x.mean(), len(cs)
    idx = rng.integers(0, k, size=(DRAWS, k))
    boot = cs[idx].sum(axis=1) / cn[idx].sum(axis=1)
    nullA = (rng.choice([-1.0, 1.0], size=(DRAWS, k)) * cs).sum(axis=1) / len(x)
    pool = S[(S.fam == fam) & S["product"].isin(g["product"].unique())]
    px, pp, mine = pool["x"].values, pool["product"].values, (pool["counterparty"] == name).values
    nullB = np.empty(DRAWS)
    groups = [np.where(pp == p)[0] for p in np.unique(pp)]
    take = [int(mine[i].sum()) for i in groups]
    for j in range(DRAWS):
        tot = 0.0
        for i, n in zip(groups, take):
            if n:
                tot += px[rng.choice(i, size=n, replace=False)].sum()
        nullB[j] = tot / mine.sum()
    L = 10000 - h
    for p in g["product"].unique():
        FWD.setdefault((p, fam), forward(p, fam))
    cside = g["side"].values                                   # crop side for options, own side otherwise
    offs = rng.integers(h, L - h, size=DRAWS)
    prods = g["product"].values
    nullC = np.empty(DRAWS)
    for j, o in enumerate(offs):
        v = np.array([cside[i] * FWD[(prods[i], fam)][(tk[i] + o) % L] for i in range(len(tk))])
        nullC[j] = np.nanmean(v)
    first, second = x[tk < 5000], x[tk >= 5000]
    zc = cs.sum() / np.sqrt((cs ** 2).sum())
    rows.append(dict(name=name, family=fam, fills=len(x), clusters=k, mean_x=round(obs, 2),
                     lo95=round(np.percentile(boot, 2.5), 2), hi95=round(np.percentile(boot, 97.5), 2),
                     z_clusters=round(zc, 2), p_wandered=(nullA >= obs).mean(), p_any_taker=(nullB >= obs).mean(),
                     p_timing=(nullC >= obs).mean(), null_any_taker_mean=round(nullB.mean(), 2), null_timing_mean=round(nullC.mean(), 2),
                     first_half=round(first.mean(), 2) if len(first) else np.nan, fills_first=len(first),
                     second_half=round(second.mean(), 2) if len(second) else np.nan, fills_second=len(second),
                     fills_for_3_se=round(len(x) * (3 / zc) ** 2) if zc > 0 else np.nan))
R = pd.DataFrame(rows)
looks = len(R)
for c in ("p_wandered", "p_any_taker", "p_timing"):
    R[c + "_x_looks"] = (R[c] * looks).clip(upper=1).round(3)
R["passes"] = (R[["p_wandered_x_looks", "p_any_taker_x_looks", "p_timing_x_looks"]].max(axis=1) < 0.01) & (R.first_half > 0) & (R.second_half > 0)
R = R.sort_values("z_clusters", ascending=False)
R.to_csv(f"{RESULTS}/luck37.csv", index=False)
pd.set_option("display.width", 300)
print("name-families looked at:", looks)
print(R[["name", "family", "fills", "clusters", "mean_x", "lo95", "hi95", "z_clusters", "p_wandered", "p_any_taker", "p_timing",
         "null_any_taker_mean", "first_half", "second_half", "fills_for_3_se", "passes"]].to_string(index=False))
