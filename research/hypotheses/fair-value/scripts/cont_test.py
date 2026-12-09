"""Section 26: windowed player episodes on the scorecard (harvest_listen_v1_cont.py) against the entry.

usage: cont_test.py bots OUT_DIR     fill logs of the entry and the variant on days 22-36, compared (must be equal)
       cont_test.py live OUT_DIR     the entry, T1 (the entry's seeds) on Days 37 and 38, T2 (Day 38 with the
                                     scorecards carried from T1's Day 37 run) and the control (T2 with PFLIP = -1);
                                     writes cont-runs.csv, cont-followed.csv and cont-seeds.json into OUT_DIR
The test and its pass rule are in section 26 of the note, written before this script was run.
"""
import filecmp
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay_named  # noqa: E402

FWD = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test")
ENTRY, CONT = os.path.join(FWD, "harvest_listen_v1_jump.py"), os.path.join(FWD, "harvest_listen_v1_cont.py")
FAMILY = ("crops", "basket", "futures")
GROUP = ("CARROT", "POTATO", "BROCCOLI", "basket", "CARROT futures", "POTATO futures", "BROCCOLI futures")


class Probe:
    """Who is followed and from which tick, the scorecards at the close, and what the player-led stretches made."""
    def __init__(self):
        self.on, self.n, self.rows = {}, 0, []

    def tick(self, tr, ts, pos, last_mid, log):
        t = ts // 100
        for name, role in tr.roles.items():
            if role[0] == 3:
                for f, card in role[1].items():
                    if card[7] and (name, f) not in self.on:
                        self.on[(name, f)] = t
        led = set(tr.led)
        spread = [0.0] * 7
        lots = [0] * 7
        for _, s, q, px, name in log[self.n:]:
            k = tr.ix.get(s)
            if k is not None and name == "BOOK" and tr.grp[k] in led:
                spread[tr.grp[k]] += abs(q) * abs(last_mid[s] - px)
                lots[tr.grp[k]] += abs(q)
        self.n = len(log)
        self.rows.append((led, {s: pos.get(s, 0) for k, s in enumerate(tr.syms) if tr.grp[k] in led}, dict(last_mid), spread, lots, {s: tr.grp[tr.ix[s]] for s in tr.syms}))
        self.tr = tr

    def done(self, d, pos, last_mid):
        move, spread, lots, ticks = [0.0] * 7, [0.0] * 7, [0] * 7, [0] * 7
        for i, (led, p, mid, sp, lt, grp) in enumerate(self.rows):
            nxt = self.rows[i + 1][2] if i + 1 < len(self.rows) else mid
            for g in led:
                ticks[g] += 1
            for s, q in p.items():
                move[grp[s]] += q * (nxt.get(s, mid.get(s, 0.0)) - mid.get(s, 0.0))
            for g in range(7):
                spread[g] += sp[g]
                lots[g] += lt[g]
        cards = {}
        for name, role in self.tr.roles.items():
            if role[0] == 3:
                for f, card in role[1].items():
                    ready = [e for e in card[8] if not e[1]] if len(card) > 8 else []
                    cards[f"{name}|{f}"] = (card[0] + len(ready), card[1] + sum(e[0] for e in ready), card[2] + sum(e[0] ** 2 for e in ready), card[3], bool(card[7]))
        return dict(followed={f"{n}|{f}": t for (n, f), t in self.on.items()}, cards=cards,
                    led=[dict(group=GROUP[g], ticks=ticks[g], lots_taken=lots[g], moves=round(move[g], 1), spread=round(spread[g], 1)) for g in range(7) if ticks[g]])


def one(job):
    label, path, d, over, fills, probe = job
    r = replay_named.run(path, d, over, fills, False, Probe() if probe else None)
    r["label"] = label
    return r


def bots(out):
    os.makedirs(out, exist_ok=True)
    jobs = [(n, p, d, (), f"{out}/{n}_{d}.csv", False) for d in range(22, 37) for n, p in (("entry", ENTRY), ("cont", CONT))]
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(one, jobs))
    same = [filecmp.cmp(f"{out}/entry_{d}.csv", f"{out}/cont_{d}.csv", shallow=False) for d in range(22, 37)]
    print("days with equal fill logs:", sum(same), "of", len(same))
    print(pd.DataFrame([dict(day=r["day"], label=r["label"], total=round(r["total"], 1)) for r in R]).pivot(index="day", columns="label", values="total").to_string())


def live(out):
    os.makedirs(out, exist_ok=True)
    first = [("entry", ENTRY, 37, (), None, False), ("entry", ENTRY, 38, (), None, False), ("T1", CONT, 37, (), None, True), ("T1", CONT, 38, (), None, True)]
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(one, first))
    t1 = next(r for r in R if r["label"] == "T1" and r["day"] == 37)
    seeds = {}
    for key, (e, s1, s2, n, on) in t1["cards"].items():
        name, f = key.split("|")
        if e >= 1:
            seeds[(name, int(f))] = (int(e), round(float(s1), 4), round(float(s2), 4), int(n))
    over = (("SEEDS", repr(seeds)),)
    second = [("T2", CONT, 38, over, None, True), ("control", CONT, 38, over + (("PFLIP", "-1"),), None, True)]
    with ProcessPoolExecutor(2) as ex:
        R += list(ex.map(one, second))
    rows, fol = [], []
    for r in R:
        rows.append(dict(run=r["label"], day=r["day"], total=round(r["total"], 1), spot=round(r["spot"], 1), basket=round(r["basket"], 1), futures=round(r["futures"], 1),
                         take_lots=r["take_lots"], ear_lots=r["ear_lots"], errors=r["errors"], cpu_us=r["cpu_us"]))
        for key, t in r.get("followed", {}).items():
            name, f = key.split("|")
            fol.append(dict(run=r["label"], day=r["day"], player=name, family=FAMILY[int(f)], followed_from_tick=t, still_followed_at_close=r["cards"][key][4]))
        for g in r.get("led", []):
            fol.append(dict(run=r["label"], day=r["day"], player="(stretches a player led)", family=g["group"], ticks=g["ticks"], lots_taken=g["lots_taken"], moves=g["moves"], spread=g["spread"]))
    pd.DataFrame(rows).to_csv(f"{out}/cont-runs.csv", index=False)
    pd.DataFrame(fol).to_csv(f"{out}/cont-followed.csv", index=False)
    json.dump({f"{k[0]}|{FAMILY[k[1]]}": v for k, v in seeds.items()}, open(f"{out}/cont-seeds.json", "w"), indent=1)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).to_string())
    print(pd.DataFrame(fol).to_string())
    print(json.dumps({f"{k[0]}|{FAMILY[k[1]]}": v for k, v in seeds.items()}))
    for r in R:
        if "cards" in r:
            print(r["label"], r["day"], {k: (v[0], round(v[1], 1), round(v[2], 1), v[3], v[4]) for k, v in r["cards"].items()})


if __name__ == "__main__":
    {"bots": bots, "live": live}[sys.argv[1]](sys.argv[2])
