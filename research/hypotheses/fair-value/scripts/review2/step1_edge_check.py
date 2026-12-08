"""Step 1 follow-up: is the whole X1 / X2 difference from the author's tables the rounding of the fading sum at exactly
one half-life? Swap my closed-form tally for a recurrence (y[i] = a*y[i-1] + x[i], scipy lfilter) and compare again."""
import numpy as np
import pandas as pd
from scipy.signal import lfilter
import engine as E


def recur(ticks, sides, half_life, delay=1):
    x = np.zeros(E.T)
    for tk, s in zip(np.asarray(ticks), np.asarray(sides)):
        if tk + delay < E.T:
            x[int(tk) + delay] += s
    return lfilter([1.0], [1.0, -(0.5 ** (1 / half_life))], x)


E.tally = recur
ref_x = pd.read_csv(f"{E.RESULTS}/exits-by-day.csv").set_index("day")
ref_f = pd.read_csv(f"{E.RESULTS}/follow-per-day.csv").set_index("day")["total"]
for label, kw, ref in (("R0", {}, ref_f), ("X1", dict(exit_units=0), ref_x.iloc[:, 1]), ("X2_1", dict(exit_units=1), ref_x.iloc[:, 2]),
                       ("X2_2", dict(exit_units=2), ref_x.iloc[:, 3]), ("X2_5", dict(exit_units=5), ref_x.iloc[:, 4]),
                       ("X3", dict(exit_units=1, tiers=3), ref_x.iloc[:, 5])):
    mine = pd.Series({d: E.day_total(d, E.V0, **kw) for d in E.DAYS})
    diff = mine - ref
    print(label, "mine", round(mine.loc[22:29].mean()), round(mine.loc[30:36].mean()), "author", round(ref.loc[22:29].mean()), round(ref.loc[30:36].mean()),
          "max |per-day diff|", round(float(diff.abs().max()), 2))
