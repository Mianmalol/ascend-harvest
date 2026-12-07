"""How good is each estimate of fair value? Writes results/quote-noise.csv (bot days 22-36).

The two bot levels' midpoints are each fair value plus their own noise, so half their difference estimates that
noise, and their mean halves its variance. A 20-tick average of the level-1 midpoint has less noise but lags:
its error against the two-level fair is what hybrid v2 quoted around (the average alone for the basket, the mean
of the average and the midpoint for the crops).
"""
import csv, os
import numpy as np

from features import fair_book
from load import SPOT

rows = []
for prod in SPOT:
    noise, step, lag, blend, half = [], [], [], [], []
    for d in range(22, 37):
        f, b = fair_book(d, prod)
        m1 = (b.bid_price_1 + b.ask_price_1) / 2
        m2 = (b.bid_price_2 + b.ask_price_2) / 2
        noise.append(np.nanstd((m1 - m2).values) / np.sqrt(2))
        x = f.values
        step.append(np.sqrt(np.var(x[20:] - x[:-20]) / 20))
        ema = m1.ffill().ewm(alpha=1 / 20, adjust=False).mean()
        lag.append(np.nanstd((ema - f).values))
        blend.append(np.nanstd(((ema + m1) / 2 - f).values))
        half.append(np.nanmean(((b.ask_price_1 - b.bid_price_1) / 2).values))
    rows.append([prod] + [round(float(np.mean(v)), 2) for v in (noise, step, lag, blend, half)])
    print(rows[-1])
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "quote-noise.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["product", "noise_sd_of_one_level_midpoint", "fair_move_sd_per_tick", "error_sd_of_20_tick_average",
                "error_sd_of_average_midpoint_blend", "mean_half_spread"])
    w.writerows(rows)
