"""A1 control: same unit selection on bot days 30-36 (no players). Exact-clear OLS and 2SLS on displayed size."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
from common import *
rows = []
for d in range(30, 37):
    W = load_book(bot_file("prices", d))
    t = pd.read_csv(bot_file("trades", d), sep=";"); t["tick"] = (t.timestamp // 100).astype(int)
    cols = list(W["ask_price_1"].columns)
    for crop in CROPS:
        fs = far_futures(cols, crop, d)
        avg = W["mid"][fs].mean(axis=1).values
        g = t[t.symbol.isin(fs)].copy()
        side, at, _, _ = classify(g.symbol.values, g.tick.values, g.price.values.astype(float), W)
        g["side"], g["at"] = side, at
        for k, h in g.groupby("tick"):
            if k + 5 > 9999 or not ((h.side != 0).all() and h.side.nunique() == 1 and h["at"].all()):
                continue
            s = int(h.side.iloc[0]); lots = h.groupby("symbol").quantity.sum()
            vol = W["ask_volume_1" if s > 0 else "bid_volume_1"]
            shown = np.array([vol.at[k, sym] for sym in lots.index])
            r = dict(day=d, crop=crop, tick=k, contracts=len(lots), lots=int(lots.sum()), shown=int(shown.sum()), exact=(lots.values == shown).all())
            for H in (1, 2, 3, 4, 5):
                r[f"move_{H}"] = s * (avg[k + H] - avg[k])
            rows.append(r)
U = pd.DataFrame(rows); U.to_csv("/tmp/review7/a1_units_botdays.csv", index=False)
print("units", len(U), "exact", U.exact.sum(), "mean lots exact", U[U.exact].lots.mean())
def est(U, H, iv):
    cell = (U.day.astype(str) + U.crop + U.contracts.astype(str)).values
    dm = lambda v: v - pd.Series(v).groupby(cell).transform("mean").values
    x = dm(U.lots.values.astype(float)); z = dm(U.shown.values.astype(float)) if iv else x
    y = dm(U[f"move_{H}"].values.astype(float)); b = (z @ y) / (z @ x); e = y - b * x
    se = np.sqrt((e @ e) / (len(y) - len(set(cell)) - 1) * (z @ z) / (z @ x) ** 2)
    return b, se
for H in (1, 2, 3, 4, 5):
    b1, s1 = est(U[U.exact], H, False); b2, s2 = est(U, H, True)
    print(f"bot days 30-36 h={H}: exact OLS {b1:+.4f} ({s1:.4f}); all-units 2SLS {b2:+.4f} ({s2:.4f})")
