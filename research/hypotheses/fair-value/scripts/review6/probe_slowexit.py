"""Review 6 (section 23): run the slow-exit candidate through the author's local replay and count, from inside the
trader, how often each new or changed path of the file acts. The probe only reads (and wraps _aim to log its
callers); the fills it produces are compared with an unwrapped run to show that.

usage: probe_slowexit.py --days 22-38 [--set "OUT=1/8" ...] [--trader FILE] [--root /tmp/review6]

Counted per day:
  exits        a group sent flat by the exit rule (_aim(g, 3) called from the confidence block, from side != 3)
  ended_free   exits that ended with every product freed
  ended_max    exits given up after FLAT_MAX, and the lots left in the unfreed products then
  freed        products freed one by one while their group stayed flat (E1 at work)
  reflat       lots taken back toward zero in a product of a flat group that had already stood within two lots of
               zero since the exit began but had not been freed yet (freeing waits for a confidence read: E4 on E1)
  jump_reaim   _aim(g, 3) from _jump (E2), and the lots then held by products that had been freed before it
  e3           E3 firings (_aim(g, 2) on the "straight to zero" line), by group, and how many ticks the group then
               spent in side 2 before leaving it; e3_multi counts firings in a group of more than one product
  player_cut   a group going flat whose exit a followed player's tally took over (side 3 -> +-1 with the group led);
               the lots it held then become the "home" it later returns to, and no exit follows (fresh is -1)
  flat_eod     groups still going flat at the last tick of the day
"""
import argparse
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import replay_named  # noqa: E402

TRADER = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_slowexit.py")


def line_of(trader, text):
    """Line number in the trader file of the first line containing text (so the probe follows the file it runs)."""
    path = type(trader)._aim.__code__.co_filename
    with open(path) as f:
        for i, s in enumerate(f, 1):
            if text in s:
                return i
    raise ValueError(text)


class Probe:
    def __init__(self):
        self.c = defaultdict(int)
        self.events = []
        self.wrapped = False
        self.prev_pos = {}
        self.exit_seen = {}          # product index -> stood within two lots of zero since its group's exit began
        self.e3_open = {}            # group -> tick of the E3 firing, while it stays in side 2

    def wrap(self, tr):
        orig = tr._aim
        L_E3 = line_of(tr, "self._aim(g, 2)")
        L_JUMP = line_of(tr, "self._aim(g, 3)")
        probe = self

        def _aim(g, w):
            caller = sys._getframe(1).f_lineno
            old = tr.side[g]
            pos = probe.prev_pos
            now = tr.t * 100
            if w == 3 and caller == L_JUMP:
                freed = [k for k in tr.members[g] if k not in tr.flat]
                for k in tr.members[g]:
                    probe.exit_seen[k] = False
                probe.c["jump_reaim"] += 1
                probe.c["jump_reaim_freed_lots"] += sum(abs(pos.get(tr.syms[k], 0)) for k in freed)
                probe.events.append((now, "jump_reaim", g, [(tr.syms[k], pos.get(tr.syms[k], 0)) for k in freed]))
            elif w == 3 and old != 3:
                probe.c["exits"] += 1
                for k in tr.members[g]:
                    probe.exit_seen[k] = False
            elif old == 3 and w != 3:
                left = [k for k in tr.members[g] if k in tr.flat]
                if w == 0 and left:
                    probe.c["ended_max"] += 1
                    probe.c["ended_max_lots"] += sum(abs(pos.get(tr.syms[k], 0)) for k in left)
                    probe.events.append((now, "ended_max", g, [(tr.syms[k], pos.get(tr.syms[k], 0)) for k in left]))
                elif w == 0:
                    probe.c["ended_free"] += 1
                elif g in tr.led:
                    probe.c["player_cut"] += 1
                    lots = sum(abs(pos.get(tr.syms[k], 0)) for k in tr.members[g])
                    probe.c["player_cut_lots"] += lots
                    probe.events.append((now, "player_cut", g, [(tr.syms[k], pos.get(tr.syms[k], 0)) for k in tr.members[g]]))
                else:
                    probe.c["side_cut"] += 1
            if w == 2 and caller == L_E3:
                probe.c["e3"] += 1
                probe.c["e3_multi"] += len(tr.members[g]) > 1
                probe.e3_open[g] = now
                probe.events.append((now, "e3", g, [(tr.syms[k], pos.get(tr.syms[k], 0)) for k in tr.members[g]]))
            return orig(g, w)

        tr._aim = _aim
        self.wrapped = True

    def tick(self, trader, ts, pos, last_mid, log):
        self.ts = ts
        tr = trader
        if not self.wrapped:
            self.wrap(tr)
        # takes this tick
        takes = defaultdict(int)
        for row in reversed(log):
            if row[0] != ts:
                break
            if row[4] == "BOOK":
                takes[row[1]] += row[2]
        start = self.prev_pos                            # positions the trader saw at this tick
        for g in range(7):
            if tr.side[g] == 3:
                for k in tr.members[g]:
                    if k not in tr.flat:
                        continue
                    s = tr.syms[k]
                    p0 = start.get(s, 0)
                    q = takes.get(s, 0)
                    if q and self.exit_seen.get(k) and q * p0 < 0:
                        self.c["reflat"] += abs(q)
                        self.events.append((ts, "reflat", g, [(s, p0, q)]))
                    if -2 <= p0 <= 2:
                        self.exit_seen[k] = True
        for g, t0 in list(self.e3_open.items()):
            if tr.side[g] != 2:
                self.c["e3_ticks"] += (ts - t0) // 100
                del self.e3_open[g]
        self.prev_pos = dict(pos)

    def done(self, d, pos, last_mid):
        # freed products: count from events is awkward; derive from the flat set history is not kept, so count here
        self.c["flat_eod"] = 0
        out = dict(self.c)
        out["events"] = len(self.events)
        self.ev = self.events
        return out


class FreedCounter(Probe):
    """Also counts products freed one by one (removed from flat while the group stays in side 3)."""

    def tick(self, trader, ts, pos, last_mid, log):
        before = set(getattr(self, "_flat_before", set()))
        super().tick(trader, ts, pos, last_mid, log)
        tr = trader
        now = set(tr.flat)
        for k in before - now:
            if tr.side[tr.grp[k]] == 3:
                self.c["freed"] += 1
        self._flat_before = now
        self._last = tr

    def done(self, d, pos, last_mid):
        out = super().done(d, pos, last_mid)
        tr = self._last
        out["flat_eod"] = sum(1 for g in range(7) if tr.side[g] == 3)
        return out


def one(job):
    trader, d, over, root = job
    p = FreedCounter()
    r = replay_named.run(trader, d, over, fills_out=f"{root}/probe_fills/day_{d}.csv", probe=p)
    pd.DataFrame(p.ev, columns=["ts", "what", "group", "detail"]).to_csv(f"{root}/probe_events/day_{d}.csv", index=False)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", required=True)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--trader", default=TRADER)
    ap.add_argument("--root", default="/tmp/review6")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    lo, _, hi = a.days.partition("-")
    days = list(range(int(lo), int(hi or lo) + 1))
    over = tuple(tuple(x.split("=", 1)) for x in a.set)
    os.makedirs(f"{a.root}/probe_fills", exist_ok=True)
    os.makedirs(f"{a.root}/probe_events", exist_ok=True)
    with ProcessPoolExecutor(min(a.procs, len(days))) as ex:
        R = pd.DataFrame(list(ex.map(one, [(a.trader, d, over, a.root) for d in days]))).fillna(0)
    cols = [c for c in ["day", "total", "exits", "ended_free", "ended_max", "ended_max_lots", "freed", "reflat", "jump_reaim",
                        "jump_reaim_freed_lots", "e3", "e3_multi", "e3_ticks", "player_cut", "player_cut_lots", "side_cut", "flat_eod"] if c in R]
    R[cols].to_csv(f"{a.root}/probe_counts.csv", index=False)
    pd.set_option("display.width", 250)
    print(R[cols].round(1).to_string(index=False))
    print(R[cols].drop(columns=["day", "total"]).sum().to_string())
