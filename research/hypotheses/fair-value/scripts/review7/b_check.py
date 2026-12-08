"""B: check spread-lag / spread-episodes tables against the note (section 24), and the episode groupings."""
import numpy as np, pandas as pd
R = "/home/user/ascend-harvest/research/hypotheses/fair-value/results/"
lag = pd.read_csv(R + "spread-lag.csv"); ep = pd.read_csv(R + "spread-episodes.csv")
D = lag[lag.day < 30]
t = D.groupby(["lag", "day"]).pnl.sum().groupby("lag").mean()
print("design per-day by lag:", t.round(0).to_dict())
g = D[D.group == "BROCCOLI futures"].groupby("lag").pnl.mean(); print("BROCCOLI futures L0, L1:", round(g[0]), round(g[1]))
for d in (37, 38):
    x = lag[lag.day == d].groupby("lag").pnl.sum(); print(f"Day {d}:", x.round(0).to_dict())
E = ep[ep.day < 30].copy(); nd = 8
E["net"] = E.pnl + E.spread
print("episodes/day", len(E) / nd, " pnl/day", E.pnl.sum() / nd, " spread/day", E.spread.sum() / nd)
s = E[E.length < 200]; print("short <200: n/day", len(s) / nd, " net/day", round(s.net.sum() / nd))
def row(lab, sel):
    x = E[sel]; print(f"{lab:40s} n/day {len(x)/nd:5.1f} pnl {x.pnl.sum()/nd:9.0f} spread {x.spread.sum()/nd:9.0f} net {x.net.sum()/nd:+9.0f}")
row("since_last <100 (>=0)", (E.since_last >= 0) & (E.since_last < 100))
row("since_last 100-200", (E.since_last >= 100) & (E.since_last < 200))
row("since_last 200-500", (E.since_last >= 200) & (E.since_last < 500))
row("since_last >=500", E.since_last >= 500)
row("first of day (since_last=-1)", E.since_last < 0)
spot = E.group.isin(["CARROT", "POTATO", "BROCCOLI", "basket"])
heard = E.heard.fillna("")
first = heard.str.extract(r"(B\d\d)")[0]
for b in ("B45", "B16", "B04", "B29", "B47"):
    row(f"spot/basket, contains {b}", spot & heard.str.contains(b))
for b in ("B45", "B16", "B04", "B29"):
    row(f"spot/basket, first-named {b}", spot & (first == b))
row("spot/basket, nobody heard", spot & (heard == ""))
fut = ~spot
row("futures conf 0.5-0.6", fut & (E.confidence.abs() >= 0.5) & (E.confidence.abs() < 0.6))
row("spot conf 0.5-0.6", spot & (E.confidence.abs() >= 0.5) & (E.confidence.abs() < 0.6))
print(E.confidence.describe())
print(E.heard.value_counts().head(12))
