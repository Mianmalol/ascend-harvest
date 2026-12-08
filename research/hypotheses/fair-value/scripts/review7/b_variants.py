import numpy as np, pandas as pd, itertools
R = "/home/user/ascend-harvest/research/hypotheses/fair-value/results/"
E = pd.read_csv(R + "spread-episodes.csv"); E = E[E.day < 30].copy(); nd = 8
E["net"] = E.pnl + E.spread; E["heard"] = E.heard.fillna("")
def r(sel): x = E[sel]; return (round(len(x)/nd, 1), round(x.pnl.sum()/nd), round(x.spread.sum()/nd), round(x.net.sum()/nd))
print("target <100: (10, 7707, -3926, 3782); 100-200: (15, 9591, -5961, 3630); 200-500: (33, 32118, -14691, 17427)")
for lo_incl in (True, False):
    f = (lambda a, b: (E.since_last >= a) & (E.since_last < b)) if lo_incl else (lambda a, b: (E.since_last > a) & (E.since_last <= b))
    print("lo-incl" if lo_incl else "hi-incl", r(f(0, 100)), r(f(100, 200)), r(f(200, 500)))
print("with first-of-day as since=0:", r((E.since_last < 100)))
# subsets: maybe the time bins are only spot/basket or exclude something
spot = E.group.isin(["CARROT", "POTATO", "BROCCOLI", "basket"])
for name, base in (("spot+basket", spot), ("futures", ~spot)):
    print(name, r(base & (E.since_last >= 0) & (E.since_last < 100)), r(base & (E.since_last >= 100) & (E.since_last < 200)), r(base & (E.since_last >= 200) & (E.since_last < 500)))
print("target B45 (28, 28983, -11929, 17054); B16 (31, 20576, -12302, 8273); B04 (6, 3208, -2198, 1010); B29 (4, 1940, -1511, 429)")
for b in ("B45", "B16", "B04", "B29"):
    for sgn in ("+", "-"):
        pass
    agree = spot & E.heard.str.contains(b) & (((E.aim > 0) & E.heard.str.contains(b + r"\+")) | ((E.aim < 0) & E.heard.str.contains(b + "-")))
    only = spot & (E.heard.str.split().apply(lambda v: sorted(set(x[:3] for x in v))) .apply(lambda v: v == [b]))
    last = spot & (E.heard.str.findall(r"B\d\d").apply(lambda v: v[-1] if v else "") == b)
    print(b, "agree-sign", r(agree), " only", r(only), " last-named", r(last), " spot-ex-basket", r(E.group.isin(["CARROT","POTATO","BROCCOLI"]) & E.heard.str.contains(b)))
print("target spot conf .5-.6: (10, 5561, -3794, 1767); futures (1, 516, -746, -230)")
for lo, hi in ((0.5, 0.6), (0.5, 0.55)):
    for grpset in (["CARROT", "POTATO", "BROCCOLI"], ["CARROT", "POTATO", "BROCCOLI", "basket"]):
        c = E.confidence.abs()
        print(lo, hi, len(grpset), r(E.group.isin(grpset) & (c >= lo) & (c < hi)), r(E.group.isin(grpset) & (c > lo) & (c <= hi)))
print(E[E.group.isin(["CARROT","POTATO","BROCCOLI"])].confidence.abs().round(2).value_counts().sort_index().head(15))
