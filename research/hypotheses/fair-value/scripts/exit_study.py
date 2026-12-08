"""Section 22: the exit study. Runs the exit variant of the entry through the local replay (replay_named.py) for
every variant written down in section 22 and splits each day's result into what it was made of.

usage: exit_study.py --days 22-29 [--out results/exits-live-design.csv] [--only "THR,exit" ...] [--trader FILE]

The 27 variants are THR in {0.5, 1.2, 1.9} x exit in {none, OUT 1, 1/2, 1/4, 1/8, CLOCK 100, 300, 1000, 3000};
"0.5,none" is the unit (the Day 38 entry's rule). One row per variant and day:
  total, spot, basket, futures   as replay_named.py (cash + position at the close mark, or the closing mid)
  pos_set    position x price move, summed over the ticks on which the product's group had a side set (1 or -1)
  pos_held   the same on every other tick (side lapsed, going flat, going home); it splits into
  held_left  what the position standing when the side lapsed made afterwards (the stale signal position), and
  held_came  what the lots that arrived since made: fills on our resting quotes, and any takes, while no side was set
             (held_left goes on counting the lapsed position after an exit has sold it, so for a variant with an
             exit it says what that position would have made; held_left + held_came = pos_held always)
  left_early, left_late   held_left split at the OUT 1/8 line: while the lapsed side's confidence, as the trader
             last read it, is still at or above THR / 8 (about three half-lives), and after that
  came_rest, came_take    held_came split by where the lots came from: fills on our resting quotes, and takes of
             our own (jump orders and their return, a lot handed back at the limit, going home, going flat)
  spread     lots taken from the bots' book x (mid - price paid): what the takes cost at the fill
  rest       the same for fills on our resting quotes
  mark       position at the close x (close mark - closing mid), futures only
  stale      lots x ticks held in groups 0 to 6 while their side was not set (the pre-registered measure)
  exits      times a group was sent flat
pos_set + pos_held + spread + rest + mark = total for groups 0 to 6 (checked to a cent on every run).
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import follow  # noqa: E402
import replay_named  # noqa: E402

TRADER = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_exit.py")
THRS = (0.5, 1.2, 1.9)
EXITS = (("none", ()), ("out1", (("OUT", "1"),)), ("out1/2", (("OUT", "1/2"),)), ("out1/4", (("OUT", "1/4"),)),
         ("out1/8", (("OUT", "1/8"),)), ("clock100", (("CLOCK", "100"),)), ("clock300", (("CLOCK", "300"),)),
         ("clock1000", (("CLOCK", "1000"),)), ("clock3000", (("CLOCK", "3000"),)))


class Probe:
    """Reads the trader's sides and the replay's positions each tick; changes nothing."""

    def __init__(self):
        self.k = self.grp = None
        self.mid, self.pos, self.set, self.left = {}, {}, {}, {}
        self.rnet, self.tnet, self.early = {}, {}, {}    # since the lapse: net resting lots, net taken lots; early or late
        self.last = [0] * 7                              # the last side each group had set
        self.n = 0
        self.b = dict(pos_set=0.0, pos_held=0.0, held_left=0.0, held_came=0.0, left_early=0.0, left_late=0.0,
                      came_rest=0.0, came_take=0.0, spread=0.0, rest=0.0, mark=0.0, stale=0, exits=0)
        self.was3 = [False] * 7

    def tick(self, trader, ts, pos, last_mid, log):
        b = self.b
        if self.grp is None or len(trader.syms) != len(self.grp):
            self.grp = {s: trader.grp[k] for k, s in enumerate(trader.syms) if trader.grp[k] < 7}
        for s, p in self.pos.items():                    # the move since the last tick, on what was held over it
            if self.set[s]:
                b["pos_set"] += p * (last_mid[s] - self.mid[s])
            else:
                move = last_mid[s] - self.mid[s]
                b["pos_held"] += p * move
                b["held_left"] += self.left[s] * move
                b["held_came"] += (p - self.left[s]) * move
                b["left_early" if self.early[s] else "left_late"] += self.left[s] * move
                b["came_rest"] += self.rnet[s] * move
                b["came_take"] += self.tnet[s] * move
        new_r, new_t = {}, {}
        for ts_, s, q, px, name in log[self.n:]:         # this tick's fills, against this tick's mid
            if s in self.grp:
                b["spread" if name == "BOOK" else "rest"] += q * (last_mid[s] - px)
                d = new_t if name == "BOOK" else new_r
                d[s] = d.get(s, 0) + q
        self.n = len(log)
        side = trader.side
        # the confidence as the trader last read it (its tallies are brought up to date only at a read), with a
        # followed player's tally added the way _sides adds it
        X, G = trader.X, trader.run.__globals__
        c = [sum(X[k]) for k in trader.cut]
        c[3] += 0.5 * (c[0] + c[1] + c[2])
        P = X[trader.pbase:]
        P[3] += 0.5 * (P[0] + P[1] + P[2])
        line = G["THR"] / 8
        early = []
        for g in range(7):
            if side[g] in (1, -1):
                self.last[g] = side[g]
            early.append(self.last[g] * (c[g] + P[g]) >= line)
        for g in range(7):
            if side[g] == 3 and not self.was3[g]:
                b["exits"] += 1
            self.was3[g] = side[g] == 3
        for s, g in self.grp.items():
            p = pos.get(s, 0)
            on = side[g] in (1, -1)
            if on or s not in self.left:
                self.left[s] = p                         # while a side is set this follows the position; it freezes at the lapse
                self.rnet[s] = self.tnet[s] = 0
            else:
                self.rnet[s] += new_r.get(s, 0)
                self.tnet[s] += new_t.get(s, 0)
                assert self.left[s] + self.rnet[s] + self.tnet[s] == p, (ts, s)
            self.early[s] = early[g]
            self.pos[s], self.set[s], self.mid[s] = p, on, last_mid.get(s, self.mid.get(s, 0.0))
            if p and not on:
                b["stale"] += abs(p)

    def done(self, d, pos, last_mid):
        b = self.b
        for s in self.grp:
            mark = follow.MARKS.get((d, s))
            if mark is not None:
                b["mark"] += pos.get(s, 0) * (mark - last_mid[s])
        return b


def one(job):
    thr, name, over, d, trader = job
    r = replay_named.run(trader, d, (("THR", repr(thr)),) + over, probe=Probe())
    parts = r["pos_set"] + r["pos_held"] + r["spread"] + r["rest"] + r["mark"]
    assert abs(parts - r["total"]) < 0.01, (thr, name, d, parts, r["total"])
    assert abs(r["left_early"] + r["left_late"] - r["held_left"]) < 0.01 and abs(r["came_rest"] + r["came_take"] - r["held_came"]) < 0.01
    r.update(THR=thr, exit=name)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-29")
    ap.add_argument("--out")
    ap.add_argument("--only", action="append", default=[], help='"THR,exit", e.g. "0.5,none"; repeatable')
    ap.add_argument("--trader", default=TRADER)
    ap.add_argument("--procs", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    days = []
    for part in a.days.split(","):
        lo, _, hi = part.partition("-")
        days += range(int(lo), int(hi or lo) + 1)
    variants = [(thr, name, over) for thr in THRS for name, over in EXITS]
    if a.only:
        want = {tuple(x.split(",")) for x in a.only}
        variants = [v for v in variants if (str(v[0]), v[1]) in want]
        assert len(variants) == len(want), "unknown variant"
    jobs = [(thr, name, over, d, a.trader) for thr, name, over in variants for d in days]
    with ProcessPoolExecutor(min(a.procs, len(jobs))) as ex:
        R = pd.DataFrame(list(ex.map(one, jobs)))
    cols = ["THR", "exit", "day", "total", "spot", "basket", "futures", "pos_set", "pos_held", "held_left", "held_came",
            "left_early", "left_late", "came_rest", "came_take",
            "spread", "rest", "mark", "stale", "exits", "take_lots", "ear_fills", "heard", "refused", "errors"]
    R = R[cols].round(1)
    if a.out:
        R.to_csv(a.out, index=False)
    pd.set_option("display.width", 250)
    S = R.groupby(["THR", "exit"], sort=False)[cols[3:]].mean().round(0)
    S["positive"] = R.groupby(["THR", "exit"], sort=False).total.apply(lambda x: int((x > 0).sum()))
    S["worst"] = R.groupby(["THR", "exit"], sort=False).total.min().round(0)
    print(S.to_string())
