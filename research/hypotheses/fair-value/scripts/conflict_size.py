"""Section 30: when the crop's spot side and its futures side disagree, which one is right? Sized on the entry's replay
before any rule is built.

usage: conflict_size.py --days 22-29 [--out FILE.csv]

The entry sets a crop's spot side from the trusted bots' fills on the crops and the basket (B45, B16, B04, B29) and
its futures side from B47's fills on the futures alone. This probe changes nothing; on every tick it reads both
sides and splits what each futures group's position made over the next tick (position x mid move, the same as
section 22's pos_set and pos_held) by the state of the crop's spot side at that tick:
  agree     spot side set the same way as the futures position
  opposite  spot side set against the futures position
  none      spot side not set
and the same for the spot group by the futures side. Ticks with no position are skipped. Also counted: ticks in
each state, and the mean |position|.
Nothing here is a rule. If "opposite" loses in the futures on the design days, a rule that stops building or holding
futures against the spot side is worth writing down and testing on days 30-36.
"""
import argparse
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay_named  # noqa: E402

ENTRY = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_jump.py")
CROPS = ("CARROT", "POTATO", "BROCCOLI")


class Probe:
    def __init__(self):
        self.grp = None
        self.prev = None                                 # (positions, mids, sides) of the last tick
        self.acc = {}

    def tick(self, trader, ts, pos, last_mid, log):
        if self.grp is None or len(trader.syms) != len(self.grp):
            self.grp = {s: trader.grp[k] for k, s in enumerate(trader.syms) if trader.grp[k] < 7}
        if self.prev:
            P, M, S = self.prev
            for s, g in self.grp.items():
                p = P.get(s, 0)
                if not p or s not in M or s not in last_mid:
                    continue
                c = g if g < 3 else (g - 4 if g >= 4 else None)
                if c is None:
                    continue
                other = S[c + 4] if g < 3 else S[c]           # the other half of the same crop
                o = other if other in (1, -1) else 0
                state = "none" if not o else ("agree" if o * p > 0 else "opposite")
                own = "set" if S[g] in (1, -1) else "held"
                key = (CROPS[c], "spot" if g < 3 else "futures", own, state)
                a = self.acc.setdefault(key, [0.0, 0, 0])
                a[0] += p * (last_mid[s] - M[s])
                a[1] += 1
                a[2] += abs(p)
        self.prev = (dict(pos), dict(last_mid), list(trader.side))

    def done(self, d, pos, last_mid):
        return dict(acc=self.acc)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-29")
    ap.add_argument("--out")
    a = ap.parse_args()
    days = []
    for part in a.days.split(","):
        lo, _, hi = part.partition("-")
        days += range(int(lo), int(hi or lo) + 1)
    rows = []
    for d in days:
        r = replay_named.run(ENTRY, d, (), probe=Probe())
        for (crop, half, own, state), (pnl, n, lots) in r["acc"].items():
            rows.append(dict(day=d, crop=crop, half=half, own_side=own, other_half=state, pnl=round(pnl, 1), ticks=n,
                             mean_abs_pos=round(lots / n, 1)))
        print(d, flush=True)
    R = pd.DataFrame(rows)
    if a.out:
        R.to_csv(a.out, index=False)
    pd.set_option("display.width", 200)
    t = R.groupby(["half", "own_side", "other_half"]).agg(pnl=("pnl", "sum"), ticks=("ticks", "sum")).reset_index()
    t["pnl_a_day"] = (t.pnl / len(days)).round(0)
    t["days_negative"] = [int((R[(R.half == h) & (R.own_side == o) & (R.other_half == s)].groupby("day").pnl.sum() < 0).sum())
                          for h, o, s in zip(t.half, t.own_side, t.other_half)]
    print(t.to_string())
    print(R.groupby(["half", "own_side", "other_half", "crop"]).pnl.sum().div(len(days)).round(0).unstack().to_string())
