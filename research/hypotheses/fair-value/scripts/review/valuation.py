import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, pandas as pd
from load import *
from rule import run_day, scores, simulate, MARKS

base = pd.read_pickle(__import__("os").environ.get("REVIEW_SCRATCH", "/tmp/review") + "/mine_base.pkl")
mid = pd.DataFrame([run_day(d, mark="mid") for d in range(22, 37)]).set_index("day")
liq = pd.DataFrame([run_day(d, mark="liquidate") for d in range(22, 37)]).set_index("day")
tab = pd.DataFrame({"exchange_mark": base.total.round(0), "last_mid": mid.total.round(0), "liquidate_at_touch": liq.total.round(0),
                    "fut_mark": base.futures.round(0), "fut_mid": mid.futures.round(0)})
tab["mark_minus_mid"] = tab.exchange_mark - tab.last_mid
print(tab.to_string())
for k, v in (("exchange mark", base), ("last mid", mid), ("liquidate at touch", liq)):
    print(f"{k:20s} 22-29 {v.loc[22:29,'total'].mean():9.0f}  30-36 {v.loc[30:36,'total'].mean():9.0f}  days>0 {(v.total>0).sum()}/15   futures {v.loc[22:29,'futures'].mean():.0f}/{v.loc[30:36,'futures'].mean():.0f}")

# final futures positions and the mark-vs-mid gap, per day and crop
rows = []
for d in range(22, 37):
    P = prices(d); t, _ = ears(d); A, U, K = scores(d, t)
    for c in CROPS:
        for e, s in futures_of(d, c):
            if e <= d: continue
            r = simulate(P[s], U[c], FUT_LIM[c], final_px=MARKS.get((d, s)))
            lastmid = P[s]["mid_price"][-1]
            rows.append(dict(day=d, crop=c, sym=s, final_pos=r["final_pos"], gap=MARKS.get((d, s), np.nan) - lastmid,
                             has_mark=(d, s) in MARKS))
R = pd.DataFrame(rows)
print("\nfutures traded without an exchange close mark:", int((~R.has_mark).sum()), "of", len(R))
R["gap_pnl"] = R.final_pos * R.gap
print("abs final futures position per day (lots), mean:", R.groupby("day").final_pos.apply(lambda x: x.abs().sum()).mean())
print("mark-minus-mid gap per lot: mean %.1f sd %.1f, |gap| mean %.1f" % (R.gap.mean(), R.gap.std(), R.gap.abs().mean()))
print("P&L from valuing final futures at mark instead of last mid, per day:")
print(R.groupby("day").gap_pnl.sum().round(0).to_string())
print("share of final futures positions on the side the gap favours: %.2f" % (np.sign(R.final_pos) == np.sign(R.gap))[R.final_pos != 0].mean())
