"""Section 22: the summary table of the exit study, from exit_study.py's per-day files.

usage: exit_summary.py DESIGN.csv TEST.csv [DAY37.csv] [DAY38.csv] [--out results/exits-live-summary.csv]

One row per variant: mean daily total on days 22-29 and 30-36 and its share of the unit's ("0.5,none"), days ahead
of and behind the unit, the spread of daily totals, the worst day, the parts of the total (means over the bot days
given), and the replay of each live day given (37, 38). Then the pre-registered pick (step 1), the higher thresholds
(step 2), marks X1 and X4, and the unit's held-position result by day with its four-way split (the noise check).
"""
import argparse

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="+")
ap.add_argument("--out")
a = ap.parse_args()
A = pd.concat([pd.read_csv(f) for f in a.files])
bot, live = A[A.day <= 36], A[A.day > 36]
live_days = sorted(set(live.day))
unit = bot[(bot.THR == 0.5) & (bot.exit == "none")].set_index("day")
design, test = [d for d in unit.index if d <= 29], [d for d in unit.index if d >= 30]
rows = []
for (thr, e), g in bot.groupby(["THR", "exit"], sort=False):
    g = g.set_index("day")
    diff = g.total - unit.total
    r = dict(THR=thr, exit=e, design=g.total.loc[design].mean(), test=g.total.loc[test].mean() if test else float("nan"))
    r["design_share"] = 100 * r["design"] / unit.total.loc[design].mean()
    r["test_share"] = 100 * r["test"] / unit.total.loc[test].mean() if test else float("nan")
    r.update(ahead=int((diff > 0).sum()), behind=int((diff < 0).sum()), sd=g.total.std(), worst=g.total.min(),
             pos_set=g.pos_set.mean(), pos_held=g.pos_held.mean(), held_left=g.held_left.mean(), held_came=g.held_came.mean(),
             left_early=g.left_early.mean(), left_late=g.left_late.mean(), came_rest=g.came_rest.mean(), came_take=g.came_take.mean(),
             diff=diff.mean(), diff_se=diff.std() / len(diff) ** 0.5, equal=int((diff == 0).sum()),
             spread=g.spread.mean(), rest=g["rest"].mean(), take_lots=g.take_lots.mean(), exits=g.exits.mean(),
             stale_mln=g.stale.loc[design].mean() / 1e6)
    for ld in live_days:
        lv = live[(live.THR == thr) & (live.exit == e) & (live.day == ld)]
        if len(lv):
            r.update({f"day{ld}": lv.total.iloc[0], f"day{ld}_held": lv.pos_held.iloc[0], f"day{ld}_spread": lv.spread.iloc[0],
                      f"day{ld}_exits": lv.exits.iloc[0]})
    rows.append(r)
S = pd.DataFrame(rows)                                    # the rules below are applied to unrounded values
pd.set_option("display.width", 320)
print(S.round(1).to_string(index=False))
if a.out:
    S.round(1).to_csv(a.out, index=False)

base = S[S.THR == 0.5]
keep = base[(base.exit != "none") & (base.design_share >= 97)]
print("\nstep 1: exits at THR 0.5 keeping 97% on the design days:", ", ".join(keep.exit) or "none")
if len(keep):
    pick = keep.sort_values("stale_mln").iloc[0]
    print(f"  pick: {pick.exit} (stale exposure {pick.stale_mln:.3f} mln lot-ticks; unit {base[base.exit == 'none'].stale_mln.iloc[0]:.3f}); "
          f"sent flat {pick.exits:.1f} times a day")
    if test:
        print(f"  X1: {pick.test:,.0f} against {base[base.exit == 'none'].test.iloc[0]:,.0f} on the test days = {pick.test_share:.1f}% (needs 95)")
    for ld, need in ((37, -2000), (38, 10000)):
        if f"day{ld}" in S:
            gap = pick[f"day{ld}"] - base[base.exit == "none"][f"day{ld}"].iloc[0]
            print(f"  X4, Day {ld}: {gap:+,.0f} against the unit (needs {need:+,}): {'met' if gap >= need else 'missed'}")
for thr in sorted(set(S.THR) - {0.5}):
    best = S[S.THR == thr].sort_values("design").iloc[-1]
    print(f"step 2: THR {thr} best on the design days: {best.exit} {best.design:,.0f} = {best.design_share:.1f}% (needs 97)")
h = unit[["pos_held", "held_left", "left_early", "left_late", "held_came", "came_rest", "came_take"]]
print("\nthe unit's held-position result by bot day:")
print(h.round(0).T.to_string())
for c in h:
    print(f"  {c}: mean {h[c].mean():,.0f}, SD {h[c].std():,.0f}, standard error {h[c].std() / len(h) ** 0.5:,.0f}, range {h[c].min():,.0f} to {h[c].max():,.0f}, "
          f"negative on {int((h[c] < 0).sum())} of {len(h)}; days 22-29 {h[c].loc[design].mean():,.0f}" + (f", days 30-36 {h[c].loc[test].mean():,.0f}" if test else ""))
print(f"  Day 38's -36,474 is {(-36474 - h.pos_held.mean()) / h.pos_held.std():.1f} SD from the bot-day mean")
lu = live[(live.THR == 0.5) & (live.exit == "none")].set_index("day")
if len(lu):
    print("\nthe unit on the live days:")
    print(lu[["total", "pos_set", "pos_held", "left_early", "left_late", "came_rest", "came_take", "spread", "rest", "take_lots", "ear_fills", "heard"]].round(0).T.to_string())
    print("\nresting-quote lots while no side was set, hold at each threshold (bot-day mean, then each live day):")
    for thr in sorted(set(A.THR)):
        g = A[(A.THR == thr) & (A.exit == "none")].set_index("day")
        print(f"  THR {thr}: {g.came_rest.loc[:36].mean():,.0f}; " + "; ".join(f"Day {ld} {g.came_rest.loc[ld]:,.0f}" for ld in live_days))
