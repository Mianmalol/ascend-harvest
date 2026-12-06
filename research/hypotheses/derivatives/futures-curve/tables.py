"""Summarize results/replays.csv against speed.py into the Markdown tables of the README.

    python3 research/hypotheses/derivatives/futures-curve/tables.py research/hypotheses/derivatives/futures-curve/results/replays.csv
"""
import sys

import pandas as pd

x = pd.read_csv(sys.argv[1])
base = x[x.arm == "speed"].set_index("day")
# spot, basket and near futures are identical across arms, so speed's far-futures P&L is the remainder
other = x[x.arm == "v2"].set_index("day")[["spot_crops", "basket", "futures_near"]].sum(axis=1)
base_far = base.pnl - other
arms = {"Afwd": "Forward center", "v2": "Curve center (hybrid v2)", "B": "Conversions", "hf_conv": "Curve + conversions",
        "hf_ns2": "Curve, lean 2", "hf_ns8": "Curve, lean 8"}
rows = []
for arm, label in arms.items():
    a = x[x.arm == arm].set_index("day")
    if a.empty:
        continue
    d = a.pnl - base.pnl.reindex(a.index)
    rows.append((label, f"{a.index.min()}–{a.index.max()}", len(a), d.sum(), int((d > 0).sum()), d.sum() - d.max(),
                 a.mean_cpu_us.mean()))
print("| Arm | Days | n | Gain vs speed.py | Days ahead | Gain without best day | Exchange CPU µs |")
print("|---|---|---:|---:|---:|---:|---:|")
for r in rows:
    print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:+,.0f} | {r[4]}/{r[2]} | {r[5]:+,.0f} | {r[6]:.0f} |")
print()
v2 = x[x.arm == "v2"].set_index("day")
afwd = x[x.arm == "Afwd"].set_index("day")
b = x[x.arm == "B"].set_index("day")
print("| Day | speed.py total | Far futures, speed.py | Far futures, hybrid v2 | Hybrid v2 total | Change | Forward center change | Conversions change |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for day in sorted(v2.index):
    bc = f"{b.pnl[day] - base.pnl[day]:+,.0f}" if day in b.index and day >= 31 else "no F45/F49"
    print(f"| {day} | {base.pnl[day]:,.0f} | {base_far[day]:,.0f} | {v2.futures_far[day]:,.0f} | {v2.pnl[day]:,.0f} | "
          f"{v2.pnl[day] - base.pnl[day]:+,.0f} | {afwd.pnl[day] - base.pnl[day]:+,.0f} | {bc} |")
print(f"| **Sum** | {base.pnl.sum():,.0f} | {base_far.sum():,.0f} | {v2.futures_far.sum():,.0f} | {v2.pnl.sum():,.0f} | "
      f"{(v2.pnl - base.pnl).sum():+,.0f} | {(afwd.pnl - base.pnl.reindex(afwd.index)).sum():+,.0f} | "
      f"{(b.pnl - base.pnl.reindex(b.index)).sum():+,.0f} |")
