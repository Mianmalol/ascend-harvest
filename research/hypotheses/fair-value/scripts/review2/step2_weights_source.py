"""Step 2 check: are W1's weights really days 22-29 only, and do they reproduce? Recomputes each bot's mean move at its
own stopping tick from fills_named.pkl (all saved runs, as horizons.csv) and from the one run per day the rule hears.
Also: B45's 200-tick move by fill size (the note says "we see one lot per fill"; the saved fills are larger)."""
import os
import sys

import numpy as np
import pandas as pd

import engine as E
sys.path.insert(0, os.path.join(E.HERE, ".."))
from common import col  # noqa: E402

STOP = {"B45": 200, "B16": 100, "B04": 50, "B29": 20}
named = pd.read_pickle("/home/user/data/npz/fills_named.pkl")
print("fills_named columns:", list(named.columns), "| days:", sorted(named["day"].unique())[:3], "...", sorted(named["day"].unique())[-1])
named = named.drop_duplicates(["day", "timestamp", "product", "counterparty"])
named["tick"] = named["timestamp"] // 100
side_col = "bot_side" if "bot_side" in named.columns else None


def lead(frame, who_col, side_col, days, bot, h):
    v = []
    for d in days:
        g = frame[(frame["day"] == d) & (frame[who_col] == bot) & frame["product"].isin(E.CROPS)]
        for prod, gg in g.groupby("product"):
            m = col(d, prod)
            tk = gg["tick"].values
            ok = tk + h <= 9999
            x = gg[side_col].values[ok] * (m[tk[ok] + h] - m[tk[ok]])
            v.append(x[~np.isnan(x)])
    v = np.concatenate(v)
    return v.mean(), len(v)


ears = pd.concat([E.heard(d).assign(day=d) for d in E.DAYS])
hz = pd.read_csv(f"{E.RESULTS}/horizons.csv")
for blk, days in (("22-29", range(22, 30)), ("30-36", range(30, 37))):
    a = {b: lead(named, "counterparty", side_col, days, b, h) for b, h in STOP.items()} if side_col else None
    e = {b: lead(ears, "who", "side", days, b, h) for b, h in STOP.items()}
    for b, h in STOP.items():
        ref = hz[(hz.days == blk) & (hz.kind == "spot") & (hz.bot == b) & (hz.horizon == h)].iloc[0]
        print(blk, b, f"h={h}", "horizons.csv mean %.3f n %d |" % (ref["mean"], ref["n"]),
              ("all saved runs: %.3f n %d (weight %.3f) |" % (a[b][0], a[b][1], a[b][0] / a["B45"][0])) if a else "",
              "the one run heard: %.3f n %d (weight %.3f)" % (e[b][0], e[b][1], e[b][0] / e["B45"][0]))

print("\nB45 crop fills in the run heard: 200-tick move by fill size")
rows = []
for d in E.DAYS:
    g = ears[(ears.day == d) & (ears.who == "B45") & ears["product"].isin(E.CROPS)]
    for prod, gg in g.groupby("product"):
        m = col(d, prod)
        for tk, s, q in zip(gg["tick"], gg["side"], gg["qty"]):
            if tk + 200 <= 9999:
                rows.append((d, q, s * (m[tk + 200] - m[tk])))
Q = pd.DataFrame(rows, columns=["day", "qty", "move"]).dropna()
Q["size"] = pd.cut(Q["qty"], [0, 4, 5, 8, 10, 12], labels=["1-4", "5", "6-8", "9-10", "11-12"])
Q["block"] = np.where(Q["day"] <= 29, "22-29", "30-36")
t = Q.groupby(["size", "block"], observed=True)["move"].agg(["size", "mean", "sem"]).round(2)
t["share_right"] = Q.groupby(["size", "block"], observed=True)["move"].apply(lambda v: (v > 0).mean()).round(2)
print(t.to_string())
