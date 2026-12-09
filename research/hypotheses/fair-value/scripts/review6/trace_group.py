"""Review 6 (section 23): one day of the candidate through the author's local replay, keeping one group's state after
every tick: side, fresh, was, led, home and band of each member, the confidence and the players' tally as last
read, and whether this tick was a read. The probe only reads.

usage: trace_group.py DAY GROUP [--trader FILE] [--set "NAME=expr" ...] [--from TS] [--to TS] [--out FILE.csv]
"""
import argparse
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import replay_named  # noqa: E402

TRADER = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_slowexit.py")


class Trace:
    def __init__(self, g, lo, hi):
        self.g, self.lo, self.hi, self.rows = g, lo, hi, []

    def tick(self, tr, ts, pos, last_mid, log):
        if not self.lo <= ts <= self.hi:
            return
        g = self.g
        X = tr.X
        c = [sum(X[s]) for s in tr.cut]
        conf = (c[0], c[1], c[2], c[3] + 0.5 * (c[0] + c[1] + c[2]), c[4], c[5], c[6])[g]
        P = X[tr.pbase:]
        e = (P[3] + 0.5 * (P[0] + P[1] + P[2])) if g == 3 else P[g]
        row = dict(ts=ts, read=tr.age == 0, side=tr.side[g], fresh=tr.fresh[g], was=tr.was[g], led=g in tr.led,
                   live=tr.live, conf=round(conf, 4), player=round(e, 4), out_t=getattr(tr, "out_t", [0] * 7)[g])
        for k in tr.members[g]:
            s = tr.syms[k]
            row[f"pos_{s}"] = pos.get(s, 0)
            row[f"home_{s}"] = tr.home[k]
            row[f"band_{s}"] = f"{tr.lo[k]}..{tr.hi[k]}"
            row[f"flat_{s}"] = k in getattr(tr, "flat", ())
        self.rows.append(row)

    def done(self, d, pos, last_mid):
        return {}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("day", type=int)
    ap.add_argument("group", type=int)
    ap.add_argument("--trader", default=TRADER)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--from", dest="lo", type=int, default=0)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 7)
    ap.add_argument("--out")
    a = ap.parse_args()
    over = tuple(tuple(x.split("=", 1)) for x in a.set)
    tr = Trace(a.group, a.lo, a.hi)
    r = replay_named.run(a.trader, a.day, over, probe=tr)
    R = pd.DataFrame(tr.rows)
    if a.out:
        R.to_csv(a.out, index=False)
    print(f"day {a.day} total {r['total']:.1f}")
    pd.set_option("display.width", 250)
    ch = R[(R.drop(columns=["ts", "read", "conf", "player"]).shift() != R.drop(columns=["ts", "read", "conf", "player"])).any(axis=1)]
    print(ch.to_string(index=False))
