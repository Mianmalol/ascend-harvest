"""Share of Day 38 far-futures taking (at/through best) that is ours: the oi_ columns used by flow_response.py include it."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
from common import *
d = 38
W = load_book(f"{live_dir(d)}/prices_day_{d}.csv")
t, t_all, m, info = tape_minus_ours(d, W)
o = pd.read_csv(f"{live_dir(d)}/observations_day_{d}.csv", sep=";")
cols = list(W["ask_price_1"].columns)
for crop in CROPS:
    fs = far_futures(cols, crop, d)
    out = []
    for tape in (t_all, t):
        g = tape[tape.symbol.isin(fs)]
        s, _, _, _ = classify(g.symbol.values, g.tick.values, g.price.values.astype(float), W)
        out.append(int(g.quantity.values[s != 0].sum()))
    # does oi track all prints or prints without ours? correlate change in -sum oi with signed takes 2 ticks earlier
    F = -o[[f"oi_{s}" for s in fs]].sum(axis=1).values.astype(float)
    def signed(tape):
        g = tape[tape.symbol.isin(fs)]
        s, _, _, _ = classify(g.symbol.values, g.tick.values, g.price.values.astype(float), W)
        f = np.zeros(10000); np.add.at(f, g.tick.values, s * g.quantity.values); return f
    dF = np.diff(F)
    ca = np.corrcoef(dF[2:], signed(t_all)[1:-2])[0, 1]; cb = np.corrcoef(dF[2:], signed(t)[1:-2])[0, 1]
    print(f"{crop}: at/through lots published {out[0]}, ours removed {out[1]}, our share {1 - out[1] / out[0]:.3f}; corr(dOI, signed takes 2 ticks earlier): with ours {ca:.3f}, without {cb:.3f}")
