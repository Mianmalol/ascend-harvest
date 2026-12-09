"""Review 9, item 3: where does the candidate's gain over the entry come from? An independent calculation.

usage: decompose.py ENTRY_FILLS_DIR CANDIDATE_FILLS_DIR [--days 22-36] [--window 10] [--out FILE.csv]
Reads only the two fill logs written by replay_named.py (--fills), the cached books (HARVEST_NPZ, d<day>.npz) and
the futures close marks. Nothing of the author's code is imported.

Fair value fv of a tick is the mean of the four prices of the bots' two layers; where a side shows one level (the two
layers sit on one price) that price counts twice. For each arm and product-day the result is split exactly into
    result = - sum(lots x cost of each take) + sum(lots x edge of each resting fill) + position x moves of fv + position at the close x (mark - fv)
with cost = (price - fv) in the take's direction. The difference candidate minus entry is then split:
  takes are sorted into jump takes (the tick after a B33 fill on our BROCCOLI quote while the price has not moved
  8), lots handed back at the full limit, and the rest ("follow takes"). The follow takes of the two arms are matched
  lot by lot, first in first out per product and direction, a candidate lot to the earliest unmatched entry lot taken
  0 to WINDOW ticks earlier.
    cheaper    matched lots: entry cost - candidate cost                    (a lower cost per lot)
    drift      matched lots: - (fv at the candidate's tick - fv at the entry's tick) in the take's direction
    unmatched  cost of the entry's unmatched follow takes - cost of the candidate's (takes made by one arm only)
    other_takes  the same for jump takes and handed-back lots
    resting    edge of the candidate's resting fills - the entry's
    position   everything else that position x moves explains (different lots held, apart from the wait)
The six sum to the difference of the two results exactly (checked against cash + position x mark).
"""
import argparse
import os
import re

import numpy as np
import pandas as pd

NPZ = os.environ.get("HARVEST_NPZ", "/home/user/data/npz")
HERE = os.path.dirname(os.path.abspath(__file__))
MARKS = pd.read_csv(os.path.join(HERE, "..", "..", "..", "derivatives", "futures-curve", "results", "close-marks.csv")).set_index(["day", "symbol"]).close_mark.to_dict()
LIMIT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUT_LIMIT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
GROUP = {"CARROT": 0, "POTATO": 1, "BROCCOLI": 2, "VEGGIE_BASKET": 3}
NAMES = ("CARROT", "POTATO", "BROCCOLI", "basket", "CARROT futures", "POTATO futures", "BROCCOLI futures")
PARTS = ["cheaper", "drift", "unmatched", "other_takes", "resting", "position"]


def products(d, prods):
    """{symbol: (group, limit)} of what counts in the replay's total: the crops, the basket, futures not expiring today."""
    out = {}
    for s in prods:
        m = re.fullmatch(r"([A-Z]+)_F(\d+)", s)
        if s in GROUP:
            out[s] = (GROUP[s], LIMIT[s])
        elif m and int(m.group(2)) > d:
            out[s] = (4 + ("CARROT", "POTATO", "BROCCOLI").index(m.group(1)), FUT_LIMIT[m.group(1)])
    return out


def books(d):
    z = np.load(f"{NPZ}/d{d}.npz", allow_pickle=True)
    prods = [str(x) for x in z["prods"]]
    out = {}
    for s in products(d, prods):
        i = prods.index(s)
        b1, a1, b2, a2 = (z[k][:, i].astype(float) for k in ("bid_price_1", "ask_price_1", "bid_price_2", "ask_price_2"))
        b2, a2 = np.where(np.isnan(b2), b1, b2), np.where(np.isnan(a2), a1, a2)
        fv = pd.Series((b1 + a1 + b2 + a2) / 4).ffill().bfill().to_numpy()
        mid = (b1 + a1) / 2
        out[s] = dict(b1=b1, a1=a1, fv=fv, close=mid[~np.isnan(mid)][-1], va=z["ask_volume_1"][:, i], vb=z["bid_volume_1"][:, i])
    return out, products(d, prods)


def jump_ticks(f, bk):
    """Ticks on which the jump rule fires, from the arm's own fill log: a B33 fill on our BROCCOLI quote at t-1 and
    the BROCCOLI mid not yet 8 beyond the last tick's in that direction."""
    b = bk["BROCCOLI"]
    g = f[(f["product"] == "BROCCOLI") & (f.counterparty == "B33")]
    s = (-np.sign(g.quantity)).groupby(g.tick).sum()                    # +1: it bought from us
    out = {}
    for t0, j in s.items():
        t = t0 + 1
        if j and t < 10000:
            w = 1 if j > 0 else -1
            if w * (b["b1"][t] + b["a1"][t] - b["b1"][t0] - b["a1"][t0]) < 16:
                out[t] = w
    return out


def arm(folder, d, bk, pr):
    """Per product: exact split of the result, and the list of take lots with their class."""
    f = pd.read_csv(f"{folder}/day_{d}.csv", sep=";")
    f["tick"] = f.timestamp // 100
    jt = jump_ticks(f, bk)
    res = {}
    for s, (g, L) in pr.items():
        b = bk[s]
        x = f[f["product"] == s]
        q, px, tk = x.quantity.to_numpy(), x.price.to_numpy(), x.tick.to_numpy()
        take = (x.counterparty == "BOOK").to_numpy()
        fv = b["fv"]
        mark = MARKS.get((d, s), b["close"])
        cash = -(q * px).sum()
        per_tick = np.bincount(tk, weights=q, minlength=10000)
        pos = np.cumsum(per_tick)                                          # position after each tick's fills
        before = np.r_[0, pos[:-1]][tk]                                    # position the trader saw at that tick
        edge = q * (fv[tk] - px)                                           # negative for a take: minus its cost
        posmove = (pos[:-1] * np.diff(fv)).sum() + pos[-1] * (mark - fv[-1])
        total = cash + pos[-1] * mark
        assert abs(edge.sum() + posmove - total) < 1e-6
        jumpy = s in ("BROCCOLI", "VEGGIE_BASKET") or s.startswith("BROCCOLI_F")
        cls = np.where(~take, "rest", np.where(np.array([jumpy and t in jt for t in tk], bool), "jump",
                       np.where((np.abs(before) >= L) & (np.sign(q) == -np.sign(before)), "handback", "follow")))
        lots = [(int(t), int(np.sign(n)), -e / abs(n), fv[t]) for t, n, e, c in zip(tk, q, edge, cls) if c == "follow" for _ in range(abs(int(n)))]
        res[s] = dict(g=g, total=total, posmove=posmove, lots=lots,
                      rest_edge=edge[cls == "rest"].sum(), rest_lots=np.abs(q[cls == "rest"]).sum(),
                      **{f"{c}_cost": -edge[cls == c].sum() for c in ("follow", "jump", "handback")},
                      **{f"{c}_lots": np.abs(q[cls == c]).sum() for c in ("follow", "jump", "handback")})
    return res


def match(e_lots, c_lots, window):
    """First in first out per direction: a candidate lot takes the earliest unmatched entry lot 0..window ticks earlier.
    Returns cheaper, drift, lots matched, lot-ticks of lag, cost of unmatched entry lots, of unmatched candidate lots, and their counts."""
    cheaper = drift = lag = 0.0
    n = ue = uc = 0
    cue = cuc = 0.0
    for d in (1, -1):
        E = [x for x in e_lots if x[1] == d]
        C = [x for x in c_lots if x[1] == d]
        i = 0
        for t, _, cost, fv in C:
            while i < len(E) and E[i][0] < t - window:
                cue += E[i][2]; ue += 1; i += 1
            if i < len(E) and E[i][0] <= t:
                cheaper += E[i][2] - cost
                drift -= d * (fv - E[i][3])
                lag += t - E[i][0]
                n += 1; i += 1
            else:
                cuc += cost; uc += 1
        for x in E[i:]:
            cue += x[2]; ue += 1
    return cheaper, drift, n, lag, cue, cuc, ue, uc


def one_day(d, ed, cd, window):
    bk, pr = books(d)
    E, C = arm(ed, d, bk, pr), arm(cd, d, bk, pr)
    rows = []
    for s in pr:
        e, c = E[s], C[s]
        cheaper, drift, n, lag, cue, cuc, ue, uc = match(e["lots"], c["lots"], window)
        other = (e["jump_cost"] + e["handback_cost"]) - (c["jump_cost"] + c["handback_cost"])
        resting = c["rest_edge"] - e["rest_edge"]
        position = (c["posmove"] - e["posmove"]) - drift
        diff = c["total"] - e["total"]
        assert abs(cheaper + (cue - cuc) - (e["follow_cost"] - c["follow_cost"])) < 1e-6
        assert abs(cheaper + drift + (cue - cuc) + other + resting + position - diff) < 1e-6
        rows.append(dict(day=d, product=s, g=e["g"], diff=diff, cheaper=cheaper, drift=drift, unmatched=cue - cuc, other_takes=other,
                         resting=resting, position=position, matched_lots=n, lag_lot_ticks=lag, entry_only_lots=ue, cand_only_lots=uc,
                         entry_only_cost=cue, cand_only_cost=cuc,
                         entry_follow_lots=e["follow_lots"], cand_follow_lots=c["follow_lots"], entry_follow_cost=e["follow_cost"], cand_follow_cost=c["follow_cost"],
                         entry_jump_lots=e["jump_lots"], cand_jump_lots=c["jump_lots"], entry_handback_lots=e["handback_lots"], cand_handback_lots=c["handback_lots"],
                         entry_rest_lots=e["rest_lots"], cand_rest_lots=c["rest_lots"], entry_rest_edge=e["rest_edge"], cand_rest_edge=c["rest_edge"],
                         entry_total=e["total"], cand_total=c["total"]))
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("entry")
    ap.add_argument("cand")
    ap.add_argument("--days", default="22-36")
    ap.add_argument("--window", type=int, default=10)
    ap.add_argument("--out")
    a = ap.parse_args()
    lo, _, hi = a.days.partition("-")
    R = pd.DataFrame([r for d in range(int(lo), int(hi or lo) + 1) for r in one_day(d, a.entry, a.cand, a.window)])
    pd.set_option("display.width", 250)
    day = R.groupby("day")[["diff"] + PARTS + ["entry_total", "cand_total"]].sum()
    print(f"window {a.window} ticks. Per day (candidate minus entry):")
    print(day.round(0).to_string())
    for name, sl in (("22-29", (22, 29)), ("30-36", (30, 36)), ("22-36", (22, 36))):
        v = R[R.day.between(*sl)]
        nd = v.day.nunique()
        if not nd:
            continue
        s = v.drop(columns=["product"]).sum() / nd
        print(f"\ndays {name}, a day: diff {s['diff']:+,.0f} = cheaper {s.cheaper:+,.0f} + drift {s.drift:+,.0f} + takes by one arm only {s.unmatched:+,.0f}"
              f" + jump and handed-back takes {s.other_takes:+,.0f} + resting fills {s.resting:+,.0f} + position {s.position:+,.0f}")
        print(f"   follow takes: entry {s.entry_follow_lots:,.0f} lots at {s.entry_follow_cost / s.entry_follow_lots:.3f} a lot, candidate {s.cand_follow_lots:,.0f} at {s.cand_follow_cost / s.cand_follow_lots:.3f};"
              f" matched {s.matched_lots:,.0f} lots, mean lag {s.lag_lot_ticks / s.matched_lots:.2f} ticks, saving {s.cheaper / s.matched_lots:.3f} and drift {s.drift / s.matched_lots:.3f} a matched lot")
        print(f"   entry only {s.entry_only_lots:,.0f} lots (cost {s.entry_only_cost:,.0f}), candidate only {s.cand_only_lots:,.0f} lots (cost {s.cand_only_cost:,.0f});"
              f" jump lots {s.entry_jump_lots:,.0f} -> {s.cand_jump_lots:,.0f}, handed back {s.entry_handback_lots:,.0f} -> {s.cand_handback_lots:,.0f},"
              f" resting {s.entry_rest_lots:,.0f} -> {s.cand_rest_lots:,.0f} lots, edge {s.entry_rest_edge:,.0f} -> {s.cand_rest_edge:,.0f}")
        g = (v.groupby("g")[["diff"] + PARTS + ["matched_lots", "entry_follow_lots", "cand_follow_lots"]].sum() / nd).round(0)
        g.index = [NAMES[i] for i in g.index]
        print(g.to_string())
    if a.out:
        R.round(3).to_csv(a.out, index=False)
