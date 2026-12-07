"""Does signed futures flow (per crop, all contracts) predict the futures' own drift on bot days 22-36?

Prints one line per crop, averaging speed and horizon: mean daily correlation and on how many days it was positive.
It does not: the correlations are within +-0.03 of zero. There are no player days with futures to compare.
"""
import pandas as pd, numpy as np, re
from load import prices, trades
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
out = {}
for d in range(22, 37):
    p = prices(d); col = "product"
    p = p[p[col].str.match(FUT)].copy(); p["tick"] = p.timestamp // 100
    tr = trades(d); tr = tr[tr.symbol.str.match(FUT)].copy(); tr["tick"] = tr.timestamp // 100
    for crop in ("CARROT", "POTATO", "BROCCOLI"):
        mids = {}; flow = pd.Series(0.0, index=range(10000)); lots = 0
        for sym, b in p[p[col].str.startswith(crop)].groupby(col):
            b = b.set_index("tick").reindex(range(10000))
            mid = ((b.bid_price_1 + b.ask_price_1) / 2).ffill().bfill(); mids[sym] = mid
            t = tr[tr.symbol == sym]
            if len(t):
                bb = b.bid_price_1.reindex(t.tick).values; ba = b.ask_price_1.reindex(t.tick).values
                side = np.where(t.price.values >= ba, 1, np.where(t.price.values <= bb, -1, 0))
                flow = flow.add(pd.Series(side * t.quantity.values, index=t.tick.values).groupby(level=0).sum(), fill_value=0.0)
                lots += t.quantity.sum()
        m = pd.DataFrame(mids).mean(axis=1)
        k = flow.shift(1).fillna(0.0)
        sd = np.sqrt((k ** 2).ewm(alpha=0.002, adjust=False).mean().shift(1).bfill().clip(lower=1.0))
        for nm, a in (("fast", 0.1), ("slow", 0.03)):
            z = k.ewm(alpha=a, adjust=False).mean() / (sd * np.sqrt(a / (2 - a)))
            for h in (20, 50):
                y = m.shift(-h) - m
                ok = y.notna()
                out.setdefault((crop, nm, h), []).append((np.corrcoef(z[ok], y[ok])[0, 1], (z[ok] * y[ok]).sum() / (z[ok] ** 2).sum()))
        out.setdefault((crop, "lots", 0), []).append((lots, m.diff().std()))
for k, v in out.items():
    a = np.array(v)
    if k[1] == "lots":
        print(k[0], "futures lots/day", round(a[:, 0].mean()), "mid step sd", round(a[:, 1].mean(), 2))
    else:
        print(k, "corr mean %+.3f (days positive %d/15)  slope %+.2f" % (a[:, 0].mean(), (a[:, 0] > 0).sum(), a[:, 1].mean()))
