"""Review 5 (section 22): Day 37's replay by product group, from the fill logs, for the sentence "One position decides
each figure". A description of one live day; nothing is chosen from it.

usage: day37_by_group.py LABEL=FILLS_DIR ...     (the first is the comparator)
Result of a group = cash + closing position at the closing mid, summed over its products (Day 37 has no close marks).
"""
import sys

import pandas as pd

from indep_exit import load_day, terms

NAMES = ["CARROT", "POTATO", "BROCCOLI", "basket", "CARROT futures", "POTATO futures", "BROCCOLI futures"]
d = 37
B = load_day(d)
syms = B["syms"]
mid = pd.DataFrame((B["bid_price_1"] + B["ask_price_1"]) / 2, columns=syms).ffill().iloc[-1]
rows = {}
for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    F = pd.read_csv(f"{path}/day_{d}.csv", sep=";")
    F["g"] = [terms(s, d)[0] for s in F["product"]]
    F = F[(F.g >= 0) & (F.g < 7)]
    cash = (-F.quantity * F.price).groupby(F.g).sum()
    pos = F.groupby("product").quantity.sum()
    held = (pos * mid.reindex(pos.index)).groupby([terms(s, d)[0] for s in pos.index]).sum()
    rows[label] = (cash + held).reindex(range(7)).fillna(0.0)
R = pd.DataFrame(rows)
R.index = NAMES
R.loc["total"] = R.sum()
pd.set_option("display.width", 200)
print(R.round(0).to_string())
base = R.columns[0]
print("\nminus", base)
D = R.drop(columns=base).sub(R[base], axis=0)
print(D.round(0).to_string())
print("\nshare of the absolute group differences that the largest group carries:")
for c in D:
    x = D[c].drop("total").abs()
    print(f"  {c}: {x.idxmax()} {100 * x.max() / x.sum():.0f}%")
