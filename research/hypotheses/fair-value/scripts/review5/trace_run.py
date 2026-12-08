"""Review 5 (section 22): run one variant of the exit file through the author's local replay and keep, per tick,
what the trader itself held as its state. Nothing here judges anything; indep_exit.py does, without this trace.

usage: trace_run.py LABEL --days 22,30,37 [--set "OUT=1/8" ...] [--trader FILE] [--root /tmp/review5]

Writes ROOT/fills_LABEL/day_D.csv (the replay's fill log), ROOT/trace_LABEL/day_D.npz (side, fresh, was, led and
live after every tick's run call) and ROOT/trace_LABEL/totals.csv (the replay's own totals). The probe only reads.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import replay_named  # noqa: E402

TRADER = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_exit.py")


class Trace:
    def __init__(self, out):
        self.out = out
        self.side, self.fresh, self.was, self.led, self.live = [], [], [], [], []

    def tick(self, trader, ts, pos, last_mid, log):
        self.side.append(list(trader.side))
        self.fresh.append(list(getattr(trader, "fresh", [-1] * 7)))
        self.was.append(list(getattr(trader, "was", [0] * 7)))
        self.led.append([g in trader.led for g in range(7)])
        self.live.append(bool(trader.live))

    def done(self, d, pos, last_mid):
        np.savez_compressed(f"{self.out}/day_{d}.npz", side=np.array(self.side, dtype=np.int8),
                            fresh=np.array(self.fresh, dtype=np.int32), was=np.array(self.was, dtype=np.int8),
                            led=np.array(self.led, dtype=bool), live=np.array(self.live, dtype=bool))
        return {}


def one(job):
    trader, d, over, root, label = job
    r = replay_named.run(trader, d, over, fills_out=f"{root}/fills_{label}/day_{d}.csv", probe=Trace(f"{root}/trace_{label}"))
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--days", required=True)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--trader", default=TRADER)
    ap.add_argument("--root", default="/tmp/review5")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    days = []
    for part in a.days.split(","):
        lo, _, hi = part.partition("-")
        days += range(int(lo), int(hi or lo) + 1)
    over = tuple(tuple(x.split("=", 1)) for x in a.set)
    os.makedirs(f"{a.root}/fills_{a.label}", exist_ok=True)
    os.makedirs(f"{a.root}/trace_{a.label}", exist_ok=True)
    with ProcessPoolExecutor(min(a.procs, len(days))) as ex:
        R = pd.DataFrame(list(ex.map(one, [(a.trader, d, over, a.root, a.label) for d in days])))
    R.round(1).to_csv(f"{a.root}/trace_{a.label}/totals_{'_'.join(map(str, (days[0], days[-1])))}.csv", index=False)
    print(R[["day", "total", "spot", "basket", "futures", "take_lots", "ear_fills", "heard", "refused", "errors"]].round(1).to_string(index=False))
