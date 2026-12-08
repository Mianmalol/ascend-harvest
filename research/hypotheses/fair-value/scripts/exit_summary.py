"""Section 22: the summary table of the exit study, from exit_study.py's per-day files.

usage: exit_summary.py DESIGN.csv TEST.csv [DAY37.csv] [--out results/exits-live-summary.csv]

One row per variant: mean daily total on days 22-29 and 30-36 and its share of the unit's ("0.5,none"), days ahead
of and behind the unit, the spread of daily totals, the worst day, the parts of the total (means over the bot days
given), and the Day 37 replay. Then the pre-registered pick (step 1), the higher thresholds (step 2), mark X1, and
the unit's held-position result by day (the noise check).
"""
import argparse

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="+")
ap.add_argument("--out")
a = ap.parse_args()
A = pd.concat([pd.read_csv(f) for f in a.files])
bot, live = A[A.day <= 36], A[A.day == 37]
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
             spread=g.spread.mean(), rest=g["rest"].mean(), take_lots=g.take_lots.mean(), exits=g.exits.mean(),
             stale_mln=g.stale.loc[design].mean() / 1e6)
    lv = live[(live.THR == thr) & (live.exit == e)]
    if len(lv):
        r.update(day37=lv.total.iloc[0], day37_held=lv.pos_held.iloc[0], day37_spread=lv.spread.iloc[0], day37_exits=lv.exits.iloc[0])
    rows.append(r)
S = pd.DataFrame(rows).round(1)
pd.set_option("display.width", 280)
print(S.to_string(index=False))
if a.out:
    S.to_csv(a.out, index=False)

base = S[S.THR == 0.5]
keep = base[(base.exit != "none") & (base.design_share >= 97)]
print("\nstep 1: exits at THR 0.5 keeping 97% on the design days:", ", ".join(keep.exit) or "none")
if len(keep):
    pick = keep.sort_values("stale_mln").iloc[0]
    print(f"  pick: {pick.exit} (stale exposure {pick.stale_mln} mln lot-ticks; unit {base[base.exit == 'none'].stale_mln.iloc[0]}); "
          f"sent flat {pick.exits} times a day")
    if test:
        print(f"  X1: {pick.test:,.0f} against {base[base.exit == 'none'].test.iloc[0]:,.0f} on the test days = {pick.test_share}% (needs 95)")
for thr in sorted(set(S.THR) - {0.5}):
    best = S[S.THR == thr].sort_values("design").iloc[-1]
    print(f"step 2: THR {thr} best on the design days: {best.exit} {best.design:,.0f} = {best.design_share}% (needs 97)")
h = unit[["pos_held", "held_left", "held_came"]]
print("\nthe unit's held-position result by bot day:")
print(h.round(0).T.to_string())
for c in h:
    print(f"  {c}: mean {h[c].mean():,.0f}, SD {h[c].std():,.0f}, range {h[c].min():,.0f} to {h[c].max():,.0f}, negative on {int((h[c] < 0).sum())} of {len(h)}")
print(f"  Day 38's -36,474 is {(-36474 - h.pos_held.mean()) / h.pos_held.std():.1f} SD from the bot-day mean")
