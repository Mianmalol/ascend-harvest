"""Does scaled order flow predict where the fair goes, with coefficients fitted on bot days 22-29 only?

Writes results/flow-signal.csv: per product and sample, the correlation of the next-50-tick change of the fair
with (a) the slow scaled flow alone and (b) the trader's whole drift forecast, plus the slope a fit on that
sample alone would give (to show how far the bot-day coefficient is from each sample's own).
"""
import csv, os, sys
import numpy as np
import pandas as pd

from features import SAMPLES, frame
from load import SPOT

H = 50
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "flow-signal.csv")
rows = []
for prod in SPOT:
    data = {}
    for name, days in SAMPLES.items():
        xs, ys = zip(*(frame(d, prod) for d in days))
        X, Y = pd.concat(xs), pd.concat(ys)
        ok = Y[H].notna().values
        data[name] = (X[ok], Y[H][ok].values)
    Xf, yf = data["bot days 22-29 (fit)"]
    cols = ["slow", "df1", "df2", "imb1", "imb2"]
    beta_flow = float((Xf.slow * yf).sum() / (Xf.slow ** 2).sum())
    resid = yf - beta_flow * Xf.slow.values
    beta_book = np.linalg.lstsq(Xf[cols[1:]].values, resid, rcond=None)[0]
    for name, (X, y) in data.items():
        own = float((X.slow * y).sum() / (X.slow ** 2).sum())
        pred = beta_flow * X.slow.values + X[cols[1:]].values @ beta_book
        rows.append([prod, name, len(y), round(float(X.flow_sd.mean()), 2), round(float(np.corrcoef(X.slow, y)[0, 1]), 4),
                     round(float(np.corrcoef(pred, y)[0, 1]), 4), round(beta_flow, 3), round(own, 3)] + [round(float(b), 3) for b in beta_book])
        print(rows[-1], flush=True)
with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["product", "sample", "ticks", "flow_sd_per_tick", "corr_flow_alone", "corr_full_forecast", "flow_slope_fit_22_29",
                "flow_slope_this_sample", "df1", "df2", "imb1", "imb2"])
    w.writerows(rows)
