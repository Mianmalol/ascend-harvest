"""Section 30: the day's account, group by group and stretch by stretch. A probe on the local replay of the entry
(replay_named.py); it changes nothing in the replay.

usage: backtrack.py --days 22-39 [--out RESULTS_DIR] [--trader FILE] [--set NAME=EXPR ...]

Writes
  backtrack-groups.csv     one row per day and product group (the three crops' spot, the basket, the three crops'
                           futures): the parts of section 22's split, kept per group, and counts
  backtrack-stretches.csv  live days only: one row per stretch. A stretch starts when a group's side is set (or flips)
                           and runs through the lapse that follows, until the next side is set.

Parts (each is money; per group they add up to the group's total at the closing mid, or the close mark on bot days):
  pos_set     position x price move over the ticks on which the group's side was set
  left_early  after the side lapsed: what the position standing at the lapse made while the lapsed side's confidence
              was still at or above THR / 8 (about three half-lives)
  left_late   the same after that
  came_rest   after the lapse: what the lots that arrived on our resting quotes since made
  came_take   after the lapse: what lots we took ourselves since made (jump orders and their return, hand-backs)
  spread      lots taken from the bots' book x (mid - price paid)
  rest_bot    the same for fills on our resting quotes by bot codes; rest_player by every other name
  mark        position at the close x (close mark - closing mid), futures on bot days only
Counts: take_lots, rest_lots, sets (times a side was set or flipped), ticks_set, heard (trusted fills in the group).
"""
import argparse
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import follow  # noqa: E402
import replay_named  # noqa: E402
from common import RESULTS  # noqa: E402

ENTRY = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_jump.py")
NAMES = ("CARROT_spot", "POTATO_spot", "BROCCOLI_spot", "basket", "CARROT_futures", "POTATO_futures", "BROCCOLI_futures")
PARTS = ("pos_set", "left_early", "left_late", "came_rest", "came_take", "spread", "rest_bot", "rest_player", "mark")
BOT = re.compile(r"^B\d+$")


class Probe:
    def __init__(self):
        self.grp = None
        self.mid, self.pos, self.set, self.left, self.rnet, self.tnet, self.early = {}, {}, {}, {}, {}, {}, {}
        self.last = [0] * 7
        self.n = 0
        self.g = [dict.fromkeys(PARTS, 0.0) | dict(take_lots=0, rest_lots=0, sets=0, ticks_set=0, heard=0) for _ in range(7)]
        self.cur = [None] * 7                            # the open stretch of each group
        self.stretches = []
        self.prev_side = [0] * 7
        self.lead = {}                                   # group -> the symbol whose mid describes it (spot, or the first future)

    def _open(self, g, t, side):
        if self.cur[g]:
            self.cur[g]["end"] = t
            self.stretches.append(self.cur[g])
        s = self.lead[g]
        self.cur[g] = dict(group=NAMES[g], start=t, side=side, lapse=None, end=None, mid_start=self.mid.get(s), mid_lapse=None,
                           pos_set=0.0, held=0.0, spread=0.0, rest=0.0, take_lots=0)

    def tick(self, trader, ts, pos, last_mid, log):
        t = ts // 100
        if self.grp is None or len(trader.syms) != len(self.grp):
            self.grp = {s: trader.grp[k] for k, s in enumerate(trader.syms) if trader.grp[k] < 7}
            for s, g in self.grp.items():
                self.lead.setdefault(g, s)
        G = self.g
        for s, p in self.pos.items():                    # the move since the last tick, on what was held over it
            g, move = self.grp[s], last_mid[s] - self.mid[s]
            c = self.cur[g]
            if self.set[s]:
                G[g]["pos_set"] += p * move
                if c:
                    c["pos_set"] += p * move
            else:
                G[g]["left_early" if self.early[s] else "left_late"] += self.left[s] * move
                G[g]["came_rest"] += self.rnet[s] * move
                G[g]["came_take"] += self.tnet[s] * move
                if c:
                    c["held"] += p * move
        new_r, new_t = {}, {}
        for ts_, s, q, px, name in log[self.n:]:         # this tick's fills, against this tick's mid
            if s not in self.grp:
                continue
            g, edge = self.grp[s], q * (last_mid[s] - px)
            c = self.cur[g]
            if name == "BOOK":
                G[g]["spread"] += edge
                G[g]["take_lots"] += abs(q)
                new_t[s] = new_t.get(s, 0) + q
                if c:
                    c["spread"] += edge
                    c["take_lots"] += abs(q)
            else:
                G[g]["rest_bot" if BOT.match(name) else "rest_player"] += edge
                G[g]["rest_lots"] += abs(q)
                new_r[s] = new_r.get(s, 0) + q
                if c:
                    c["rest"] += edge
                if name in trader.run.__globals__["VOICES" if g < 4 else "FUT_VOICES"]:
                    G[g]["heard"] += 1
        self.n = len(log)
        side = trader.side
        X, glob = trader.X, trader.run.__globals__
        c = [sum(X[k]) for k in trader.cut]
        c[3] += 0.5 * (c[0] + c[1] + c[2])
        P = X[trader.pbase:]
        P[3] += 0.5 * (P[0] + P[1] + P[2])
        line = glob["THR"] / 8
        early = []
        for g in range(7):
            if side[g] in (1, -1):
                self.last[g] = side[g]
                G[g]["ticks_set"] += 1
            early.append(self.last[g] * (c[g] + P[g]) >= line)
        for s, g in self.grp.items():
            p = pos.get(s, 0)
            on = side[g] in (1, -1)
            if on or s not in self.left:
                self.left[s] = p
                self.rnet[s] = self.tnet[s] = 0
            else:
                self.rnet[s] += new_r.get(s, 0)
                self.tnet[s] += new_t.get(s, 0)
            self.early[s] = early[g]
            self.pos[s], self.set[s], self.mid[s] = p, on, last_mid.get(s, self.mid.get(s, 0.0))
        for g in range(7):                               # stretches: opened when a side is set or flips
            sd, was = side[g], self.prev_side[g]
            if g not in self.lead:
                continue
            if sd in (1, -1) and sd != was:
                self._open(g, t, sd)
                G[g]["sets"] += 1
            elif sd not in (1, -1) and was in (1, -1) and self.cur[g]:
                self.cur[g]["lapse"] = t
                self.cur[g]["mid_lapse"] = self.mid.get(self.lead[g])
            self.prev_side[g] = sd

    def done(self, d, pos, last_mid):
        for s, g in self.grp.items():
            mark = follow.MARKS.get((d, s))
            if mark is not None:
                self.g[g]["mark"] += pos.get(s, 0) * (mark - last_mid[s])
        for g in range(7):
            if self.cur[g]:
                self.cur[g]["end"] = 10000
                self.cur[g]["mid_end"] = last_mid.get(self.lead[g])
                self.stretches.append(self.cur[g])
        return dict(groups=self.g, stretches=self.stretches)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-39")
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--trader", default=ENTRY)
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    days = []
    for part in a.days.split(","):
        lo, _, hi = part.partition("-")
        days += range(int(lo), int(hi or lo) + 1)
    over = tuple(tuple(x.split("=", 1)) for x in a.set)
    rows, st = [], []
    for d in days:
        r = replay_named.run(a.trader, d, over, probe=Probe())
        tot = 0.0
        for g, b in enumerate(r["groups"]):
            total = sum(b[k] for k in PARTS)
            tot += total
            rows.append(dict(day=d, group=NAMES[g], total=round(total, 1), **{k: round(v, 1) if isinstance(v, float) else v for k, v in b.items()}))
        assert abs(tot - r["total"]) < 0.01, (d, tot, r["total"])
        if d in replay_named.LIVE:
            for s in r["stretches"]:
                s = dict(day=d, **s)
                s["total"] = s["pos_set"] + s["held"] + s["spread"] + s["rest"]
                st.append({k: round(v, 1) if isinstance(v, float) else v for k, v in s.items()})
        print(d, round(r["total"]), flush=True)
    os.makedirs(a.out, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, "backtrack-groups.csv"), index=False)
    pd.DataFrame(st).to_csv(os.path.join(a.out, "backtrack-stretches.csv"), index=False)
