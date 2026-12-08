"""Which named bots trade ahead of the price, how far ahead, and across which products.

usage: oracles.py            (reads HARVEST_NPZ, writes ../results/roster.csv, horizons.csv, reach.csv)

Every fill is one that a quoting trader received in a saved official backtest of days 22-36, so the bot is the
taker. "Move" is always (mid h ticks after the fill - mid at the fill tick) x (+1 if the bot bought, -1 if it sold):
positive means the price went the bot's way. The fill price is not used, so the spread is not in these numbers.
"""
import numpy as np
import pandas as pd

from common import BOT_DAYS, CROPS, RESULTS, col, far, named_fills, near

F = named_fills()
BLOCKS = {"22-29": range(22, 30), "30-36": range(30, 37), "22-36": BOT_DAYS}
GRID = [1, 2, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300, 400, 500, 700, 1000, 1500, 2000,
        2500, 3000, 4000]


def moves(sub, target, hs):
    """{h: array of moves} for fills in `sub`; target(d, row group key) -> price series the move is measured on."""
    out = {h: [] for h in hs}
    per_day = {h: {} for h in hs}
    for (d, key), g in sub.groupby(["day", target.by]):
        m = target(d, key)
        if m is None:
            continue
        tk, s = g["tick"].values, g["bot_side"].values
        for h in hs:
            ok = tk + h <= 9999
            v = s[ok] * (m[tk[ok] + h] - m[tk[ok]])
            v = v[~np.isnan(v)]
            out[h].append(v)
            per_day[h].setdefault(d, []).append(v)
    return ({h: np.concatenate(v) if v else np.array([]) for h, v in out.items()},
            {h: {d: np.concatenate(v) for d, v in dd.items()} for h, dd in per_day.items()})


class Target:
    def __init__(self, by, fn):
        self.by, self.fn = by, fn

    def __call__(self, d, key):
        return self.fn(d, key)


OWN = Target("product", lambda d, sym: col(d, sym))
SPOT = Target("crop", lambda d, c: col(d, c) if c in CROPS else None)
NEAR = Target("crop", lambda d, c: near(d, c) if c in CROPS else None)
FAR = Target("crop", lambda d, c: far(d, c) if c in CROPS else None)
BASKET = Target("crop", lambda d, c: col(d, "VEGGIE_BASKET"))


def summarise(v):
    return dict(n=len(v), mean=round(float(np.mean(v)), 3), se=round(float(np.std(v) / np.sqrt(len(v))), 3),
                share_positive=round(float(np.mean(v > 0)), 3)) if len(v) else dict(n=0)


# 1. roster: every bot and product kind, own-product move at a few horizons
rows = []
for (bot, kind), sub in F.groupby(["counterparty", "kind"]):
    acc, per_day = moves(sub, OWN, [20, 50, 100, 200, 500, 1000, 2000, 4000])
    buys = float((sub["bot_side"] > 0).mean())
    row = dict(bot=bot, kind=kind, fills_per_day=round(len(sub) / 15, 1), buy_share=round(buys, 2))
    for h, v in acc.items():
        row[f"move_{h}"] = round(float(np.mean(v)), 2) if len(v) else np.nan
    row["se_200"] = summarise(acc[200]).get("se")
    row["days_positive_200"] = f"{sum(np.mean(v) > 0 for v in per_day[200].values())}/{len(per_day[200])}"
    rows.append(row)
pd.DataFrame(rows).sort_values(["kind", "bot"]).to_csv(f"{RESULTS}/roster.csv", index=False)

# 2. horizons: the after-trade path of the five bots that lead, by block of days
SETS = [("B29", "spot"), ("B04", "spot"), ("B16", "spot"), ("B45", "spot"), ("B45", "basket"), ("B29", "basket"),
        ("B47", "futures"), ("B71", "futures"), ("B07", "spot"), ("B66", "futures")]
rows = []
for bot, kind in SETS:
    for block, days in BLOCKS.items():
        sub = F[(F.counterparty == bot) & (F.kind == kind) & F.day.isin(days)]
        acc, per_day = moves(sub, OWN, GRID)
        for h in GRID:
            pos = sum(np.mean(v) > 0 for v in per_day[h].values())
            rows.append(dict(bot=bot, kind=kind, days=block, horizon=h, **summarise(acc[h]),
                             days_positive=f"{pos}/{len(per_day[h])}"))
pd.DataFrame(rows).to_csv(f"{RESULTS}/horizons.csv", index=False)

# 3. reach: what one fill says about the rest of the crop
rows = []
HS = [50, 100, 200, 500, 1000, 2000]
for bot, kind in [("B45", "spot"), ("B16", "spot"), ("B47", "futures")]:
    for block, days in BLOCKS.items():
        base = F[(F.counterparty == bot) & (F.kind == kind) & F.day.isin(days)]
        for crop in ["all"] + CROPS:
            sub = base if crop == "all" else base[base.crop == crop]
            for name, target in [("same crop spot", SPOT), ("same crop near futures", NEAR),
                                 ("same crop far futures", FAR), ("basket", BASKET)]:
                acc, _ = moves(sub, target, HS)
                for h in HS:
                    rows.append(dict(bot=bot, fill_in=kind, fill_crop=crop, days=block, target=name, horizon=h,
                                     **summarise(acc[h])))
pd.DataFrame(rows).to_csv(f"{RESULTS}/reach.csv", index=False)

H = pd.read_csv(f"{RESULTS}/horizons.csv")
for bot, kind in SETS[:7]:
    print(bot, kind)
    print(H[(H.bot == bot) & (H.kind == kind)].pivot(index="horizon", columns="days", values="mean").T.round(2).to_string())
