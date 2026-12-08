"""Review 5 (section 22): every number in the tables and sentences of "22 result", recomputed from the three per-day
files with code that shares nothing with exit_summary.py, and set beside the figure the note prints.

usage: check_tables.py            (reads ../../results/exits-live-{design,test,day37}.csv)
"""
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..", "..", "results")
A = pd.concat([pd.read_csv(f"{R}/exits-live-{x}.csv") for x in ("design", "test", "day37")])
assert len(A) == 27 * 16 and not A.duplicated(["THR", "exit", "day"]).any()
assert (A.refused == 0).all() and (A.errors == 0).all()
parts = A.pos_set + A.pos_held + A.spread + A["rest"] + A.mark - A.total
print(f"rows {len(A)}; five parts minus total: largest {parts.abs().max():.2f}; held_left + held_came minus pos_held: largest "
      f"{(A.held_left + A.held_came - A.pos_held).abs().max():.2f}; spot + basket + futures minus total: {(A.spot + A.basket + A.futures - A.total).abs().max():.2f}")


def v(thr, e, days, col="total"):
    g = A[(A.THR == thr) & (A.exit == e) & A.day.isin(days)].set_index("day")[col]
    assert len(g) == len(days)
    return g


D, T, B = range(22, 30), range(30, 37), range(22, 37)
u = {k: v(0.5, "none", d) for k, d in (("D", D), ("T", T), ("B", B))}
print(f"\nunit: design {u['D'].mean():,.1f}, test {u['T'].mean():,.1f}, all 15 {u['B'].mean():,.1f}; 97% line {0.97 * u['D'].mean():,.1f}; SD {u['B'].std():,.0f}; worst {u['B'].min():,.1f}")

# what the note prints: design, test, ahead, spread, exits, day 37
NOTE = {"none": (97663, 84091, None, 49634, 0, 5572), "out1": (57798, 44428, 0, 95418, 227, 1118), "out1/2": (82141, 67008, 1, 74274, 146, 3834),
        "out1/4": (91331, 77009, 3, 68046, 119, 9346), "out1/8": (93131, 79552, 3, 66041, 108, 7486), "clock100": (83408, 72401, 2, 63710, 69, -6321),
        "clock300": (91983, 79192, 3, 53944, 16, -7258), "clock1000": (94144, 85613, 6, 50016, 1.5, -13104), "clock3000": (97663, 84091, 0, 49634, 0, 5756)}
print("\nfirst table (THR 0.5): mine | the note")
for e, n in NOTE.items():
    d, t, b = v(0.5, e, D), v(0.5, e, T), v(0.5, e, B)
    diff = b - u["B"]
    row = (d.mean(), t.mean(), int((diff > 0).sum()), -v(0.5, e, B, "spread").mean(), v(0.5, e, B, "exits").mean(), v(0.5, e, [37]).iloc[0])
    off = [abs(x - y) for x, y in zip(row, n) if y is not None]
    print(f"  {e:10s} {row[0]:9,.1f} {row[1]:9,.1f}  {100 * row[0] / u['D'].mean():5.1f}% {100 * row[1] / u['T'].mean():5.1f}%  ahead {row[2]} behind {int((diff < 0).sum())} equal {int((diff == 0).sum())}"
          f"  spread {row[3]:9,.1f}  exits {row[4]:6.2f} (days with one: {int((v(0.5, e, B, 'exits') > 0).sum())})  day37 {row[5]:9,.1f} | {n}  largest gap {max(off):.1f}")
print("  exits on bot days, clock3000 at each threshold:", {thr: int(v(thr, "clock3000", B, "exits").sum()) for thr in (0.5, 1.2, 1.9)},
      "; clock3000 = unit on every bot-day column at 0.5:",
      bool((A[(A.THR == 0.5) & (A.exit == "clock3000") & (A.day <= 36)].drop(columns="exit").values == A[(A.THR == 0.5) & (A.exit == "none") & (A.day <= 36)].drop(columns="exit").values).all()))

print("\nsecond table (no exit, by threshold)")
for thr in (0.5, 1.2, 1.9):
    d, t = v(thr, "none", D).mean(), v(thr, "none", T).mean()
    print(f"  THR {thr}: {d:,.1f} {t:,.1f}  {100 * d / u['D'].mean():.1f}% {100 * t / u['T'].mean():.1f}%  lots {v(thr, 'none', B, 'take_lots').mean():,.1f}  spread {-v(thr, 'none', B, 'spread').mean():,.1f}"
          f"  day37 {v(thr, 'none', [37]).iloc[0]:,.1f}")
print("\n'with an exit added, the higher thresholds make at most ...' (note: 87,760 and 80,450 at 1.2; 69,715 and 65,257 at 1.9)")
for thr in (1.2, 1.9):
    ex = [e for e in NOTE if e != "none"]
    d = {e: v(thr, e, D).mean() for e in ex}
    t = {e: v(thr, e, T).mean() for e in ex}
    print(f"  THR {thr}: best on design {max(d, key=d.get)} {max(d.values()):,.1f}; best on test {max(t, key=t.get)} {max(t.values()):,.1f}; "
          f"out1/8 on test {t['out1/8']:,.1f}; exits above out1/8 on test: {[(e, round(x, 1)) for e, x in t.items() if x > t['out1/8']]}")
    print(f"           share of the unit, best of nine exits on design: {100 * max(max(d.values()), v(thr, 'none', D).mean()) / u['D'].mean():.1f}%")

print("\nwhat the money was made of (15 bot days)")
for thr, e in ((0.5, "none"), (0.5, "out1"), (0.5, "out1/8"), (0.5, "clock1000"), (1.2, "none")):
    print(f"  {thr} {e:10s} set {v(thr, e, B, 'pos_set').mean():10,.1f}  held {v(thr, e, B, 'pos_held').mean():9,.1f}  spread {v(thr, e, B, 'spread').mean():10,.1f}  rest {v(thr, e, B, 'rest').mean():9,.1f}"
          f"  mark {v(thr, e, B, 'mark').mean():8,.1f}  lots {v(thr, e, B, 'take_lots').mean():9,.1f}  total {v(thr, e, B).mean():10,.1f}")

print("\nsteadier? SD of the daily total over 15 bot days, worst day, and SD / mean")
for e in NOTE:
    b = v(0.5, e, B)
    print(f"  {e:10s} mean {b.mean():9,.1f}  SD {b.std():9,.1f}  worst {b.min():10,.1f}  SD/mean {b.std() / b.mean():.3f}  SD of (variant - unit) {(b - u['B']).std():9,.1f}")

print("\nthe noise check (unit, 15 bot days)")
for c in ("pos_held", "held_left", "held_came"):
    h = v(0.5, "none", B, c)
    print(f"  {c:9s} mean {h.mean():9,.1f}  SD {h.std():9,.1f}  SE {h.std() / np.sqrt(len(h)):8,.1f}  range {h.min():10,.1f} to {h.max():9,.1f}  negative on {int((h < 0).sum())} of {len(h)}"
          f"  t = {h.mean() / (h.std() / np.sqrt(len(h))):.2f}")
h = v(0.5, "none", B, "pos_held")
print(f"  Day 38's -36,474: {(-36474 - h.mean()) / h.std():.2f} SD from the mean of pos_held; lowest bot day {h.min():,.1f}; against held_left: "
      f"{(-36474 - v(0.5, 'none', B, 'held_left').mean()) / v(0.5, 'none', B, 'held_left').std():.2f} SD, lowest {v(0.5, 'none', B, 'held_left').min():,.1f}")
d37 = A[(A.day == 37)]
print(f"  Day 37 unit: held {v(0.5, 'none', [37], 'pos_held').iloc[0]}, left {v(0.5, 'none', [37], 'held_left').iloc[0]}, came {v(0.5, 'none', [37], 'held_came').iloc[0]}")
print(f"  Day 37, all 27: lowest {d37.total.min()} ({d37.loc[d37.total.idxmin(), 'THR']}, {d37.loc[d37.total.idxmin(), 'exit']}), highest {d37.total.max()}; "
      f"lowest at THR 0.5: {d37[d37.THR == 0.5].total.min()}")
print("  Day 37, variant minus unit by family (spot, basket, futures):")
for e in ("clock1000", "out1/4", "clock3000", "out1/8", "clock100"):
    x = A[(A.THR == 0.5) & (A.exit == e) & (A.day == 37)].iloc[0]
    y = A[(A.THR == 0.5) & (A.exit == "none") & (A.day == 37)].iloc[0]
    print(f"    {e:10s} {x.spot - y.spot:9,.1f} {x.basket - y.basket:9,.1f} {x.futures - y.futures:9,.1f}   total {x.total - y.total:9,.1f}")

print("\nsentences")
un = {c: v(0.5, "none", B, c).mean() for c in ("pos_set", "pos_held", "spread", "take_lots", "total")}
for name, (thr, e) in (("OUT 1", (0.5, "out1")), ("OUT 1/4", (0.5, "out1/4")), ("OUT 1/8", (0.5, "out1/8")), ("CLOCK 300", (0.5, "clock300")),
                       ("CLOCK 1000", (0.5, "clock1000")), ("THR 1.2 hold", (1.2, "none"))):
    x = {c: v(thr, e, B, c).mean() for c in un}
    dd = v(thr, e, B) - u["B"]
    print(f"  {name}: total minus the unit {dd.mean():+,.0f} a day, standard error {dd.std() / np.sqrt(len(dd)):,.0f}")
    print(f"  {name}: positions {x['pos_set'] + x['pos_held'] - un['pos_set'] - un['pos_held']:+,.0f} (set {x['pos_set'] - un['pos_set']:+,.0f}, held {x['pos_held'] - un['pos_held']:+,.0f}); "
          f"spread {x['spread'] - un['spread']:+,.0f}; lots {x['take_lots']:,.0f} against {un['take_lots']:,.0f}; total {x['total'] - un['total']:+,.0f} a day")
