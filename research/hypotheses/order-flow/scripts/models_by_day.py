"""Collect every model's result on every test day into results/models-by-day.csv for the models figure.

official  the exchange's bot-only backtests of days 22-36, from each study's published results
replay    the local player-day replay (days 1-3 and 19-21) under the three fill assumptions, from results/replays.csv
Options v1 fast sends options v1's orders, so its replay rows and options v1's official rows share one trader name.
Flow v2's rows come from the player-day-winners study, which built it.
"""
import csv, os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
HYP = os.path.join(HERE, "..", "..")
rows = []
fc = pd.read_csv(os.path.join(HYP, "derivatives", "futures-curve", "results", "replays.csv"))
for r in fc[fc.arm == "speed"].itertuples():
    rows.append(["speed", "official", "", int(r.day), r.pnl, "derivatives/futures-curve/results/replays.csv"])
om = pd.read_csv(os.path.join(HYP, "derivatives", "options-mm", "results", "replays.csv"))
for arm in ("hybrid_v2", "options_v1"):
    for r in om[om.arm == arm].itertuples():
        rows.append([arm, "official", "", int(r.day), r.pnl, "derivatives/options-mm/results/replays.csv"])
ob = pd.read_csv(os.path.join(HERE, "..", "results", "official-backtests.csv"))
for r in ob.itertuples():
    rows.append(["flow_v1", "official", "", int(r.day), r.flow_v1_pnl, "order-flow/results/official-backtests.csv"])
rp = pd.read_csv(os.path.join(HERE, "..", "results", "replays.csv"), keep_default_na=False)
for r in rp[rp["round"] != 3].itertuples():
    rows.append(["options_v1" if r.trader == "options_v1_fast" else r.trader, "replay", r.fills, int(r.day), r.pnl, "order-flow/results/replays.csv"])
PW = os.path.join(HYP, "player-day-winners", "results")
for r in pd.read_csv(os.path.join(PW, "flow-v2-official.csv")).itertuples():
    rows.append(["flow_v2", "official", "", int(r.day), r.flow_v2_pnl, "player-day-winners/results/flow-v2-official.csv"])
v2 = pd.read_csv(os.path.join(PW, "flow-v2-replays.csv"), keep_default_na=False)
for r in v2[(v2.trader == "flow_v2") & (v2["round"] != 3)].itertuples():
    rows.append(["flow_v2", "replay", r.fills, int(r.day), r.pnl, "player-day-winners/results/flow-v2-replays.csv"])
rows.sort(key=lambda r: (r[1], r[3], r[0], r[2]))
with open(os.path.join(HERE, "..", "results", "models-by-day.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["trader", "source", "fills", "day", "pnl", "from"])
    w.writerows(rows)
print(len(rows), "rows")
