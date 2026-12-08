"""Section 11a: is the lead of B45 and B29 reliable or noise?

usage: reliability.py        (reads HARVEST_NPZ; writes ../results/reliability-by-day.csv, reliability-summary.csv,
                              reliability-stability.csv, reliability-day37.csv)

Move = (mid h ticks after the fill - mid at the fill) x (+1 if the bot bought). Fills pooled over the saved official
runs of days 22-36. Null: bot names shuffled among all named fills of the same day and product.
"""
import numpy as np
import pandas as pd

from common import BOT_DAYS, CROPS, D, RESULTS, col, crop_of, kind_of, named_fills

rng = np.random.default_rng(11)
F = named_fills()
F = F[F.kind.isin(("spot", "basket"))].reset_index(drop=True)
HS = (20, 100, 200)
for h in HS:
    F[f"m{h}"] = np.nan
F["half"] = np.nan
for (d, sym), g in F.groupby(["day", "product"]):
    m, tk, s = col(d, sym), g["tick"].values, g["bot_side"].values
    F.loc[g.index, "half"] = (col(d, sym, "a1")[tk] - col(d, sym, "b1")[tk]) / 2
    for h in HS:
        v = np.full(len(g), np.nan)
        ok = tk + h <= 9999
        v[ok] = s[ok] * (m[tk[ok] + h] - m[tk[ok]])
        F.loc[g.index, f"m{h}"] = v
CASES = [("B45", "spot", 200), ("B45", "basket", 200), ("B29", "spot", 20), ("B29", "basket", 20),
         ("B45", "spot", 100), ("B45", "basket", 100), ("B29", "spot", 100), ("B29", "basket", 100)]


def stat(v):
    v = v[~np.isnan(v)]
    n = len(v)
    if n == 0:
        return dict(n=0)
    se = v.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    return dict(n=n, mean=round(v.mean(), 3), lo95=round(v.mean() - 1.96 * se, 3), hi95=round(v.mean() + 1.96 * se, 3),
                sd=round(v.std(ddof=1), 2) if n > 1 else np.nan, share_its_way=round(float((v > 0).mean()), 3),
                share_against=round(float((v < 0).mean()), 3))


by_day, summary = [], []
for bot, kind, h in CASES:
    sub = F[(F.counterparty == bot) & (F.kind == kind)]
    daily = {}
    for d in BOT_DAYS:
        v = sub[sub.day == d][f"m{h}"].values
        st = stat(v)
        by_day.append(dict(bot=bot, family=kind, horizon=h, day=d, **st))
        daily[d] = st.get("mean", np.nan)
    # shuffled-name null: same number of fills drawn at random from all named fills of that day and product
    pool = F[F.kind == kind]
    groups = [(g[f"m{h}"].values, int((g.counterparty == bot).sum())) for _, g in pool.groupby(["day", "product"])]
    null = np.empty(2000)
    for i in range(2000):
        tot, cnt = 0.0, 0
        for vals, k in groups:
            if k:
                pick = rng.choice(vals, size=k, replace=False)
                pick = pick[~np.isnan(pick)]
                tot += pick.sum(); cnt += len(pick)
        null[i] = tot / cnt
    real = np.nanmean(sub[f"m{h}"].values)
    row = dict(bot=bot, family=kind, horizon=h, fills=len(sub), mean=round(real, 3), per_fill_sd=round(np.nanstd(sub[f"m{h}"].values), 2),
               half_spread=round(sub["half"].mean(), 2), share_its_way=round(float((sub[f"m{h}"] > 0).mean()), 3),
               null_mean=round(null.mean(), 3), null_max=round(null.max(), 3), null_sd=round(null.std(), 3),
               z_vs_null=round((real - null.mean()) / null.std(), 1), days_positive=f"{sum(v > 0 for v in daily.values())}/15")
    for blk, days in (("22_29", range(22, 30)), ("30_36", range(30, 37))):
        x = np.array([daily[d] for d in days])
        row[f"mean_{blk}"] = round(x.mean(), 3)
        row[f"day_t_{blk}"] = round(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))), 1)
    row["fills_for_z3"] = int(np.ceil((3 * row["per_fill_sd"] / real) ** 2)) if real > 0 else None
    summary.append(row)
pd.DataFrame(by_day).to_csv(f"{RESULTS}/reliability-by-day.csv", index=False)
S = pd.DataFrame(summary)
S.to_csv(f"{RESULTS}/reliability-summary.csv", index=False)
pd.set_option("display.width", 250)
print(S.to_string(index=False))

# stability: by crop, by third of the day, by saved run
rows = []
for bot, kind, h in CASES[:4]:
    sub = F[(F.counterparty == bot) & (F.kind == kind)].copy()
    sub["third"] = pd.cut(sub["tick"], [-1, 3333, 6666, 10000], labels=["first third", "middle third", "last third"])
    sub["arm"] = sub["run"].str.split("/").str[:2].str.join("/")
    for label, key in (("product", "product"), ("time of day", "third"), ("saved run", "arm")):
        for k, g in sub.groupby(key, observed=True):
            st = stat(g[f"m{h}"].values)
            if st["n"] >= 20:
                rows.append(dict(bot=bot, family=kind, horizon=h, split=label, value=k, **st))
T = pd.DataFrame(rows)
T.to_csv(f"{RESULTS}/reliability-stability.csv", index=False)
print(T[["bot", "family", "horizon", "split", "value", "n", "mean", "lo95", "hi95", "share_its_way"]].to_string(index=False))

# Day 37, test only
my = pd.read_pickle(f"{D}/my37.pkl")
buy = my["buyer"] == "SUBMISSION"
my = my.assign(cp=np.where(buy, my["seller"], my["buyer"]), side=np.where(buy, -1, 1), tick=my["timestamp"] // 100,
               kind=my["symbol"].map(kind_of), crop=my["symbol"].map(crop_of))
my = my[my.kind.isin(("spot", "basket"))].copy()
for h in HS:
    my[f"m{h}"] = [s * (col(37, sym)[t + h] - col(37, sym)[t]) if t + h <= 9999 else np.nan
                   for sym, t, s in zip(my["symbol"], my["tick"], my["side"])]
BIG = ["B07", "B13", "B21", "B38"]
rows = []
for label, names in (("B45", ["B45"]), ("B29", ["B29"]), ("B16", ["B16"]), ("B04", ["B04"]), ("big takers", BIG)):
    for kind in ("spot", "basket"):
        sub = my[my.cp.isin(names) & (my.kind == kind)]
        ref = my[my.cp.isin(BIG) & (my.kind == kind)]
        for h in HS:
            st = stat(sub[f"m{h}"].values)
            if st["n"] == 0:
                continue
            r, v = ref[f"m{h}"].dropna().values, sub[f"m{h}"].dropna().values
            if label != "big takers" and len(v) > 1 and len(r) > 1:
                diff = v.mean() - r.mean()
                se = np.sqrt(v.var(ddof=1) / len(v) + r.var(ddof=1) / len(r))
                st.update(diff_vs_big_takers=round(diff, 2), diff_se=round(se, 2), diff_t=round(diff / se, 1))
            rows.append(dict(name=label, family=kind, horizon=h, **st))
D37 = pd.DataFrame(rows)
D37.to_csv(f"{RESULTS}/reliability-day37.csv", index=False)
print(D37.drop(columns=["sd", "share_against"]).to_string(index=False))
