"""Review 6 (section 23): what set off each exit of the candidate on a day with players. At every exit (_aim(g, 3) from
the confidence block) and every E3 firing, split the confidence the trader judged into the bots' part and the followed
players' part, and ask whether the bots' part alone was due (below OUT x THR in the lapsed side's direction) and
whether it still stood at or beyond THR that way. The probe only reads.

usage: exit_triggers.py --days 37-38 [--trader FILE] [--root /tmp/review6]
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import replay_named  # noqa: E402

TRADER = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_slowexit.py")


class Probe:
    def __init__(self):
        self.rows, self.wrapped = [], False

    def wrap(self, tr):
        orig = tr._aim
        path = type(tr)._aim.__code__.co_filename
        lines = open(path).read().splitlines()
        s0 = next(i for i, x in enumerate(lines) if "def _sides" in x)
        L3 = next(i + 1 for i in range(s0, len(lines)) if "self._aim(g, 2)" in lines[i])
        OUT, THR = tr._OUT, tr._THR
        rows = self.rows

        def _aim(g, w):
            f = sys._getframe(1)
            kind = None
            if w == 3 and tr.side[g] != 3 and f.f_code.co_name in ("run", "_sides"):
                kind = "exit"
            elif w == 2 and f.f_lineno == L3:
                kind = "e3"
            if kind:
                X = tr.X
                c = [sum(X[s]) for s in tr.cut]
                bots = (c[0], c[1], c[2], c[3] + 0.5 * (c[0] + c[1] + c[2]), c[4], c[5], c[6])[g]
                P = X[tr.pbase:]
                pl = (P[3] + 0.5 * (P[0] + P[1] + P[2])) if g == 3 else P[g]
                was = tr.was[g]
                lots = sum(abs(tr._pos.get(tr.syms[k], 0)) for k in tr.members[g])
                rows.append(dict(t=tr.t, kind=kind, group=g, was=was, bots=round(bots, 4), players=round(pl, 4),
                                 path=f.f_code.co_name, bots_due=was * bots < OUT * THR, bots_beyond=was * bots >= THR,
                                 bots_other_way=was * bots <= -THR, lots=lots))
            return orig(g, w)
        tr._aim = _aim
        self.wrapped = True

    def tick(self, tr, ts, pos, last_mid, log):
        if not self.wrapped:
            tr._OUT, tr._THR = self.consts
            self.wrap(tr)
        tr._pos = dict(pos)                              # positions the trader will see at the next tick

    def done(self, d, pos, last_mid):
        return {}


def one(job):
    trader, d, root = job
    src = open(trader).read().splitlines()
    const = lambda name: eval(next(x for x in src if x.startswith(name + " =")).split("=", 1)[1].split("#")[0])
    p = Probe()
    p.consts = (const("OUT"), const("THR"))
    replay_named.run(trader, d, (), probe=p)
    R = pd.DataFrame(p.rows)
    R.insert(0, "day", d)
    return R


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--trader", default=TRADER)
    ap.add_argument("--root", default="/tmp/review6")
    a = ap.parse_args()
    lo, _, hi = a.days.partition("-")
    days = list(range(int(lo), int(hi or lo) + 1))
    with ProcessPoolExecutor(min(4, len(days))) as ex:
        R = pd.concat(list(ex.map(one, [(a.trader, d, a.root) for d in days])))
    R.to_csv(f"{a.root}/exit_triggers.csv", index=False)
    pd.set_option("display.width", 250)
    for (d, k), g in R.groupby(["day", "kind"]):
        print(f"day {d} {k}: {len(g)}; via _sides (players live) {int((g.path == '_sides').sum())}; bots' part alone not yet due "
              f"{int((~g.bots_due).sum())} ({int(g.lots[~g.bots_due].sum())} lots held then); bots' part still at or beyond THR "
              f"the lapsed way {int(g.bots_beyond.sum())} ({int(g.lots[g.bots_beyond].sum())} lots); bots' part beyond THR the other way "
              f"{int(g.bots_other_way.sum())}")
    print(R[~R.bots_due | R.bots_beyond | (R.kind == 'e3')].to_string(index=False))
