"""Collect every trader's result on every test day into results/models-by-day.csv for the two all-trader figures.

source, one of
  official      the exchange's bot-only backtest: days 22-36 from each study's published results, and Day 37's
                book with the bots alone (results/day37-official.csv)
  replay        the local tape replay under the three fill assumptions ("fills"): the earlier rounds' player days
                1-3 and 19-21 (results/replays.csv and each study's replay table) and Day 37 with that day's
                players (results/day37-replays.csv)
  replay_named  the fair-value study's replay of Day 37 that feeds the trader flow v5's real fills with their
                names (the tape replay carries no names, so the listen traders hear nobody there)
  live          the counted result of the day's entry (Day 37: flow v5)

Options v1 fast sends options v1's orders, so its replay rows and options v1's official rows share one trader name.
Flow v2's rows come from the player-day-winners study, flow v5's and flow v6's from mechanism-anomalies, the two
listen traders' from fair-value. Flow v6 is the cap of 2 that its rule chose; where a day was run twice the run
without a dropped tick is taken.
"""
import csv, os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
HYP = os.path.join(HERE, "..", "..")
RES = os.path.join(HERE, "..", "results")
PW = os.path.join(HYP, "player-day-winners", "results")
MA = os.path.join(HYP, "mechanism-anomalies", "results")
FV = os.path.join(HYP, "fair-value", "results")
rows = []

# ---- official bot-only backtests, days 22-36
fc = pd.read_csv(os.path.join(HYP, "derivatives", "futures-curve", "results", "replays.csv"))
for r in fc[fc.arm == "speed"].itertuples():
    rows.append(["speed", "official", "", int(r.day), r.pnl, "derivatives/futures-curve/results/replays.csv"])
om = pd.read_csv(os.path.join(HYP, "derivatives", "options-mm", "results", "replays.csv"))
for arm in ("hybrid_v2", "options_v1"):
    for r in om[om.arm == arm].itertuples():
        rows.append([arm, "official", "", int(r.day), r.pnl, "derivatives/options-mm/results/replays.csv"])
ob = pd.read_csv(os.path.join(RES, "official-backtests.csv"))
for r in ob.itertuples():
    rows.append(["flow_v1", "official", "", int(r.day), r.flow_v1_pnl, "order-flow/results/official-backtests.csv"])
for r in pd.read_csv(os.path.join(PW, "flow-v2-official.csv")).itertuples():
    rows.append(["flow_v2", "official", "", int(r.day), r.flow_v2_pnl, "player-day-winners/results/flow-v2-official.csv"])
v5 = pd.read_csv(os.path.join(MA, "flow-v5-official.csv"))
for r in v5[v5.arm == "first"].itertuples():
    rows.append(["flow_v5", "official", "", int(r.day), r.pnl, "mechanism-anomalies/results/flow-v5-official.csv"])
v6 = pd.read_csv(os.path.join(MA, "flow-v6-official.csv"))
v6 = v6[v6.opt_cap == 2].sort_values(["day", "tick_errors", "run"]).drop_duplicates("day")
for r in v6.itertuples():
    rows.append(["flow_v6", "official", "", int(r.day), r.pnl, "mechanism-anomalies/results/flow-v6-official.csv"])
lv = pd.read_csv(os.path.join(FV, "listen-v1-official.csv"))
for r in lv[(lv.revision == "0b0028f") & (lv.version == "build")].itertuples():
    rows.append(["listen_v1", "official", "", int(r.day), r.pnl, "fair-value/results/listen-v1-official.csv"])
jp = pd.read_csv(os.path.join(FV, "jump-official.csv"))
for r in jp[(jp.version == "jump rule") & (jp.day <= 36)].itertuples():
    rows.append(["listen_v1_jump", "official", "", int(r.day), r.pnl, "fair-value/results/jump-official.csv"])

# ---- official bot-only backtest of Day 37's book
for r in pd.read_csv(os.path.join(RES, "day37-official.csv")).itertuples():
    rows.append([r.trader, "official", "", 37, r.pnl, "order-flow/results/day37-official.csv"])

# ---- local replay of the earlier rounds' player days
rp = pd.read_csv(os.path.join(RES, "replays.csv"), keep_default_na=False)
for r in rp[rp["round"] != 3].itertuples():
    rows.append(["options_v1" if r.trader == "options_v1_fast" else r.trader, "replay", r.fills, int(r.day), r.pnl, "order-flow/results/replays.csv"])
v2 = pd.read_csv(os.path.join(PW, "flow-v2-replays.csv"), keep_default_na=False)
for r in v2[(v2.trader == "flow_v2") & (v2["round"] != 3)].itertuples():
    rows.append(["flow_v2", "replay", r.fills, int(r.day), r.pnl, "player-day-winners/results/flow-v2-replays.csv"])
for name, key, path in (("flow_v5", "flow_v5_first", "flow-v5-replays.csv"), ("flow_v6", "flow_v6_cap2", "flow-v6-replays.csv")):
    t = pd.read_csv(os.path.join(MA, path), keep_default_na=False)
    for r in t[(t.trader == key) & (t["round"] != 3)].itertuples():
        rows.append([name, "replay", r.fills, int(r.day), r.pnl, "mechanism-anomalies/results/" + path])
for r in pd.read_csv(os.path.join(RES, "listen-player-replays.csv"), keep_default_na=False).itertuples():
    rows.append([r.trader, "replay", r.fills, int(r.day), r.pnl, "order-flow/results/listen-player-replays.csv"])

# ---- Day 37 with its players: the same tape replay, the named-fill replay, and the live result
d37 = pd.read_csv(os.path.join(RES, "day37-replays.csv"))
for r in d37[d37.trader != "options_v1_fast"].itertuples():          # identical to options v1, row for row
    rows.append([r.trader, "replay", r.fills, 37, r.pnl, "order-flow/results/day37-replays.csv"])
ll = pd.read_csv(os.path.join(FV, "listen-v1-local-by-day.csv"))
named = float(ll[(ll.version == "build") & (ll.day == 37)].total.iloc[0])
for name in ("listen_v1", "listen_v1_jump"):                          # the jump rule never fires in this replay
    rows.append([name, "replay_named", "", 37, named, "fair-value/results/listen-v1-local-by-day.csv"])
live = pd.read_csv(os.path.join(MA, "day37-entrants.csv"))
rows.append(["flow_v5", "live", "", 37, float(live[live.player == "Marco"].day37_pnl.iloc[0]), "mechanism-anomalies/results/day37-entrants.csv"])

rows.sort(key=lambda r: (r[1], r[3], r[0], r[2]))
with open(os.path.join(RES, "models-by-day.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["trader", "source", "fills", "day", "pnl", "from"])
    w.writerows(rows)
print(len(rows), "rows")
