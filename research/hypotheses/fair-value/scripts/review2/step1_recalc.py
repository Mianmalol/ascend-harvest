"""Step 1: R0, W1, X1 and X2 (1 look-ahead) recalculated with review2/engine.py, beside the author's tables."""
import sys
import numpy as np
import pandas as pd
import engine as E

edge = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
W1 = E.lead_weights("22-29")
print("W1 weights from horizons.csv, days 22-29:", {k: round(v[0], 4) for k, v in W1.items()})
ref_f = pd.read_csv(f"{E.RESULTS}/follow-per-day.csv").set_index("day")["total"]
ref_w = pd.read_csv(f"{E.RESULTS}/weights-by-day.csv").set_index("day")
ref_x = pd.read_csv(f"{E.RESULTS}/exits-by-day.csv").set_index("day")
ref = {"R0": ref_f, "W1": ref_w.iloc[:, 1], "X1": ref_x.iloc[:, 1], "X2_1": ref_x.iloc[:, 2]}
print("author columns:", ref_w.columns[1][:20], "|", ref_x.columns[1][:20], "|", ref_x.columns[2][:30])
spec = {"R0": dict(spot_voices=E.V0), "W1": dict(spot_voices=W1),
        "X1": dict(spot_voices=E.V0, exit_units=0), "X2_1": dict(spot_voices=E.V0, exit_units=1)}
rows, bad = [], 0
for d in E.DAYS:
    row = {"day": d}
    for k, kw in spec.items():
        r = E.day_total(d, edge=edge, parts=True, **kw)
        row[k] = r["total"]; row[k + "_author"] = float(ref[k].loc[d]); row[k + "_lots"] = r["lots"]; bad += r["bad"]
    rows.append(row); print(d, {k: round(v) for k, v in row.items() if k != "day"}, flush=True)
R = pd.DataFrame(rows).set_index("day")
print("\nticks on which an exit step raised the size held:", bad)
for k in spec:
    diff = (R[k] - R[k + "_author"])
    print(f"{k}: mine 22-29 {R.loc[22:29, k].mean():.0f}  30-36 {R.loc[30:36, k].mean():.0f} | author {R.loc[22:29, k + '_author'].mean():.0f} "
          f"{R.loc[30:36, k + '_author'].mean():.0f} | lots/day {R[k + '_lots'].mean():.0f} | days with |diff| > 1: "
          f"{ {int(d): round(float(v)) for d, v in diff.items() if abs(v) > 1} }")
R.round(1).to_csv(f"/tmp/review2_step1_edge{edge}.csv")
