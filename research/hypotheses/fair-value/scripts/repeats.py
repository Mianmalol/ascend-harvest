"""Section 16a: how often does one name take the same one-lot quote back to back, and what do those fills cost us?

usage: repeats.py            (reads HARVEST_NPZ, HARVEST_FILLS; writes ../results/repeats-bot-days.csv, repeats-day37.csv)

A fill is a REPEAT if the previous fill on the same product and side came from the same name at most 20 ticks earlier.
Result of a fill = what one lot on our side is worth 100 ticks later: our side x (mid 100 ticks on - fill price).
Bot days: the single saved run per day that follow.py uses. Day 37: our real fills, per lot and per fill.
"""
import numpy as np
import pandas as pd

import follow
from common import D, RESULTS, col, kind_of

W, H = 20, 100
GROUP = {"B45": "B45", "B16": "B16", "B04": "B04", "B29": "B29", "B47": "B47"}


def tag(t, d):
    """t: tick, product, side (+1 = the name bought from us), counterparty, price, lots."""
    t = t.sort_values(["product", "side", "tick"]).reset_index(drop=True)
    same = (t["product"] == t["product"].shift()) & (t["side"] == t["side"].shift())
    gap = t["tick"] - t["tick"].shift()
    t["repeat"] = same & (t["counterparty"] == t["counterparty"].shift()) & (gap <= W)
    t["after_anyone"] = same & (gap <= W)
    res = np.full(len(t), np.nan)
    for sym, g in t.groupby("product"):
        m = col(d, sym)
        tk = np.minimum(g["tick"].values + H, 9999)
        res[g.index] = -g["side"].values * (m[tk] - g["price"].values)
    t["result"] = res
    return t


rows = []
for d in range(22, 37):
    t, _ = follow.ears(d)
    t = t.assign(lots=t["quantity"].abs())
    t = t[t["product"].map(kind_of).isin(("spot", "basket", "futures"))]
    x = tag(t[["tick", "product", "side", "counterparty", "price", "lots"]], d)
    x["day"] = d
    rows.append(x)
B = pd.concat(rows)
B["who"] = B["counterparty"].map(GROUP).fillna("other bots")
out = []
for who, g in B.groupby("who"):
    r, f = g[g.repeat], g[~g.repeat]
    out.append(dict(who=who, fills_a_day=round(len(g) / 15, 1), repeats_a_day=round(len(r) / 15, 1), repeat_share=round(len(r) / len(g), 3),
                    result_first=round(f["result"].mean(), 2), result_repeat=round(r["result"].mean(), 2) if len(r) else np.nan,
                    one_lot_total_a_day=round(g["result"].sum() / 15), repeats_total_a_day=round(r["result"].sum() / 15)))
R = pd.DataFrame(out)
R.to_csv(f"{RESULTS}/repeats-bot-days.csv", index=False)
pd.set_option("display.width", 250)
print(R.to_string(index=False))
runs = B[B.repeat].groupby(["day", "product", "side", "counterparty"]).size()
print("longest run of repeats by one name on one quote, bot days:", int(runs.max()), "| all ear fills, one lot each, per day:", round(B["result"].sum() / 15))

my = pd.read_pickle(f"{D}/my37.pkl")
buy = my["buyer"] == "SUBMISSION"
t = pd.DataFrame(dict(tick=my["timestamp"] // 100, product=my["symbol"], side=np.where(buy, -1, 1),
                      counterparty=np.where(buy, my["seller"], my["buyer"]), price=my["price"].astype(float), lots=my["quantity"].abs()))
t = t[t.counterparty != "B02"]                      # B02 is the basket's maker: those are trades where we were the taker
x = tag(t, 37)
x["kind"] = x["product"].map(kind_of)
x["who"] = np.where(x.counterparty.isin(("Susie", "Attis", "Thomas", "Frank")), x.counterparty, np.where(x.counterparty.isin(GROUP), "look-ahead bots", "other bots"))
out = []
for (who, kind), g in x.groupby(["who", "kind"]):
    if len(g) < 20:
        continue
    r, f = g[g.repeat], g[~g.repeat]
    out.append(dict(who=who, family=kind, fills=len(g), lots=int(g.lots.sum()), repeats=len(r), repeat_share=round(len(r) / len(g), 3),
                    result_first=round(f["result"].mean(), 2), result_repeat=round(r["result"].mean(), 2) if len(r) else np.nan,
                    real_total=round((g["result"] * g["lots"]).sum()), real_total_repeats=round((r["result"] * r["lots"]).sum()),
                    one_lot_total=round(g["result"].sum()), one_lot_total_repeats=round(r["result"].sum())))
M = pd.DataFrame(out).sort_values("real_total")
M.to_csv(f"{RESULTS}/repeats-day37.csv", index=False)
print(M.to_string(index=False))
print("Day 37 totals: real", round((x.result * x.lots).sum()), "| one lot per fill", round(x.result.sum()),
      "| repeats real", round((x[x.repeat].result * x[x.repeat].lots).sum()), "| repeats one lot", round(x[x.repeat].result.sum()))
