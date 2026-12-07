"""Event study around prints at the bots' quotes: the fair's average path, signed by the taker's direction.

Writes results/event-study.csv (one row per product, sample and offset in ticks) and
results/basket-takers.csv (run lengths and what the basket takers' direction lines up with).
"""
import csv, os
from itertools import groupby
import numpy as np
import pandas as pd

from features import fair_book, per_tick, prints
from load import SPOT

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = {"bot days 22-36": tuple(range(22, 37)), "Round 1 player days": (1, 2, 3), "Round 2 player days": (19, 20, 21)}
OFFS = [-50, -40, -30, -20, -10, -5, 0, 1, 2, 5, 10, 20, 30, 40, 50, 75, 100, 150, 200]
rows = []
takers = []
for prod in SPOT:
    for name, days in SAMPLES.items():
        acc = {o: [] for o in OFFS}
        hs = []; lots = 0; runs = []; side_all = []; y50 = []; syn50 = []; prior200 = []
        for d in days:
            t, f, b = prints(d, prod)
            q = per_tick(t, only_touch=True)
            ev = q[q != 0]
            ticks = ev.index.values; s = np.sign(ev.values)
            fv = f.values
            for o in OFFS:
                idx = ticks + o
                ok = (idx >= 0) & (idx < 10000)
                acc[o].append((fv[idx[ok]] - fv[ticks[ok]]) * s[ok])
            hs.append(((b.ask_price_1 - b.bid_price_1) / 2).reindex(ticks).values)
            lots += np.abs(ev.values).sum()
            runs += [len(list(g)) for _, g in groupby(s)]
            if prod == "VEGGIE_BASKET":
                syn = 2 * fair_book(d, "CARROT")[0] + 3 * fair_book(d, "POTATO")[0] + fair_book(d, "BROCCOLI")[0]
                ok = (ticks + 50 < 10000) & (ticks >= 200)
                side_all.append(s[ok]); y50.append(fv[ticks[ok] + 50] - fv[ticks[ok]])
                syn50.append(syn.values[ticks[ok] + 50] - syn.values[ticks[ok]])
                prior200.append((fv[ticks[ok]] - fv[ticks[ok] - 200]) * s[ok])
        n = sum(len(a) for a in acc[0])
        half = float(np.nanmean(np.concatenate(hs)))
        for o in OFFS:
            v = np.concatenate(acc[o])
            rows.append([prod, name, o, round(float(v.mean()), 3), len(v), round(half, 2)])
        if prod == "VEGGIE_BASKET":
            s = np.concatenate(side_all)
            takers.append([name, round(n / len(days)), round(lots / len(days)), round(float(np.mean(runs)), 1),
                           round(float(np.corrcoef(s, np.concatenate(y50))[0, 1]), 3), round(float(np.corrcoef(s, np.concatenate(syn50))[0, 1]), 3),
                           round(float(np.concatenate(prior200).mean()), 2)])
        print(prod, name, "events/day", round(n / len(days)), "half-spread", round(half, 2), "move at +50", [r[3] for r in rows if r[0] == prod and r[1] == name and r[2] == 50], flush=True)
with open(os.path.join(HERE, "..", "results", "event-study.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["product", "sample", "ticks_after_print", "mean_move_in_taker_direction", "events", "mean_half_spread"]); w.writerows(rows)
with open(os.path.join(HERE, "..", "results", "basket-takers.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["sample", "ticks_with_prints_per_day", "lots_per_day", "mean_run_of_same_direction", "corr_direction_next50_basket", "corr_direction_next50_components", "mean_prior_200_tick_move_in_their_direction"]); w.writerows(takers)
print(takers)
