"""Review 9, item 2: rebuild results/patient-replay.csv from the reviewer's reruns of replay_named.py and compare.

usage: check_replay.py ENTRY.csv ON.csv OFF.csv ENTRY_FILLS_DIR ON_FILLS_DIR OFF_FILLS_DIR
A rerun of the author's code, not an independent calculation. Prints the largest difference per column.
"""
import filecmp
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(HERE, "..", "..", "results", "patient-replay.csv")
e, on, off = (pd.read_csv(p).set_index("day") for p in sys.argv[1:4])
ed, od, fd = sys.argv[4:7]
pub = pd.read_csv(PUB).set_index("day")


def lots(folder, d):
    f = pd.read_csv(f"{folder}/day_{d}.csv", sep=";")
    book = f.counterparty == "BOOK"
    return int(f.quantity[book].abs().sum()), int(f.quantity[~book].abs().sum())


mine = pd.DataFrame(dict(entry=e.total, patient=on.total, diff=(on.total - e.total).round(1),
                         spot=on.spot - e.spot, basket=on.basket - e.basket, futures=on.futures - e.futures,
                         entry_heard=e.heard, patient_heard=on.heard))
for d in mine.index:
    mine.loc[d, ["entry_lots_taken", "entry_resting_lots"]] = lots(ed, d)
    mine.loc[d, ["patient_lots_taken", "patient_resting_lots"]] = lots(od, d)
print("largest absolute difference from the published table, per column:")
print((mine[pub.columns] - pub).abs().max().round(2).to_string())
print("PATIENT=0 fill logs byte-equal to the entry's:", sum(filecmp.cmp(f"{ed}/day_{d}.csv", f"{fd}/day_{d}.csv", shallow=False) for d in mine.index), "of", len(mine))
print("PATIENT=0 totals equal:", bool((off.total == e.total).all()), "; refused", int(on.refused.sum()), int(e.refused.sum()), "; errors", int(on.errors.sum()), "; self-cross", int(on.self_cross.sum()), int(e.self_cross.sum()))
print("cpu us a call (mean of days): entry %.1f, patient %.1f, PATIENT=0 %.1f" % (e.cpu_us.mean(), on.cpu_us.mean(), off.cpu_us.mean()))
for name, sl in (("22-29", slice(22, 29)), ("30-36", slice(30, 36)), ("22-36", slice(22, 36)), ("37", slice(37, 37)), ("38", slice(38, 38))):
    g = mine.loc[sl]
    print(f"days {name}: entry {g.entry.mean():,.0f} patient {g.patient.mean():,.0f} diff {g['diff'].mean():+,.0f} ahead {int((g['diff'] > 0).sum())} of {len(g)}"
          f"  spot {g.spot.mean():+,.0f} basket {g.basket.mean():+,.0f} futures {g.futures.mean():+,.0f}"
          f"  lots taken {g.entry_lots_taken.mean():,.0f} -> {g.patient_lots_taken.mean():,.0f}  resting {g.entry_resting_lots.mean():,.0f} -> {g.patient_resting_lots.mean():,.0f}  heard {g.entry_heard.mean():.0f} -> {g.patient_heard.mean():.0f}")
