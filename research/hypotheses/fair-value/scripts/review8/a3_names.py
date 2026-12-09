"""Review 8, items A3 and A4: the named players from our own fills, and "with a take" in the crops.

usage: python3 -I a3_names.py OUT_DIR
Independent of makers_takers.py. For each day and player (the non-SUBMISSION side of a fill of ours, names that are
not B<digits>):
  lots with us; the share where the player crossed the mid (bought above / sold below the bots' mid of that tick);
  for those lots: what it paid a lot against the mid, its result a lot 100 and 500 ticks later (mid then - price,
  signed its way), the mid's move its way over the 100 ticks before;
  "with a take": the share of those lots on ticks where the tape without our fills shows a print at or through the
  bots' best quote in the same product and the same direction.
A4: the same share by family, the baseline over all (tick, product, direction) cells, and three other baselines:
  cells where we were filled by a named bot; cells where anything printed inside the spread; and the player's own
  crop ticks shifted by 1..50 ticks (is a take at the bots more common around its fills than elsewhere?).
Also a previous-tick-mid variant of "crossed the mid" for A2.
"""
import csv
import os
import re
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import T, family, paths, read_book, read_trades, without_ours

PLAYERS = ("Attis", "Susie", "Thomas", "Frank", "Buju", "Arien")
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rows, fam_rows = [], []
for day in (37, 38):
    bid, ask, _, _, syms = read_book(day)
    mid = (bid + ask) / 2
    col = {s: j for j, s in enumerate(syms)}
    tape = read_trades(paths(day)["trades"])
    ours = read_trades(paths(day)["my_trades"])
    rest, _ = without_ours(tape, ours)
    # takes at the bots' quotes on the rest of the tape: (tick, symbol, direction of the taker)
    takes = set()
    inside_cells = set()
    for p in rest:
        j, t = col[p["symbol"]], p["tick"]
        if p["price"] >= ask[t, j]:
            takes.add((t, p["symbol"], 1))
        elif p["price"] <= bid[t, j]:
            takes.add((t, p["symbol"], -1))
        else:
            sd = np.sign(p["price"] - mid[t, j])
            if sd:
                inside_cells.add((t, p["symbol"], int(sd)))
    # baseline over all cells
    cells = defaultdict(int)
    hit = defaultdict(int)
    for s in syms:
        cells[family(s)] += 2 * T
    for (t, s, d) in takes:
        hit[family(s)] += 1
    base = {f: hit[f] / cells[f] for f in cells}
    ins_hit = defaultdict(lambda: [0, 0])
    for c in inside_cells:
        ins_hit[family(c[1])][0] += 1
        ins_hit[family(c[1])][1] += c in takes
    print(f"day {day}: share of (tick, product, direction) cells with a take at the bots: " + ", ".join(f"{f} {base[f]:.1%}" for f in sorted(base)))
    print(f"         the same over cells with a print inside the spread in that direction: " + ", ".join(f"{f} {v[1] / v[0]:.1%} of {v[0]}" for f, v in sorted(ins_hit.items())))
    names = sorted({(o["seller"] if o["buyer"] == "SUBMISSION" else o["buyer"]) for o in ours})
    people = [n for n in names if not re.fullmatch(r"B\d+", n)]
    print(f"         counterparties that are not B<nn>: {people}")
    F = defaultdict(list)
    for o in ours:
        we_buy = o["buyer"] == "SUBMISSION"
        name = o["seller"] if we_buy else o["buyer"]
        s = -1 if we_buy else 1                                  # the counterparty's direction
        t, j = o["tick"], col[o["symbol"]]
        m = mid[t, j]
        mp = mid[max(t - 1, 0), j]
        F[name].append(dict(t=t, sym=o["symbol"], fam=family(o["symbol"]), s=s, q=o["qty"], px=o["price"],
                            crossed=s * (o["price"] - m) > 0, earned=s * (o["price"] - m) < 0, crossed_prev=s * (o["price"] - mp) > 0,
                            paid=s * (o["price"] - m), r100=s * (mid[min(t + 100, T - 1), j] - o["price"]), r500=s * (mid[min(t + 500, T - 1), j] - o["price"]),
                            rclose=s * (mid[T - 1, j] - o["price"]),
                            before=s * (m - mid[max(t - 100, 0), j]), take=(t, o["symbol"], s) in takes,
                            at_bots=(o["price"] >= ask[t, j]) or (o["price"] <= bid[t, j]), bb=bid[t, j], ba=ask[t, j]))

    def w(fs, key):
        q = sum(f["q"] for f in fs)
        return sum(f["q"] * f[key] for f in fs) / q if q else float("nan")

    for name in [n for n in PLAYERS if n in F] + [n for n in people if n not in PLAYERS]:
        fs = F[name]
        lots = sum(f["q"] for f in fs)
        cr = [f for f in fs if f["crossed"]]
        er = [f for f in fs if f["earned"]]
        r = dict(day=day, name=name, fills=len(fs), lots=lots, crossed_share=sum(f["q"] for f in cr) / lots,
                 crossed_share_prev_mid=sum(f["q"] for f in fs if f["crossed_prev"]) / lots,
                 crossed_lots=sum(f["q"] for f in cr), paid_a_lot=w(cr, "paid"), r100=w(cr, "r100"), r500=w(cr, "r500"), rclose=w(cr, "rclose"),
                 before100=w(cr, "before"), with_take=w(cr, "take"), earned_lots=sum(f["q"] for f in er), earned_edge=-w(er, "paid") if er else float("nan"),
                 earned_r500=w(er, "r500") if er else float("nan"), at_mid_lots=lots - sum(f["q"] for f in cr) - sum(f["q"] for f in er),
                 r500_prev_mid_class=w([f for f in fs if f["crossed_prev"]], "r500"))
        rows.append(r)
        for fam in ("basket", "crops", "futures", "options"):
            c = [f for f in cr if f["fam"] == fam]
            if not c:
                continue
            one = [f for f in c if f["q"] == 1]
            # the player's own ticks shifted: is a take at the bots as common a few ticks away?
            sh = []
            for k in list(range(-50, 0)) + list(range(1, 51)):
                sh.append(np.mean([((f["t"] + k), f["sym"], f["s"]) in takes for f in c]))
            fam_rows.append(dict(day=day, name=name, family=fam, crossed_lots=sum(f["q"] for f in c), fills=len(c), with_take=w(c, "take"),
                                 one_lot_fills=len(one), one_lot_with_take=np.mean([f["take"] for f in one]) if one else float("nan"),
                                 baseline_all_cells=base[fam], same_cells_shifted_1_to_50_ticks=float(np.mean(sh)),
                                 filled_at_or_through_bots_quote_lots=sum(f["q"] for f in c if f["at_bots"]),
                                 with_take_excluding_at_bots=w([f for f in c if not f["at_bots"]], "take") if any(not f["at_bots"] for f in c) else float("nan")))
    # bots as counterparties in crops: how often do THEY come with a take at the bots on the rest of the tape?
    bots = [f for n, fs in F.items() if re.fullmatch(r"B\d+", n) for f in fs if f["crossed"]]
    for fam in ("basket", "crops", "futures", "options"):
        c = [f for f in bots if f["fam"] == fam]
        if c:
            fam_rows.append(dict(day=day, name="all named bots", family=fam, crossed_lots=sum(f["q"] for f in c), fills=len(c), with_take=w(c, "take"),
                                 baseline_all_cells=base[fam]))


def write(path, rs):
    keys = []
    for r in rs:
        for c in r:
            if c not in keys:
                keys.append(c)
    with open(path, "w", newline="") as f:
        wr = csv.DictWriter(f, keys)
        wr.writeheader()
        for r in rs:
            wr.writerow({c: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for c, v in r.items()})


write(f"{out}/a3_names.csv", rows)
write(f"{out}/a3_names_by_family.csv", fam_rows)
print()
print("day name    lots  crossed (prev mid)  paid   r100   r500  rclose before take | earned lots edge r500 | at mid")
for r in rows:
    print(f"{r['day']} {r['name']:7s} {r['lots']:5d}  {r['crossed_share']:.1%} ({r['crossed_share_prev_mid']:.1%})  {r['paid_a_lot']:5.2f} {r['r100']:+6.2f} {r['r500']:+6.2f} {r['rclose']:+7.2f} "
          f"{r['before100']:+5.1f} {r['with_take']:.0%} | {r['earned_lots']:4d} {r['earned_edge']:+5.2f} {r['earned_r500']:+6.2f} | {r['at_mid_lots']}")
print()
for r in fam_rows:
    print("  ".join(f"{k}={round(float(v), 3) if isinstance(v, (float, np.floating)) else v}" for k, v in r.items()))
