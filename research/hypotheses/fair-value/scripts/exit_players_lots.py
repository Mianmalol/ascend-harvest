"""Section 22, part 3: what would handing back the lots players put on our resting quotes be worth?

usage: exit_players_lots.py [--days 37,38] [--out results/exits-live-players-lots.csv]

Runs the entry through the local replay (replay_named.py) and, for the lots that arrive on our resting quotes while
the product's group has no side set, split by who the taker was (a bot code, or anything else = a player), reports
  lots        how many arrived
  drift       net lots held since the lapse x the price move, while no side was set (what keeping them made)
  edge        lots x (mid - price) at the fill (already counted under "rest")
  hand_back   lots x the bots' half-spread at the fill tick: what taking each lot straight back would have cost
A rule that hands the lots back saves -drift and pays hand_back. A description of the entry's own run, not a test.
"""
import argparse
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exit_study  # noqa: E402
import replay_named  # noqa: E402

replay = replay_named.replay
ENTRY = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_jump.py")


def is_bot(name):
    return name[:1] == "B" and name[1:].isdigit()


class Probe(exit_study.Probe):
    def __init__(self):
        super().__init__()
        self.net = {}                                    # product -> [players' net lots, bots' net lots] since the lapse
        self.half = {}                                   # product -> the bots' half-spread this tick
        self.x = {f"{w}_{c}": 0.0 for w in ("players", "bots") for c in ("lots", "lots_side_set", "drift", "edge", "hand_back")}

    def tick(self, trader, ts, pos, last_mid, log):
        x = self.x
        for s, (a, b) in self.net.items():               # the move since the last tick on what was held over it
            if not self.set.get(s, True):
                move = last_mid[s] - self.mid[s]
                x["players_drift"] += a * move
                x["bots_drift"] += b * move
        new = [f for f in log[self.n:] if f[1] in (self.grp or ()) and f[4] != "BOOK"]   # the first tick's fills count as "left", as in exit_study
        super().tick(trader, ts, pos, last_mid, log)
        side = trader.side
        for _, s, q, px, name in new:
            who = "bots" if is_bot(name) else "players"
            if side[self.grp[s]] in (1, -1):
                x[who + "_lots_side_set"] += abs(q)
            else:
                x[who + "_lots"] += abs(q)
                x[who + "_edge"] += q * (last_mid[s] - px)
                x[who + "_hand_back"] += abs(q) * self.half.get(s, 0.0)
        for s, g in self.grp.items():
            if side[g] in (1, -1):
                self.net[s] = [0, 0]
            else:
                a = self.net.setdefault(s, [0, 0])
                for _, s2, q, px, name in new:
                    if s2 == s:
                        a[1 if is_bot(name) else 0] += q

    def done(self, d, pos, last_mid):
        out = super().done(d, pos, last_mid)
        out.update(self.x)
        return out


def run(d):
    probe, read = Probe(), replay.read_ticks

    def ticks(path):                                     # remember each tick's half-spread as the replay reads it
        for ts, day, book in read(path):
            for s, (bids, asks) in book.items():
                if bids and asks:
                    probe.half[s] = (asks[0][0] - bids[0][0]) / 2
            yield ts, day, book
    replay.read_ticks = ticks
    try:
        r = replay_named.run(ENTRY, d, (), probe=probe)
    finally:
        replay.read_ticks = read
    assert abs(r["players_drift"] + r["bots_drift"] - r["came_rest"]) < 0.01
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="37,38")
    ap.add_argument("--out")
    a = ap.parse_args()
    R = pd.DataFrame([run(int(d)) for d in a.days.split(",")])
    cols = ["day", "total", "came_rest"] + [f"{w}_{c}" for w in ("players", "bots") for c in ("lots", "lots_side_set", "drift", "edge", "hand_back")]
    R = R[cols].round(1)
    pd.set_option("display.width", 250)
    print(R.T.to_string())
    if a.out:
        R.to_csv(a.out, index=False)
