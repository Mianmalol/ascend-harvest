"""A1 robustness: 2SLS of signed move on lots, instrumented by displayed size, all one-way at-best crop-ticks."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
U = pd.read_csv("/tmp/review7/a1_units.csv")
print("lots>shown:", (U.lots > U.shown).sum(), " lots<shown:", (U.lots < U.shown).sum(), " equal:", (U.lots == U.shown).sum())
cell = (U.day.astype(str) + U.crop + U.contracts.astype(str)).values
dm = lambda v: v - pd.Series(v).groupby(cell).transform("mean").values
z = dm(U.shown.values.astype(float)); x = dm(U.lots.values.astype(float))
fs = (z @ x) / (z @ z)
print("first stage lots on shown:", round(fs, 3))
ncell = len(set(cell))
for H in (1, 2, 3, 4, 5):
    y = dm(U[f"move_{H}"].values.astype(float))
    b = (z @ y) / (z @ x)
    e = y - b * x
    dof = len(y) - ncell - 1
    se = np.sqrt((e @ e) / dof * (z @ z) / (z @ x) ** 2)
    # cluster by day-crop-tick blocks of 50 ticks to allow overlap
    blk = (U.day.astype(str) + U.crop + (U.tick // 50).astype(str)).values
    sc = pd.Series(z * e).groupby(blk).sum().values
    se_cl = np.sqrt((sc @ sc)) / abs(z @ x)
    print(f"h={H}: 2SLS {b:+.4f} se {se:.4f} (clustered 50-tick blocks {se_cl:.4f}); n={len(y)}")
# exact-clear sample with clustered SE
E = U[U.lots == U.shown]
cellE = (E.day.astype(str) + E.crop + E.contracts.astype(str)).values
dmE = lambda v: v - pd.Series(v).groupby(cellE).transform("mean").values
xE = dmE(E.lots.values.astype(float))
for H in (1, 2, 3, 4, 5):
    y = dmE(E[f"move_{H}"].values.astype(float)); b = (xE @ y) / (xE @ xE); e = y - b * xE
    blk = (E.day.astype(str) + E.crop + (E.tick // 50).astype(str)).values
    sc = pd.Series(xE * e).groupby(blk).sum().values
    print(f"exact h={H}: {b:+.4f} clustered se {np.sqrt(sc @ sc) / (xE @ xE):.4f}")
