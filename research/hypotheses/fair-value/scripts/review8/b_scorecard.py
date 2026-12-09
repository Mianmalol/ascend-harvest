"""Review 8, part B: does the windowed scorecard count each fill's outcome once, fold each episode once, and does
PFLIP change only the sign of what a followed player's fill adds?

usage: python3 -I b_scorecard.py OUT_DIR
Runs the author's replay (scripts/replay_named.py) of strategies/forward-test/harvest_listen_v1_cont.py with a probe
of mine that (a) wraps the trader's _heard, _fold and _score to count what they do and (b) keeps the fill log.
From that fill log and the raw price file, an independent scorer (below, none of the trader's code) rebuilds every
player's windowed episodes and compares them with the trader's cards at the close.
Runs: T1 Day 37, T1 Day 38, T2 Day 38 (seeds from results/cont-seeds.json), the control, and three diagnostics:
  WINDOW=0 on Days 37 and 38 against the entry (fill logs must be equal);
  T2 and its control with seeds that count Day 37 once (the Day 37 run started from empty seeds);
  T2 with NEW_W=0 (players scored and "followed", their fills add nothing) -- a decomposition, not a candidate.
"""
import importlib.util
import json
import os
import re
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..")
_c = importlib.util.spec_from_file_location("review8_common", os.path.join(HERE, "common.py"))   # not "common": the
r8 = importlib.util.module_from_spec(_c)                                                        # author's scripts have one
_c.loader.exec_module(r8)
T, read_book = r8.T, r8.read_book

spec = importlib.util.spec_from_file_location("replay_named", os.path.join(SCRIPTS, "replay_named.py"))
replay_named = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay_named)

FWD = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test")
ENTRY, CONT = os.path.join(FWD, "harvest_listen_v1_jump.py"), os.path.join(FWD, "harvest_listen_v1_cont.py")
H = (100, 100, 500)
FAM = ("crops", "basket", "futures")


class Watch:
    """Counts what the trader's scorecard does; changes nothing."""
    def __init__(self, pflip):
        self.pflip, self.tr, self.log = pflip, None, None
        self.heard, self.scored_entries, self.folds, self.bad_adds, self.adds = 0, 0, defaultdict(int), 0, 0
        self.entry_seen = defaultdict(int)
        self.eps = {}
        self.on = {}
        self.fold_state = []

    def tick(self, tr, ts, pos, last_mid, log):
        self.log = log
        if self.tr is None:
            self.tr = tr
            heard, fold, score = tr._heard, tr._fold, tr._score

            def w_heard(role, k, s, t, adds):
                n = len(adds)
                heard(role, k, s, t, adds)
                self.heard += 1
                new = adds[n:]
                self.adds += len(new)
                for i, v in new:
                    if abs(v - s * 0.4 * self.pflip) > 1e-12 or i < tr.pbase:
                        self.bad_adds += 1

            def w_fold(card, ep):
                self.folds[id(ep)] += 1
                self.eps[id(ep)] = ep                      # keep it alive so that ids stay unique
                self.fold_state.append((ep[1], ep[2]))
                fold(card, ep)

            def w_score(done, bbs, bas):
                for e in done:
                    self.entry_seen[id(e)] += 1
                    self.eps[id(e)] = e
                self.scored_entries += len(done)
                score(done, bbs, bas)

            tr._heard, tr._fold, tr._score = w_heard, w_fold, w_score
        t = ts // 100
        for name, role in tr.roles.items():
            if role[0] == 3:
                for f, card in role[1].items():
                    if card[7] and (name, f) not in self.on:
                        self.on[(name, f)] = t

    def done(self, d, pos, last_mid):
        cards = {}
        for name, role in self.tr.roles.items():
            if role[0] == 3:
                for f, card in role[1].items():
                    cards[(name, f)] = (card[0], card[1], card[2], card[3], sorted((round(e[0], 9), e[1], e[2]) for e in card[8]) if len(card) > 8 else None, card[6], card[7])
        left = sum(len(v) for v in self.tr.due.values())
        return dict(w_cards=cards, w_log=list(self.log), w_heard=self.heard, w_scored=self.scored_entries, w_left_due=left,
                    w_folds_max=max(self.folds.values(), default=0), w_folds=len(self.folds), w_bad_adds=self.bad_adds, w_adds=self.adds,
                    w_entry_twice=sum(v > 1 for v in self.entry_seen.values()), w_fold_states=sorted(set(self.fold_state)), w_on=dict(self.on),
                    w_syms=list(self.tr.syms))


def independent(day, log, syms, seeds):
    """Windowed episodes from the fill log and the price file. Returns {(name, f): (folded, sum, sumsq, scored, waiting)}."""
    bid, ask, _, _, names = read_book(day)
    col = {s: j for j, s in enumerate(names)}
    mid, half = (bid + ask) / 2, (ask - bid) / 2
    fills = defaultdict(list)
    for ts, sym, q, px, name in log:
        if name == "BOOK" or re.fullmatch(r"B\d+", name) or sym not in syms:
            continue
        tf, j = ts // 100, col[sym]
        if not (bid[tf, j] < px < ask[tf, j]) or tf + 1 > T - 1:      # heard on the next tick, if there is one
            continue
        f = 1 if sym == "VEGGIE_BASKET" else (2 if "_F" in sym else 0)
        s = 1 if q < 0 else -1                                        # our lot sold: the player bought
        fills[(name, f)].append((tf + 1, tf, j, s))
    out = {}
    for key, fs in fills.items():
        f = key[1]
        fs.sort(key=lambda x: x[0])
        eps, first = [], None
        for th, tf, j, s in fs:
            if first is None or th - first >= H[f]:
                eps.append([])
                first = th
            eps[-1].append((tf, j, s))
        e0, s1, s2, n0 = seeds.get(key, (0, 0.0, 0.0, 0))
        folded, tot, sq, scored, waiting = e0, s1, s2, n0, []
        for i, ep in enumerate(eps):
            vals = [s * (mid[tf + H[f], j] - mid[tf, j]) / half[tf, j] for tf, j, s in ep if tf + H[f] <= T - 1]
            pending = len(ep) - len(vals)
            scored += len(vals)
            closed = i < len(eps) - 1
            if closed and not pending:
                folded += 1
                tot += sum(vals)
                sq += sum(vals) ** 2
            else:
                waiting.append((round(sum(vals), 9), pending, closed))
        out[key] = (folded, tot, sq, scored, sorted(waiting), len(eps))
    return out


def run(label, path, day, over, seeds, pflip=1):
    r = replay_named.run(path, day, over, None, False, Watch(pflip))
    mine = independent(day, r["w_log"], set(r["w_syms"]), seeds)
    worst, mism = 0.0, []
    for key, c in r["w_cards"].items():
        m = mine.get(key)
        if m is None:
            mism.append((key, "no fills in the independent scorer"))
            continue
        if c[4] is None:
            continue
        ok = c[0] == m[0] and c[3] == m[3] and c[5] == m[5] and len(c[4]) == len(m[4]) and all(a[1:] == b[1:] and abs(a[0] - b[0]) < 1e-6 for a, b in zip(c[4], m[4]))
        worst = max(worst, abs(c[1] - m[1]), abs(c[2] - m[2]) / max(1.0, abs(m[2])))
        if not ok or abs(c[1] - m[1]) > 1e-6 or abs(c[2] - m[2]) > 1e-6 * max(1.0, abs(m[2])):
            mism.append((key, c[:4], m[:4], c[4], m[4]))
    for key in mine:
        if key not in r["w_cards"]:
            mism.append((key, "card missing in the trader"))
    print(f"{label:28s} day {day}: total {r['total']:10.1f} spot {r['spot']:9.1f} basket {r['basket']:9.1f} futures {r['futures']:9.1f} take lots {r['take_lots']:6d} ear lots {r['ear_lots']:6d}")
    print(f"    player fills heard {r['w_heard']}, outcomes read {r['w_scored']}, still due at the close {r['w_left_due']}, an outcome read twice {r['w_entry_twice']}; "
          f"episodes folded {r['w_folds']}, most folds of one episode {r['w_folds_max']}, states at the fold (due, closed) {r['w_fold_states']}")
    print(f"    adds from followed players {r['w_adds']}, of which not s x 0.4 x PFLIP on a player tally {r['w_bad_adds']}")
    print(f"    cards against the independent scorer: {len(r['w_cards'])} cards, {len(mism)} differ, largest difference in the sum {worst:.2e}")
    for m in mism[:6]:
        print("      ", m)
    print("    followed from: " + ", ".join(f"{n} {FAM[f]} {t}" for (n, f), t in sorted(r["w_on"].items(), key=lambda kv: kv[1])))
    return r


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    src = open(CONT).read()                                # the entry's own seeds, read from the file
    entry_seeds = eval(re.search(r"^SEEDS = (\{.*\})$", src, re.M).group(1))
    fam_ix = {n: i for i, n in enumerate(FAM)}
    here = os.path.join(SCRIPTS, "..", "results", "cont-seeds.json")
    t2_seeds = {(k.split("|")[0], fam_ix[k.split("|")[1]]): tuple(v) for k, v in json.load(open(here)).items()}
    over2 = (("SEEDS", repr(t2_seeds)),)

    print("== the author's four runs, with the scorecard watched and rebuilt independently")
    run("T1", CONT, 37, (), entry_seeds)
    run("T1", CONT, 38, (), entry_seeds)
    t2 = run("T2", CONT, 38, over2, t2_seeds)
    ctl = run("control (PFLIP=-1)", CONT, 38, over2 + (("PFLIP", "-1"),), t2_seeds, pflip=-1)

    print("== WINDOW=0 against the entry on the live days (fill logs)")
    for d in (37, 38):
        a = replay_named.run(ENTRY, d, (), f"{out}/entry_{d}.csv")
        b = replay_named.run(CONT, d, (("WINDOW", "0"),), f"{out}/cont_window0_{d}.csv")
        same = open(f"{out}/entry_{d}.csv").read() == open(f"{out}/cont_window0_{d}.csv").read()
        print(f"   day {d}: entry {a['total']:.1f}, variant with WINDOW=0 {b['total']:.1f}, fill logs equal: {same}")

    print("== diagnostic: seeds that count Day 37 once (Day 37 run from empty seeds, then Day 38)")
    r37 = run("Day 37 from empty seeds", CONT, 37, (("SEEDS", "{}"),), {})
    once = {}
    for key, c in r37["w_cards"].items():
        ready = [e for e in c[4] if not e[1]]
        e = c[0] + len(ready)
        if e >= 1:
            once[key] = (e, round(c[1] + sum(x[0] for x in ready), 4), round(c[2] + sum(x[0] ** 2 for x in ready), 4), c[3])
    print("   seeds:", {f"{k[0]}|{FAM[k[1]]}": v for k, v in sorted(once.items())})
    run("T2, Day 37 counted once", CONT, 38, (("SEEDS", repr(once)),), once)
    run("control, Day 37 counted once", CONT, 38, (("SEEDS", repr(once)), ("PFLIP", "-1")), once, pflip=-1)

    print("== diagnostic: the weight of a followed fill set to 0: the day with no player followed at all (the entry itself follows")
    print("   the three seeded basket players, so this is not the entry)")
    run("T2 with NEW_W=0", CONT, 38, over2 + (("NEW_W", "0.0"),), t2_seeds, pflip=0)
