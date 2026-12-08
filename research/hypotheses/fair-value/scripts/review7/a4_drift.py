"""A4: Day 38 drift check from the frozen fit (temperature-drift-fit.csv): corr of a+bS+cS^2 (S=EMA span 50 of readings)
with the 250-tick forward mid change, sampled every 50 ticks from tick 200; placebo with days 22-37 temperature paths."""
import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
from common import *
fit = pd.read_csv("/home/user/ascend-harvest/research/hypotheses/mechanism-anomalies/results/temperature-drift-fit.csv").set_index("product")

def ema(x, span=50):
    a = 2 / (span + 1); out = np.empty(len(x)); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out

def temp(path):
    o = pd.read_csv(path, sep=";"); assert len(o) == 10000
    return o.temperature.astype(float).values

W = load_book(f"{live_dir(38)}/prices_day_38.csv")
S38 = ema(temp(f"{live_dir(38)}/observations_day_38.csv"))
i = np.arange(200, 10000 - 250, 50)
print("samples", len(i), "first", i[0], "last", i[-1], " mean S from 200:", S38[200:].mean().round(2), " mean T", temp(f"{live_dir(38)}/observations_day_38.csv").mean().round(2))
others = {d: ema(temp(bot_file("observations", d))) for d in range(22, 37)}
others[37] = ema(temp(f"{live_dir(37)}/observations_day_37.csv"))
for prod in ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET"):
    a, b, c = fit.loc[prod, ["a", "b", "c"]]
    m = W["mid"][prod].values
    y = m[i + 250] - m[i]
    real = np.corrcoef(a + b * S38[i] + c * S38[i] ** 2, y)[0, 1]
    pl = np.array([np.corrcoef(a + b * S[i] + c * S[i] ** 2, y)[0, 1] for S in others.values()])
    print(f"{prod}: real {real:.3f}; placebo n={len(pl)} >=real {int((pl >= real).sum())}; max {pl.max():.3f}; mean {pl.mean():.3f}; days>=real {[d for d, v in zip(others, pl) if v >= real]}")
# bands for Day 38 (realised 250-tick change by S band)
bands = pd.cut(S38[i], [0, 13, 16, 19, 22, 25, 60])
for prod in ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET"):
    m = W["mid"][prod].values; y = pd.Series(m[i + 250] - m[i])
    g = y.groupby(bands, observed=True).agg(["size", "mean"]).round(2)
    s1622 = y[(S38[i] > 16) & (S38[i] <= 22)]
    print(prod, g.to_dict("index"), " 16-22:", len(s1622), round(s1622.mean(), 2))
