"""Section 13: Marco's weighted confidence, on bot days 22-36. Variants and pass rule fixed in the note before the run.

usage: weights.py check      (engine check only: rule v0 through this script's engine must equal follow-per-day.csv)
       weights.py            (writes ../results/weights-by-day.csv, weights-summary.csv, weights-agreement.csv)

Confidence for a product = sum over trusted names of weight x that name's fading tally of fill sides on our quotes.
Orders, timing and marks are follow.py's: act one tick after the fill, take the bots' best quote up to the size shown,
futures at the exchange's close marks. Weights come from days 22-29 only (results/horizons.csv), so days 30-36 check them.
"""
import sys

import numpy as np
import pandas as pd

import follow
from common import CROPS, FUT_LIM, LIM, RESULTS, col, futs

N, THR = follow.N, 0.5
STOP = {"B45": 200, "B16": 100, "B04": 50, "B29": 20}                 # each bot's own stopping tick (section 3)
_h = pd.read_csv(f"{RESULTS}/horizons.csv")
_h = _h[(_h.days == "22-29") & (_h.kind == "spot")]
LEAD = {b: float(_h[(_h.bot == b) & (_h.horizon == s)]["mean"].iloc[0]) for b, s in STOP.items()}
W_LEAD = {b: LEAD[b] / LEAD["B45"] for b in STOP}                     # B45 = 1


def tallies(d, voices, late=1):
    """voices: name -> weight. Returns per-name tallies too, for the agreement gate."""
    t, _ = follow.ears(d)
    A = {c: np.zeros(N) for c in CROPS}
    K, per = np.zeros(N), {}
    for name, w in voices.items():
        g = t[t.counterparty == name]
        per[name] = {}
        for c in CROPS:
            x = follow.decay_sum(g[g["product"] == c]["tick"], g[g["product"] == c]["side"], STOP[name], late)
            A[c] += w * x; per[name][c] = x
        b = g[g["product"] == "VEGGIE_BASKET"]
        x = follow.decay_sum(b["tick"], b["side"], STOP[name], late)
        K += w * x; per[name]["VEGGIE_BASKET"] = x + 0.5 * sum(per[name][c] for c in CROPS)
    K = K + 0.5 * sum(A.values())
    g = t[t.counterparty == "B47"]
    U = {c: follow.decay_sum(g[g["product"].str.startswith(c + "_F")]["tick"], g[g["product"].str.startswith(c + "_F")]["side"], 1000, late) for c in CROPS}
    return A, U, K, per


def all_in(s, limit):                       # rule v0: full limit beyond the threshold, otherwise keep the position held
    return np.where(s >= THR, limit, np.where(s <= -THR, -limit, np.nan))


def ratchet(s, limit, full):                # scale in as the tally grows; below the threshold keep the position held
    out, sign, m = np.full(N, np.nan), 0, 0.0
    for i in range(N):
        if abs(s[i]) >= THR:
            sg, want = (1 if s[i] > 0 else -1), min(1.0, abs(s[i]) / full)
            if sg != sign:
                sign, m = sg, want
            else:
                m = max(m, want)
            out[i] = sign * round(limit * m)
    return out


def proportional(s, limit, full):           # position follows the tally up and down
    return np.round(limit * np.clip(s / full, -1, 1))


def agree(xs, limit, g=0.25):               # full limit only while every voice's own tally is beyond g on the same side
    lo, hi = np.min(xs, axis=0), np.max(xs, axis=0)
    return np.where(lo >= g, limit, np.where(hi <= -g, -limit, np.nan))


def trade(d, sym, tgt):
    b, a, m = col(d, sym, "b1"), col(d, sym, "a1"), col(d, sym)
    bv, av = col(d, sym, "bid_volume_1"), col(d, sym, "ask_volume_1")
    pos, cash, lots = 0, 0.0, 0
    for i in range(N):                      # a NaN target means: keep the position held (both comparisons are False)
        if tgt[i] > pos and not np.isnan(a[i]):
            q = int(min(tgt[i] - pos, av[i])); pos += q; cash -= q * a[i]; lots += q
        elif tgt[i] < pos and not np.isnan(b[i]):
            q = int(min(pos - tgt[i], bv[i])); pos -= q; cash += q * b[i]; lots += q
    return cash + pos * follow.MARKS.get((d, sym), m[~np.isnan(m)][-1]), lots


def run(d, voices, size=all_in, pooled=False, gate=False, **kw):
    A, U, K, per = tallies(d, voices)
    out = dict(day=d, spot=0.0, futures=0.0, basket=0.0, lots=0)
    for c in CROPS:
        s_spot = A[c] + U[c] if pooled else A[c]
        s_fut = A[c] + U[c] if pooled else U[c]
        tgt = agree([per[n][c] for n in voices], LIM[c]) if gate else size(s_spot, LIM[c], **kw)
        p, v = trade(d, c, tgt); out["spot"] += p; out["lots"] += v
        for e, s in futs(d, c):
            if e + 1 - d <= 1:
                continue
            p, v = trade(d, s, size(s_fut, FUT_LIM[c], **kw)); out["futures"] += p; out["lots"] += v
    sk = K + 0.5 * sum(U.values()) if pooled else K
    tgt = agree([per[n]["VEGGIE_BASKET"] for n in voices], LIM["VEGGIE_BASKET"]) if gate else size(sk, LIM["VEGGIE_BASKET"], **kw)
    p, v = trade(d, "VEGGIE_BASKET", tgt); out["basket"] = p; out["lots"] += v
    out["total"] = out["spot"] + out["futures"] + out["basket"]
    return out


V0 = {"B45": 1.0}
FOUR = ("B45", "B16", "B04", "B29")
VARIANTS = [
    ("R0 rule v0 (B45 and B47, all in at the threshold, hold)", dict(voices=V0)),
    ("W1 four spot voices, own half-lives, weighted by lead (B45 = 1)", dict(voices={b: W_LEAD[b] for b in FOUR})),
    ("W2 four spot voices, own half-lives, equal weights", dict(voices={b: 1.0 for b in FOUR})),
    ("W3 B45 and B16 only, weighted by lead", dict(voices={b: W_LEAD[b] for b in ("B45", "B16")})),
    ("W4 B45 and B16 only, equal weights", dict(voices={"B45": 1.0, "B16": 1.0})),
    ("G1 commit only while B45 and B16 agree (spot and basket)", dict(voices={"B45": 1.0, "B16": 1.0}, gate=True)),
    ("S1 scale in and hold, full at 1 fill's worth", dict(voices=V0, size=ratchet, full=1.0)),
    ("S1 scale in and hold, full at 2", dict(voices=V0, size=ratchet, full=2.0)),
    ("S1 scale in and hold, full at 4", dict(voices=V0, size=ratchet, full=4.0)),
    ("S2 position follows the tally, full at 1", dict(voices=V0, size=proportional, full=1.0)),
    ("S2 position follows the tally, full at 2", dict(voices=V0, size=proportional, full=2.0)),
    ("S2 position follows the tally, full at 4", dict(voices=V0, size=proportional, full=4.0)),
    ("C1 one confidence per crop for spot, futures and basket (B45 + B47)", dict(voices=V0, pooled=True)),
]


def agreement():
    """After a B45 crop fill: does the 200-tick move depend on what the other informed bots, or B45 itself, just did?"""
    rows = []
    for d in range(22, 37):
        t, _ = follow.ears(d)
        for c in CROPS:
            g = t[t["product"] == c]
            m = col(d, c)
            others = g[g.counterparty.isin(("B16", "B04", "B29"))]
            own = g[g.counterparty == "B45"]
            for tk, s in zip(own["tick"], own["side"]):
                if tk + 200 > 9999:
                    continue
                o = others[(others["tick"] >= tk - 100) & (others["tick"] <= tk)]["side"].sum() * s
                k = int(((own["tick"] >= tk - 200) & (own["tick"] < tk) & (own["side"] == s)).sum())
                against = int(((own["tick"] >= tk - 200) & (own["tick"] < tk) & (own["side"] == -s)).sum())
                rows.append(dict(day=d, block="22-29" if d <= 29 else "30-36", move=s * (m[tk + 200] - m[tk]),
                                 others="agree" if o > 0 else "disagree" if o < 0 else "silent",
                                 streak="2 or more before, same side" if k >= 2 else "1 before, same side" if k == 1 else "B45 just traded the other side" if against else "first in 200 ticks"))
    F = pd.DataFrame(rows)
    out = []
    for key in ("others", "streak"):
        for (blk, val), g in F.groupby(["block", key]):
            out.append(dict(split=key, block=blk, group=val, fills=len(g), mean_move=round(g.move.mean(), 2),
                            se=round(g.move.std(ddof=1) / np.sqrt(len(g)), 2), share_right=round((g.move > 0).mean(), 3)))
    return pd.DataFrame(out)


if __name__ == "__main__":
    if "check" in sys.argv:
        ref = pd.read_csv(f"{RESULTS}/follow-per-day.csv").set_index("day")["total"]
        got = pd.Series({d: run(d, V0)["total"] for d in (22, 29, 33)})
        print(pd.DataFrame(dict(this=got.round(0), follow_py=ref.loc[got.index]))); sys.exit()
    print("weights by lead:", {k: round(v, 2) for k, v in W_LEAD.items()})
    days, by = range(22, 37), {}
    for name, kw in VARIANTS:
        by[name] = pd.DataFrame([run(d, **kw) for d in days]).set_index("day")
        print(name, round(by[name].loc[22:29, "total"].mean()), round(by[name].loc[30:36, "total"].mean()), flush=True)
    pd.DataFrame({k: v["total"].round(0) for k, v in by.items()}).to_csv(f"{RESULTS}/weights-by-day.csv")
    base, rows = by[VARIANTS[0][0]]["total"], []
    for name, _ in VARIANTS:
        R = by[name]
        rows.append(dict(variant=name, total_22_29=round(R.loc[22:29, "total"].mean()), total_30_36=round(R.loc[30:36, "total"].mean()),
                         spot=round(R["spot"].mean()), futures=round(R["futures"].mean()), basket=round(R["basket"].mean()),
                         days_positive=int((R["total"] > 0).sum()), days_above_v0=int((R["total"] > base).sum()),
                         worst_day=round(R["total"].min()), sd_across_days=round(R["total"].std(ddof=1)), lots_per_day=round(R["lots"].mean())))
    S = pd.DataFrame(rows); S.to_csv(f"{RESULTS}/weights-summary.csv", index=False)
    pd.set_option("display.width", 250); print(S.to_string(index=False))
    G = agreement(); G.to_csv(f"{RESULTS}/weights-agreement.csv", index=False); print(G.to_string(index=False))
