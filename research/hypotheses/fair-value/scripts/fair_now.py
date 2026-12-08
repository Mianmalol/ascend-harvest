"""What the exchange marks each product to, checked on bot days 22-36, and the one lead between crops.

usage: fair_now.py           (reads HARVEST_NPZ, writes ../results/fair-now.csv and ../results/lead-lag.csv)

fair-now.csv
  spot_settle   the future expiring today is marked at the close; its mark minus the crop's closing mid.
  far_shared    per crop-day, mean over the 7+ day futures of (close mark - closing mid): the part of the hidden level
                the closing quotes miss, shared by every far contract.
  far_own       each far contract's own (mark - mid) minus that shared part.
lead-lag.csv    mean per-day correlation of one series' last W-tick log return with another's next W-tick log return.
"""
import csv

import numpy as np
import pandas as pd

from common import CROPS, MARKS_CSV, RESULTS, col

rows = []
marks = list(csv.DictReader(open(MARKS_CSV)))
for r in marks:
    d, dte = int(r["day"]), int(r["days_to_expiry"])
    if dte == 1:
        m = col(d, r["crop"])
        rows.append(dict(check="spot_settle", day=d, crop=r["crop"], symbol=r["symbol"],
                         value=round(float(r["close_mark"]) - m[~np.isnan(m)][-1], 2)))
M = pd.DataFrame(marks).astype({"day": int, "days_to_expiry": int, "close_mark": float, "close_mid": float})
far = M[M.days_to_expiry >= 7].copy()
far["gap"] = far.close_mark - far.close_mid
for (d, c), g in far.groupby(["day", "crop"]):
    rows.append(dict(check="far_shared", day=d, crop=c, symbol="", value=round(g.gap.mean(), 2)))
    for _, r in g.iterrows():
        rows.append(dict(check="far_own", day=d, crop=c, symbol=r.symbol, value=round(r.gap - g.gap.mean(), 2)))
R = pd.DataFrame(rows)
R.to_csv(f"{RESULTS}/fair-now.csv", index=False)
print(R.groupby("check")["value"].agg(["count", "mean", "std", lambda v: v.abs().max()]).round(2))

GROUPS = {"bot days 22-29": range(22, 30), "bot days 30-36": range(30, 37), "player days 1-3": (1, 2, 3),
          "player days 19-21": (19, 20, 21), "Day 37": (37,)}
NAMES = {"CARROT": "CARROT", "POTATO": "POTATO", "BROCCOLI": "BROCCOLI", "VEGGIE_BASKET": "basket"}


def past_future(x, w):
    lx = np.log(x) * 1e4
    past, fut = np.full(len(x), np.nan), np.full(len(x), np.nan)
    past[w:] = lx[w:] - lx[:-w]
    fut[:-w] = lx[w:] - lx[:-w]
    return past, fut


rows = []
for w in (20, 50, 100, 200, 500):
    for g, days in GROUPS.items():
        for src in NAMES:
            for tgt in NAMES:
                cs = []
                for d in days:
                    try:
                        p, _ = past_future(col(d, src), w)
                        _, f = past_future(col(d, tgt), w)
                    except (KeyError, FileNotFoundError):
                        continue
                    ok = np.where(~np.isnan(p) & ~np.isnan(f))[0][::max(1, w // 4)]
                    cs.append(np.corrcoef(p[ok], f[ok])[0, 1])
                if cs:
                    rows.append(dict(window=w, days=g, source=NAMES[src], target=NAMES[tgt],
                                     corr=round(float(np.mean(cs)), 3), days_positive=f"{sum(c > 0 for c in cs)}/{len(cs)}"))
L = pd.DataFrame(rows)
L.to_csv(f"{RESULTS}/lead-lag.csv", index=False)
print(L[(L.source == "CARROT") & (L.target != "CARROT") & L.window.isin((100, 200))].to_string(index=False))
