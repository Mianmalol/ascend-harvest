"""How strongly does one-way flow predict the next fair value move? Writes results/flow-strength.csv.

Per product, sample and horizon h (ticks), using only what the trader has seen by each tick:
  slope_per_sd        fair value change over the next h ticks per one standard deviation of scaled flow (the slow
                      average of signed taker lots divided by its own running size, as in flow v1), by regression
  r2_pct              share of the variance of that change the scaled flow explains, in percent
  move / hit / share  for ticks where scaled flow is between 1 and 2, and 2 or more, standard deviations one way:
                      the mean move in the flow's direction, how often the move has the flow's sign (ties dropped),
                      and how much of the time that state occurs
  slope_per_10_lots   change per 10 net lots taken over the previous 20 ticks (raw lots, no scaling)
"""
import csv, os
import numpy as np

from features import fair_book, frame, per_tick, prints
from load import SPOT

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = {"bot days 22-36": tuple(range(22, 37)), "Round 1 player days": (1, 2, 3), "Round 2 player days": (19, 20, 21)}
HS = (5, 10, 20, 50, 100, 200)


def slope(x, y):
    x = x - x.mean()
    return float((x * (y - y.mean())).sum() / (x * x).sum())


rows = []
for prod in SPOT:
    for name, days in SAMPLES.items():
        Z = []; L = []; F = []; half = []
        for d in days:
            X, _ = frame(d, prod)
            t, f, b = prints(d, prod)
            lots = per_tick(t).shift(1).fillna(0.0).rolling(20, min_periods=1).sum()
            Z.append(X.slow.values); L.append(lots.values); F.append(f.values)
            half.append(float(((b.ask_price_1 - b.bid_price_1) / 2).mean()))
        for h in HS:
            z = np.concatenate([a[200:-h] for a in Z]); lots = np.concatenate([a[200:-h] for a in L])
            y = np.concatenate([a[200 + h:] - a[200:-h] for a in F])
            row = [prod, name, h, round(slope(z, y), 3), round(100 * np.corrcoef(z, y)[0, 1] ** 2, 2)]
            for lo, hi in ((1, 2), (2, 99)):
                m = (np.abs(z) >= lo) & (np.abs(z) < hi)
                s = np.sign(z[m]) * y[m]
                nz = s != 0
                row += [round(float(s.mean()), 2), round(float((s[nz] > 0).mean()), 3), round(float(m.mean()), 3)]
            row += [round(10 * slope(lots, y), 3), round(float(np.mean(half)), 2)]
            rows.append(row)
        print(prod, name, [(r[2], r[3], r[4], r[5], r[6], r[8], r[9], r[11]) for r in rows[-len(HS):] if r[2] in (10, 50, 200)], flush=True)
with open(os.path.join(HERE, "..", "results", "flow-strength.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["product", "sample", "horizon_ticks", "slope_per_sd", "r2_pct", "move_flow_1_to_2_sd", "hit_rate_1_to_2_sd", "share_of_time_1_to_2_sd",
                "move_flow_2_sd_plus", "hit_rate_2_sd_plus", "share_of_time_2_sd_plus", "slope_per_10_lots_last_20_ticks", "mean_half_spread"])
    w.writerows(rows)
