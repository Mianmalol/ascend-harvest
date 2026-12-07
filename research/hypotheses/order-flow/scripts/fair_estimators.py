"""How good is each read of the hidden fair value? Writes results/fair-estimators.csv and results/fair-layers.csv.

The book shows two bot layers per side and names no bot. The true fair value is hidden, so:
  fair-layers.csv     how far apart the two layers' midpoints sit, how long a gap lasts, and the weight on layer 1
                      that best predicts the two-layer mean 30 to 50 ticks later (0.5 = equal weights)
  fair-estimators.csv extra error of each estimate over the two-layer mean, from paired squared errors against
                      the two-layer mean 20 to 50 ticks later (far enough that today's layer gaps have died out;
                      the common random-walk part cancels in the pair).
The two-layer mean's own error against the hidden mark cannot be read from the book: an error both layers share
leaves no trace in it. If the layers err independently it equals the layer-1 row's extra error.
"""
import csv, os
import numpy as np
import pandas as pd

from load import SPOT, book

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = {"bot days 22-36": tuple(range(22, 37)), "Round 1 player days": (1, 2, 3), "Round 2 player days": (19, 20, 21)}
FAR = (20, 30, 40, 50)


def estimates(b):
    m1 = (b.bid_price_1 + b.ask_price_1) / 2
    m2 = ((b.bid_price_2 + b.ask_price_2) / 2).where(b.bid_price_2.notna() & b.ask_price_2.notna(), m1)
    tot = b.bid_volume_1 + b.ask_volume_1
    micro = (b.bid_price_1 * b.ask_volume_1 + b.ask_price_1 * b.bid_volume_1) / tot
    ema = m1.ewm(alpha=1 / 20, adjust=False).mean()
    return {"mean of the two layers' midpoints (flow v1)": (m1 + m2) / 2, "layer-1 midpoint": m1, "layer-2 midpoint": m2,
            "layer-1 midpoint weighted by size": micro, "half 20-tick average, half layer-1 midpoint (crops in hybrid v2)": (ema + m1) / 2,
            "20-tick average of layer 1 (basket in hybrid v2)": ema}


est_rows, layer_rows = [], []
for prod in SPOT:
    for name, days in SAMPLES.items():
        extra = {}; gap_sd = []; ac1 = []; ac5 = []; num = den = 0.0; step = []
        for d in days:
            b = book(d, prod).reindex(range(10000)).ffill().bfill()
            est = estimates(b)
            ref = next(iter(est.values())).values
            m1 = est["layer-1 midpoint"].values; m2 = est["layer-2 midpoint"].values
            g = m1 - m2
            gap_sd.append(g.std()); ac1.append(np.corrcoef(g[:-1], g[1:])[0, 1]); ac5.append(np.corrcoef(g[:-5], g[5:])[0, 1])
            for label, x in est.items():
                x = x.values
                extra.setdefault(label, []).append(np.mean([np.mean((x[:-k] - ref[k:]) ** 2 - (ref[:-k] - ref[k:]) ** 2) for k in FAR]))
            for k in FAR:        # ref[t+k] - m2[t] = w (m1[t] - m2[t]) + noise
                num += np.sum((ref[k:] - m2[:-k]) * g[:-k]); den += np.sum(g[:-k] ** 2)
            step.append(np.mean((ref[50:] - ref[:-50]) ** 2) / 50)
        layer_rows.append([prod, name, round(float(np.mean(gap_sd)), 2), round(float(np.mean(ac1)), 2), round(float(np.mean(ac5)), 2),
                           round(num / den, 2), round(float(np.sqrt(np.mean(step))), 2)])
        for label, v in extra.items():
            ev = float(np.mean(v))
            est_rows.append([prod, name, label, round(ev, 3), round(float(np.sqrt(max(ev, 0.0))), 2)])
        print(prod, name, layer_rows[-1][2:], " | ".join(f"{r[2][:14]} +{r[4]}" for r in est_rows[-len(extra) + 1:]), flush=True)
out = os.path.join(HERE, "..", "results")
with open(os.path.join(out, "fair-layers.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["product", "sample", "sd_of_gap_between_layer_midpoints", "gap_autocorrelation_1_tick", "gap_autocorrelation_5_ticks",
                "best_weight_on_layer_1", "fair_move_sd_per_tick"])
    w.writerows(layer_rows)
with open(os.path.join(out, "fair-estimators.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["product", "sample", "estimate", "extra_error_variance_over_two_layer_mean", "extra_error_sd"])
    w.writerows(est_rows)
