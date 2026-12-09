"""Review 9, item 1: run twin.py through the author's replay harness and report.

usage: run_twin.py [--days 22-38] [--fuzz SEED ...] [--out FILE.csv]
Without --fuzz: the real days; the candidate's fills must equal those of replay_named.py on the candidate alone (pass
--fills-check DIR with its --fills directory). With --fuzz: the same days with perturbed books and positions.
Prints every disagreement between the candidate and the reviewer's statement of the rule, and the waits observed.
"""
import argparse
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import replay_named  # noqa: E402

TWIN = os.path.join(HERE, "twin.py")


class Probe:
    def tick(self, tr, ts, pos, last_mid, log):
        self.tr = tr

    def done(self, d, pos, last_mid):
        tr = self.tr
        return dict(stat=dict(tr.stat), waits=dict(tr.waits), ends=dict(tr.ends), bad=tr.bad, skips=tr.skips)


def one(job):
    d, seed, fills = job
    r = replay_named.run(TWIN, d, (("FUZZ", str(seed)),), fills, False, Probe())
    return d, seed, r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-38")
    ap.add_argument("--fuzz", type=int, nargs="*", default=[0])
    ap.add_argument("--fills-check")
    ap.add_argument("--out")
    a = ap.parse_args()
    lo, _, hi = a.days.partition("-")
    days = range(int(lo), int(hi or lo) + 1)
    os.makedirs("/tmp/review9/twin", exist_ok=True)
    jobs = [(d, s, f"/tmp/review9/twin/day_{d}.csv" if not s else None) for s in a.fuzz for d in days]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(one, jobs))
    stat, waits, ends, nbad, rows = Counter(), Counter(), Counter(), 0, []
    for d, seed, r in res:
        stat.update(r["stat"]); waits.update(r["waits"]); ends.update(r["ends"])
        nbad += len(r["bad"])
        for b in r["bad"][:5]:
            print("DISAGREEMENT day", d, "seed", seed, b)
        rows += [(d, seed) + s for s in r["skips"]]
        if r["errors"]:
            print("errors", d, seed, r["errors"])
        if not seed and a.fills_check:
            same = open(f"/tmp/review9/twin/day_{d}.csv").read() == open(f"{a.fills_check}/day_{d}.csv").read()
            if not same:
                print("day", d, "the twin's fills differ from the candidate's own replay")
    n = len(res)
    print(f"{n} day-runs, seeds {a.fuzz}: disagreements with the oracle or the exchange's rules: {nbad}")
    for k, v in sorted(stat.items()):
        print(f"  {k}: {v:,} ({v / n:,.1f} a day)")
    tot = sum(waits.values())
    print("  stretches of skipped ticks by length:", {k: waits[k] for k in sorted(waits)}, "longest", max(waits, default=0), "of", tot)
    print("  how they end:", dict(ends))
    S = pd.DataFrame(rows, columns=["day", "seed", "tick", "product", "group", "side", "direction", "ticks_into_run"])
    if len(S):
        print("  skipped ticks by ticks into the run:", S.ticks_into_run.value_counts().sort_index().to_dict())
        print("  skipped ticks by the group's side (2 = going home after a player or a jump):", S.side.value_counts().to_dict())
        print("  skipped ticks by group:", S.group.value_counts().sort_index().to_dict())
    if a.out:
        S.to_csv(a.out, index=False)
