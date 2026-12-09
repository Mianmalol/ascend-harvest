"""Section 14's size test, written before Day 38's files existed: does a futures take push the price by its size?

usage: size_push.py OUT.csv LIVE_DIR:DAY [LIVE_DIR:DAY ...]
Each LIVE_DIR holds prices_day_D.csv, trades_day_D.csv and my_trades_day_D.csv as downloaded.

Our own takes are removed from the tape first (as in day37_replay.py). A crop-tick counts when every print in the
crop's far futures on that tick took a bot quote one way (all buys at the best ask, or all sells at the best bid), and
each contract taken was cleared to exactly the size the bots displayed at its best price. The bots draw that size at
random each tick (4 to 37 lots), so on these ticks the lots taken are set by the bots' draw, not by the taker.
Regression, pooled over the days given: the crop's futures average mid from tick t to t+h, signed by the take's
direction, on the lots taken, with one intercept per number of contracts taken and per day and crop; h = 1 to 5.
A per-lot push predicts about +0.015 a lot; "they know which dips pass" and "the bots answer who, not how much" both
predict zero. Writes one row per horizon (pooled) and per horizon and crop.
"""
import re
import sys

import numpy as np
import pandas as pd

FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
CROPS = ("CARROT", "POTATO", "BROCCOLI")
HS = (1, 2, 3, 4, 5)


def tape_without_our_takes(data, d, p):
    t = pd.read_csv(f"{data}/trades_day_{d}.csv", sep=";")
    o = pd.read_csv(f"{data}/my_trades_day_{d}.csv", sep=";")
    o = o.merge(p[["timestamp", "product", "bid_price_1", "ask_price_1"]], left_on=["timestamp", "symbol"],
                right_on=["timestamp", "product"], how="left")
    we_buy = o.buyer == "SUBMISSION"
    took = (we_buy & (o.price >= o.ask_price_1)) | (~we_buy & (o.price <= o.bid_price_1))
    drop = o[took].groupby(["timestamp", "symbol", "price", "quantity"]).size().to_dict()
    keep = []
    for k in zip(t.timestamp, t.symbol, t.price.astype(float), t.quantity):
        if drop.get(k, 0) > 0:
            drop[k] -= 1
            keep.append(False)
        else:
            keep.append(True)
    return t[keep]


def units(data, d):
    p = pd.read_csv(f"{data}/prices_day_{d}.csv", sep=";")
    t = tape_without_our_takes(data, d, p)
    p["tick"] = p.timestamp // 100
    t["tick"] = t.timestamp // 100
    rows = []
    for crop in CROPS:
        syms = sorted(s for s in p["product"].unique() if FUT.match(s) and s.startswith(crop) and int(FUT.match(s).group(2)) > d)
        q = p[p["product"].isin(syms)]
        wide = {c: q.pivot(index="tick", columns="product", values=c).reindex(range(10000)).ffill().bfill()
                for c in ("bid_price_1", "ask_price_1", "bid_volume_1", "ask_volume_1")}
        mid = ((wide["bid_price_1"] + wide["ask_price_1"]) / 2).mean(axis=1).values
        g = t[t.symbol.isin(syms)].copy()
        i = g.tick.values
        ask = np.array([wide["ask_price_1"].at[k, s] for k, s in zip(i, g.symbol)])
        bid = np.array([wide["bid_price_1"].at[k, s] for k, s in zip(i, g.symbol)])
        g["side"] = np.where(g.price.values >= ask, 1, np.where(g.price.values <= bid, -1, 0))
        g["at_best"] = np.where(g.side > 0, g.price.values == ask, np.where(g.side < 0, g.price.values == bid, False))
        for k, h in g.groupby("tick"):
            if not (h.side != 0).all() or h.side.nunique() != 1 or not h.at_best.all() or k + max(HS) > 9999:
                continue
            s = int(h.side.iloc[0])
            lots = h.groupby("symbol").quantity.sum()
            shown = wide["ask_volume_1" if s > 0 else "bid_volume_1"].loc[k, lots.index]
            if not (lots.values == shown.values).all():
                continue
            r = dict(day=d, crop=crop, tick=k, side=s, contracts=len(lots), lots=int(lots.sum()))
            for H in HS:
                r[f"move_{H}"] = s * (mid[k + H] - mid[k])
            rows.append(r)
        n_any = g[g.side != 0].tick.nunique()
        print(f"day {d} {crop}: {n_any} ticks with takes, {sum(1 for r in rows if r['crop'] == crop and r['day'] == d)} clear exactly", file=sys.stderr)
    return rows


def fit(u, H):
    """Slope on lots with one intercept per (day, crop, contracts); OLS standard error."""
    y = u[f"move_{H}"].values
    cells = pd.get_dummies(u.day.astype(str) + u.crop + u.contracts.astype(str)).values.astype(float)
    X = np.column_stack([u.lots.values.astype(float), cells])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    dof = len(y) - np.linalg.matrix_rank(X)
    cov = np.linalg.pinv(X.T @ X) * (e @ e) / dof
    return b[0], np.sqrt(cov[0, 0]), len(y)


if __name__ == "__main__":
    out, jobs = sys.argv[1], [a.rsplit(":", 1) for a in sys.argv[2:]]
    u = pd.DataFrame([r for data, d in jobs for r in units(data, int(d))])
    res = []
    for H in HS:
        b, se, n = fit(u, H)
        res.append(dict(sample="pooled", crop="all", ticks=H, per_lot=b, se=se, n=n, mean_lots=u.lots.mean()))
        for c, g in u.groupby("crop"):
            b, se, n = fit(g, H)
            res.append(dict(sample="pooled", crop=c, ticks=H, per_lot=b, se=se, n=n, mean_lots=g.lots.mean()))
        for d, g in u.groupby("day"):
            b, se, n = fit(g, H)
            res.append(dict(sample=f"day {d}", crop="all", ticks=H, per_lot=b, se=se, n=n, mean_lots=g.lots.mean()))
    r = pd.DataFrame(res).round(4)
    r.to_csv(out, index=False)
    print(r.to_string())
