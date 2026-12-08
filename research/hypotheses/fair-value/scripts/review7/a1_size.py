"""A1: reviewer's independent size test (Days 37+38 pooled, our takes removed)."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np
import pandas as pd
from common import *

HS = (1, 2, 3, 4, 5)


def units(d, variant="main"):
    W = load_book(f"{live_dir(d)}/prices_day_{d}.csv")
    t, t_all, m, info = tape_minus_ours(d, W)
    print(f"day {d}", info, file=sys.stderr)
    if variant == "published":
        t = t_all
    rows = []
    cols = list(W["ask_price_1"].columns)
    for crop in CROPS:
        fs = far_futures(cols, crop, d)
        avg = W["mid"][fs].mean(axis=1).values
        g = t[t.symbol.isin(fs)].copy()
        side, at, aa, bb = classify(g.symbol.values, g.tick.values, g.price.values.astype(float), W)
        g["side"], g["at"] = side, at
        n_take_ticks = 0
        for k, h in g.groupby("tick"):
            if (h.side != 0).any():
                n_take_ticks += 1
            if k + 5 > 9999:
                continue
            if not ((h.side != 0).all() and h.side.nunique() == 1 and h["at"].all()):
                continue
            s = int(h.side.iloc[0])
            lots = h.groupby("symbol").quantity.sum()
            vol = W["ask_volume_1" if s > 0 else "bid_volume_1"]
            shown = np.array([vol.at[k, sym] for sym in lots.index])
            exact = (lots.values == shown).all()
            r = dict(day=d, crop=crop, tick=k, side=s, contracts=len(lots), lots=int(lots.sum()),
                     shown=int(shown.sum()), exact=exact)
            for H in HS:
                r[f"move_{H}"] = s * (avg[k + H] - avg[k])
            rows.append(r)
        print(f"  {crop}: tick with any take {n_take_ticks}", file=sys.stderr)
    return pd.DataFrame(rows)


def ols(u, H, xcol="lots", robust=False):
    y = u[f"move_{H}"].values.astype(float)
    fe = pd.get_dummies(u.day.astype(str) + "|" + u.crop + "|" + u.contracts.astype(str)).values.astype(float)
    # within transformation: demean y and x within cells
    cell = u.day.astype(str) + "|" + u.crop + "|" + u.contracts.astype(str)
    x = u[xcol].values.astype(float)
    yd = y - pd.Series(y).groupby(cell.values).transform("mean").values
    xd = x - pd.Series(x).groupby(cell.values).transform("mean").values
    b = (xd @ yd) / (xd @ xd)
    e = yd - b * xd
    dof = len(y) - fe.shape[1] - 1
    se = np.sqrt((e @ e) / dof / (xd @ xd))
    se_hc1 = np.sqrt(np.sum(xd ** 2 * e ** 2) / (xd @ xd) ** 2 * len(y) / dof)
    return b, se, se_hc1, len(y)


if __name__ == "__main__":
    U = pd.concat([units(37), units(38)], ignore_index=True)
    U.to_csv("/tmp/review7/a1_units.csv", index=False)
    ex = U[U.exact]
    print("one-way at-best crop-ticks:", len(U), " exact-clear:", len(ex), " mean lots", ex.lots.mean().round(4))
    print(ex.groupby(["day", "crop"]).size())
    for H in HS:
        b, se, se_r, n = ols(ex, H)
        print(f"pooled h={H}: slope {b:+.4f} se {se:.4f} (HC1 {se_r:.4f}) n={n}")
    for d in (37, 38):
        for H in (1, 2):
            b, se, se_r, n = ols(ex[ex.day == d], H)
            print(f"  day {d} h={H}: {b:+.4f} ({se:.4f}) n={n}")
    for c in CROPS:
        b, se, se_r, n = ols(ex[ex.crop == c], 1)
        print(f"  crop {c} h=1: {b:+.4f} ({se:.4f}) n={n}")
    # robustness: reduced form on displayed size among all one-way at-best ticks (no selection on exact clear)
    for H in (1, 2, 3):
        b, se, se_r, n = ols(U, H, xcol="shown")
        b2, se2, _, _ = ols(U, H, xcol="lots")
        print(f"all one-way at-best ticks h={H}: on shown {b:+.4f} ({se:.4f}); on lots {b2:+.4f} ({se2:.4f}) n={n}")
    # selection check: how lots relate to shown
    print("share exact among one-way at-best:", round(U.exact.mean(), 3), " lots/shown mean", (U.lots / U.shown).mean().round(3))
