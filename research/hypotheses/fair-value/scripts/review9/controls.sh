#!/bin/sh
# Review 9, item 4: three controls of the candidate, none of them a proposal. Reruns of the author's replay.
#   delay5   every position-building take waits the full 5 ticks (CUT below any cost): a wait that chooses nothing
#   delay2   the same with a wait of 2 ticks, close to the candidate's mean wait
#   inverse  the rule turned round: wait while the tick is CHEAP, for up to 5 ticks (a copy of the trader made in OUT,
#            with the one comparison "> CUT[g]" replaced by "<= CUT[g]")
# usage: controls.sh OUT_DIR [DAYS]     (run from research/hypotheses/fair-value)
set -e
OUT=${1:-/tmp/review9}
DAYS=${2:-22-38}
T=../../../strategies/forward-test/harvest_listen_v1_patient.py
mkdir -p "$OUT"
python3 -I scripts/replay_named.py $T --days $DAYS --set "CUT=(-99,)*7" --fills "$OUT/delay5" --out "$OUT/delay5.csv" > "$OUT/delay5.log"
python3 -I scripts/replay_named.py $T --days $DAYS --set "PATIENT=2" --set "CUT=(-99,)*7" --fills "$OUT/delay2" --out "$OUT/delay2.csv" > "$OUT/delay2.log"
python3 -I - "$T" "$OUT/inverse_trader.py" <<'PY'
import sys
src = open(sys.argv[1]).read()
old = "if (ba - fv if buy else fv - bb) > CUT[g]:"
assert src.count(old) == 1
open(sys.argv[2], "w").write(src.replace(old, "if (ba - fv if buy else fv - bb) <= CUT[g]:"))
PY
python3 -I scripts/replay_named.py "$OUT/inverse_trader.py" --days $DAYS --fills "$OUT/inverse" --out "$OUT/inverse.csv" > "$OUT/inverse.log"
python3 -I - "$OUT" <<'PY'
import sys
import numpy as np
import pandas as pd
out = sys.argv[1]
e = pd.read_csv(f"{out}/entry.csv").set_index("day").total
print("difference from the entry, a day (SE; days ahead):   days 22-29        days 30-36        days 22-36      Day 37   Day 38")
for name in ("on", "delay2", "delay5", "inverse"):
    d = pd.read_csv(f"{out}/{name}.csv").set_index("day").total - e
    cells = []
    for lo, hi in ((22, 29), (30, 36), (22, 36)):
        x = d.loc[lo:hi]
        cells.append(f"{x.mean():+7,.0f} ({x.std(ddof=1) / np.sqrt(len(x)):,.0f}; {int((x > 0).sum())})")
    print(f"  {name:8s}", "   ".join(cells), f"  {d.get(37, float('nan')):+,.0f}  {d.get(38, float('nan')):+,.0f}")
    print("            per day:", " ".join(f"{v:+.0f}" for v in d.loc[22:36]))
PY
