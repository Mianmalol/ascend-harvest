"""Perturb readings after tick t; the repository's forecast() at t must not change. Also compare with reviewer's direct form."""
import sys, importlib.util
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
from common import forecast_direct, frozen_lag_model
src = open("/home/user/ascend-harvest/research/hypotheses/mechanism-anomalies/scripts/live/temperature_live_checks.py").read()
start = src.index("def forecast("); end = src.index("W = pd.read_csv")
ns = {"np": np, "pd": pd}; exec(src[start:end], ns); fc = ns["forecast"]
T = pd.read_csv("/home/user/data/raw/day38/observations_day_38.csv", sep=";").temperature.astype(float).values
M = frozen_lag_model()
for c, (T0, w) in M.items():
    p = fc(T, T0, w, 10); q = forecast_direct(T, T0, w, 10)
    print(c, "max |repo - direct| for t>=60:", np.nanmax(np.abs(p[60:] - q[60:])))
    for t in (500, 5000, 9000):
        T2 = T.copy(); T2[t + 1:] += np.random.default_rng(0).normal(0, 5, len(T) - t - 1)
        print("   perturb after", t, "change at t:", abs(fc(T2, T0, w, 10)[t] - p[t]), " change at t+1:", round(abs(fc(T2, T0, w, 10)[t + 1] - p[t + 1]), 3))
