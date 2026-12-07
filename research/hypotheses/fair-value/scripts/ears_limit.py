"""Section 15b: how do the one-lot quotes keep listening once we hold the limit? Variants fixed in the note before the run.

usage: ears_limit.py check   (engine check: the paper model through this engine must equal follow-per-day.csv)
       ears_limit.py         (writes ../results/ears-limit-by-day.csv, ears-limit-summary.csv)
       ears_limit.py refill  (section 16: refill delays and cooldowns on top of L1p; writes ../results/refill-*.csv)

Rule v0 with the ears made explicit. Every fill in the saved run of that day is treated as a taker arriving at our
one-lot quote on that side at that price. It is received (one lot, and heard) only if the quote could rest: the bid
needs position < limit, the ask position > -limit, and one fill per side, product and tick. Only received fills from
B45 and B47 reach the tallies. reserve = lots kept short of the limit by the follow orders. pay = when an ear fill
takes the position past limit - reserve, give that lot back at the bots' quote on the next tick.
"""
import sys

import numpy as np
import pandas as pd

import follow
from common import CROPS, FUT_LIM, LIM, RESULTS, col, futs

N, THR = follow.N, 0.5
A200, A1000 = 0.5 ** (1 / 200), 0.5 ** (1 / 1000)


def run(d, reserve=0, pay=False, ideal=False, count_ideal=False, band=0, pay_at_limit=False, refill=0, cool_trusted=0, cool_repeat=0, repeat_window=20):
    t, _ = follow.ears(d)
    syms, lim, fam, crop = [], {}, {}, {}
    for c in CROPS:
        syms.append(c); lim[c] = LIM[c]; fam[c] = "spot"; crop[c] = c
        for e, s in futs(d, c):
            crop[s] = c
            if e + 1 - d <= 1:
                fam[s] = "expiring"                       # not traded by the rule; its B47 fills still count, as in rule v0
                continue
            syms.append(s); lim[s] = FUT_LIM[c]; fam[s] = "futures"
    B = "VEGGIE_BASKET"
    syms.append(B); lim[B] = LIM[B]; fam[B] = "basket"; crop[B] = None
    bk = {s: [col(d, s, f).tolist() for f in ("b1", "a1", "bid_volume_1", "ask_volume_1")] for s in syms}
    mid = {s: col(d, s) for s in syms}
    by_tick = {}
    for tk, s, sd, pr, cp in zip(t["tick"], t["product"], t["side"], t["price"], t["counterparty"]):
        by_tick.setdefault(int(tk), []).append((s, int(sd), float(pr), cp))
    pos = {s: 0 for s in syms}; cash = {s: 0.0 for s in syms}
    A = {c: 0.0 for c in CROPS}; U = {c: 0.0 for c in CROPS}; Kb = 0.0
    pend = []                                              # trusted fills received last tick: (family, crop, side)
    st = dict(heard=0, missed=0, received=0, blocked=0, take_lots=0, giveback_lots=0, deaf_ticks=0, at_limit_ticks=0,
              ear_100_trusted=0.0, ear_100_others=0.0, pulled=0)
    off_until, last_hit = {}, {}                           # section 16: a quote pulled for a while after it is taken
    for i in range(N):
        for c in CROPS:
            A[c] *= A200; U[c] *= A1000
        Kb *= A200
        for f, c, sd in pend:
            if f == "spot": A[c] += sd
            elif f == "basket": Kb += sd
            else: U[c] += sd
        pend = []
        K = Kb + 0.5 * (A["CARROT"] + A["POTATO"] + A["BROCCOLI"])
        for s in syms:
            sc = A[s] if fam[s] == "spot" else K if fam[s] == "basket" else U[crop[s]]
            L, p = lim[s], pos[s]
            b, a, bv, av = bk[s][0][i], bk[s][1][i], bk[s][2][i], bk[s][3][i]
            tgt = None
            if sc >= THR: tgt = L - reserve
            elif sc <= -THR: tgt = -(L - reserve)
            if tgt is not None:
                if tgt > 0 and p < tgt and a == a and not (band and 0 < p and tgt - p <= band):
                    q = int(min(tgt - p, av)); pos[s] = p + q; cash[s] -= q * a; st["take_lots"] += q
                elif tgt < 0 and p > tgt and b == b and not (band and p < 0 and p - tgt <= band):
                    q = int(min(p - tgt, bv)); pos[s] = p - q; cash[s] += q * b; st["take_lots"] += q
            p = pos[s]
            keep = L - 1 if pay_at_limit else L - reserve  # pay_at_limit: only a position at the full limit is cut, to one short
            if pay and abs(p) > keep:                      # an ear fill pushed us past the reserve: hand the lot back
                if p > 0 and b == b:
                    q = int(min(p - keep, bv)); pos[s] = p - q; cash[s] += q * b; st["giveback_lots"] += q
                elif p < 0 and a == a:
                    q = int(min(-p - keep, av)); pos[s] = p + q; cash[s] -= q * a; st["giveback_lots"] += q
            if not ideal and abs(pos[s]) >= L:
                st["at_limit_ticks"] += 1
        seen = set()
        for s, sd, pr, cp in by_tick.get(i, ()):
            trusted = (cp == "B45" and fam.get(s) in ("spot", "basket")) or (cp == "B47" and fam.get(s) in ("futures", "expiring"))
            if ideal or fam.get(s) == "expiring":
                got = True
            elif s not in pos or (s, sd) in seen:
                got = False
            elif i <= off_until.get((s, sd), -1):          # the quote on that side is pulled
                got = False; st["pulled"] += 1
            else:                                          # sd = +1: the taker buys from our ask (we go one shorter)
                got = pos[s] > -lim[s] if sd > 0 else pos[s] < lim[s]
            if got:
                st["received"] += 1
                if (not ideal or count_ideal) and fam.get(s) != "expiring" and s in pos:   # count_ideal: benchmark, ear lots counted, limit ignored
                    seen.add((s, sd)); pos[s] -= sd; cash[s] += sd * pr
                    m = mid[s][min(i + 100, N - 1)]         # the one lot's own result 100 ticks later (for the report only)
                    if m == m:
                        st["ear_100_trusted" if trusted else "ear_100_others"] += -sd * (m - pr)
                    wait = refill
                    if cool_trusted and trusted:
                        wait = max(wait, cool_trusted)
                    prev = last_hit.get((s, sd))
                    if cool_repeat and prev and prev[0] == cp and i - prev[1] <= repeat_window:
                        wait = max(wait, cool_repeat)
                    last_hit[(s, sd)] = (cp, i)
                    if wait:
                        off_until[(s, sd)] = i + wait
                if trusted:
                    st["heard"] += 1
                    pend.append(("futures" if fam[s] in ("futures", "expiring") else fam[s], crop[s], sd))
            else:
                st["blocked"] += 1
                if trusted: st["missed"] += 1
    out = dict(day=d, spot=0.0, futures=0.0, basket=0.0)
    for s in syms:
        m = mid[s]
        v = cash[s] + pos[s] * follow.MARKS.get((d, s), m[~np.isnan(m)][-1])
        out[fam[s]] += v
    out["total"] = out["spot"] + out["futures"] + out["basket"]
    out.update(st)
    return out


VARIANTS = [
    ("P paper model: full limit, every fill heard, ear lots not counted (rule v0)", dict(ideal=True)),
    ("PE the same with the ear lots counted and no limit on them (added in section 16 to split the cost; not achievable)", dict(ideal=True, count_ideal=True)),
    ("L0 full limit, no reserve: an ear rests only where the limit allows", dict(reserve=0)),
    ("L1 one lot short, stay deaf on a side that fills up", dict(reserve=1)),
    ("L1p one lot short, pay the spread to get back to one short", dict(reserve=1, pay=True)),
    ("L2 two lots short, stay deaf", dict(reserve=2)),
    ("L2p two lots short, pay to get back", dict(reserve=2, pay=True)),
]

BASE = dict(reserve=1, pay=True)
REFILL = [
    ("R0 refill at once (the quote is back on the next tick; L1p of section 15)", dict(BASE)),
    ("R1 wait 1 tick before refilling", dict(BASE, refill=1)),
    ("R5 wait 5 ticks", dict(BASE, refill=5)),
    ("R20 wait 20 ticks", dict(BASE, refill=20)),
    ("C20 refill at once, but wait 20 ticks when the same name took that quote twice within 20 ticks", dict(BASE, cool_repeat=20)),
    ("C100 the same with a 100-tick wait", dict(BASE, cool_repeat=100)),
    ("T20 refill at once, but wait 20 ticks after a trusted name took it", dict(BASE, cool_trusted=20)),
    ("T200 the same with a 200-tick wait", dict(BASE, cool_trusted=200)),
    ("B1 one short, hand back only at the full limit, 2 lots of slack before buying back", dict(BASE, band=2)),
    ("B1w the same with 4 lots of slack", dict(BASE, band=4)),
    ("B2 target two short, hand back only at the full limit, 2 lots of slack", dict(reserve=2, pay=True, pay_at_limit=True, band=2)),
]

if __name__ == "__main__":
    if "refill" in sys.argv:
        days, rows, by = range(22, 37), [], {}
        for name, kw in REFILL:
            R = by[name] = pd.DataFrame([run(d, **kw) for d in days]).set_index("day")
            rows.append(dict(variant=name, total_22_29=round(R.loc[22:29, "total"].mean()), total_30_36=round(R.loc[30:36, "total"].mean()),
                             days_positive=int((R["total"] > 0).sum()), days_above_R0=int((R["total"] > by[REFILL[0][0]]["total"]).sum()),
                             trusted_heard=round(R["heard"].mean()), trusted_missed=round(R["missed"].mean()),
                             fills_received=round(R["received"].mean()), fills_skipped_while_pulled=round(R["pulled"].mean()),
                             ear_lots_vs_trusted_at_100=round(R["ear_100_trusted"].mean()), ear_lots_vs_others_at_100=round(R["ear_100_others"].mean()),
                             giveback_lots=round(R["giveback_lots"].mean())))
            print(rows[-1], flush=True)
        pd.DataFrame({k: v["total"].round(0) for k, v in by.items()}).to_csv(f"{RESULTS}/refill-by-day.csv")
        pd.DataFrame(rows).to_csv(f"{RESULTS}/refill-summary.csv", index=False)
        sys.exit()
    if "check" in sys.argv:
        ref = pd.read_csv(f"{RESULTS}/follow-per-day.csv").set_index("day")["total"]
        for d in (22, 29, 33):
            print(d, round(run(d, ideal=True)["total"]), round(ref.loc[d]))
        sys.exit()
    days, by = range(22, 37), {}
    for name, kw in VARIANTS:
        by[name] = pd.DataFrame([run(d, **kw) for d in days]).set_index("day")
        print(name, round(by[name].loc[22:29, "total"].mean()), round(by[name].loc[30:36, "total"].mean()), flush=True)
    pd.DataFrame({k: v["total"].round(0) for k, v in by.items()}).to_csv(f"{RESULTS}/ears-limit-by-day.csv")
    base, rows = by[VARIANTS[0][0]]["total"], []
    for name, _ in VARIANTS:
        R = by[name]
        rows.append(dict(variant=name, total_22_29=round(R.loc[22:29, "total"].mean()), total_30_36=round(R.loc[30:36, "total"].mean()),
                         spot=round(R["spot"].mean()), futures=round(R["futures"].mean()), basket=round(R["basket"].mean()),
                         days_positive=int((R["total"] > 0).sum()), worst_day=round(R["total"].min()),
                         trusted_heard=round(R["heard"].mean()), trusted_missed=round(R["missed"].mean()),
                         fills_received=round(R["received"].mean()), fills_blocked=round(R["blocked"].mean()),
                         take_lots=round(R["take_lots"].mean()), giveback_lots=round(R["giveback_lots"].mean()),
                         product_ticks_at_limit=round(R["at_limit_ticks"].mean())))
    S = pd.DataFrame(rows); S.to_csv(f"{RESULTS}/ears-limit-summary.csv", index=False)
    pd.set_option("display.width", 300); print(S.to_string(index=False))
