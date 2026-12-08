"""Section 12: the three players Marco wants seeded (Susie, Thomas, Attis), on Day 37's real fills. Description only.

usage: players37.py          (reads HARVEST_NPZ; writes ../results/players37-paths.csv, players37-follow.csv,
                              players37-seeds.csv, players37-option-ears.csv)
       players37.py short    (rule v0p, stated in the note before it was run; writes ../results/players37-short.csv)

1. Path of the price after each player's trades with us, by product family. Direct trades (spot, basket, futures) are
   measured on the product traded; option trades on the crop's far futures, with buying a call or selling a put = buying.
2. Rule v0 of follow.py, unchanged, with each player's fills as the ears. A player's spot and basket fills feed the fast
   tally, futures and option fills the slow one. Valued at closing mids. The names were picked because they led on this
   same day, so these numbers are in-sample for the choice of names; Day 38 is the test.
3. The seed table: score v1 of scorecard.py at the end of Day 37, with the spot family split into crops and basket.
4. (short) Rule v0p: only the name-families that pass the seed table are followed, each with a tally whose half-life is
   the horizon it was scored at (100 ticks crops and basket, 500 futures and options). The players' tally is added to
   the bots' (B45 200, B47 1,000); beyond the threshold the sum sets the side, and when it fades the position goes back
   to what rule v0 holds for the bots alone.
"""
import sys

import numpy as np
import pandas as pd

import follow
import scorecard
from common import CROPS, D, RESULTS, col, crop_of, far, futs, kind_of

my = pd.read_pickle(f"{D}/my37.pkl")
buy = my["buyer"] == "SUBMISSION"
my = pd.DataFrame(dict(tick=my["timestamp"] // 100, product=my["symbol"], side=np.where(buy, -1, 1),
                       counterparty=np.where(buy, my["seller"], my["buyer"]), lots=my["quantity"].abs()))
my["kind"] = my["product"].map(kind_of)
my["crop"] = my["product"].map(crop_of)
raw = my.copy()
opt = my.kind == "options"
my.loc[opt, "side"] = my.loc[opt, "side"] * np.where(my.loc[opt, "product"].str.contains("_C"), 1, -1)
HS = [-200, -100, -50, 20, 50, 100, 200, 500, 1000, 2000]
PLAYERS = ["Susie", "Thomas", "Attis", "Frank"]

rows = []
for p in PLAYERS:
    for kind in ("spot", "basket", "futures", "options"):
        sub = my[(my.counterparty == p) & (my.kind == kind)]
        if len(sub) < 5:
            continue
        acc = {h: [] for h in HS}
        for tk, sym, s, c in zip(sub["tick"], sub["product"], sub["side"], sub["crop"]):
            if kind == "options" and c not in CROPS:
                continue
            m = far(37, c) if kind == "options" else col(37, sym)
            for h in HS:
                if 0 <= tk + h <= 9999:
                    acc[h].append(s * (m[tk + h] - m[tk]))
        row = dict(player=p, family=kind, fills=len(sub), lots=int(sub["lots"].sum()), buy_share=round(float((sub["side"] > 0).mean()), 2))
        for h in HS:
            v = np.array(acc[h], float); v = v[~np.isnan(v)]
            row[f"move_{h}"] = round(v.mean(), 2) if len(v) else np.nan
            if h in (100, 500):
                row[f"t_{h}"] = round(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))), 1) if len(v) > 2 else np.nan
        rows.append(row)
P = pd.DataFrame(rows)
P.to_csv(f"{RESULTS}/players37-paths.csv", index=False)
pd.set_option("display.width", 250)
print(P.to_string(index=False))

# option fills steer the slow tally: give them the name of one of the crop's futures so follow.run counts them there
ears = my.copy()
for c in CROPS:
    sel = (ears.kind == "options") & (ears.crop == c)
    ears.loc[sel, "product"] = futs(37, c)[-1][1]
ears = ears[ears.crop.isin(CROPS) | (ears["product"] == "VEGGIE_BASKET")]
rows = []
SETS = [("Susie", ("Susie",)), ("Thomas", ("Thomas",)), ("Attis", ("Attis",)), ("Frank", ("Frank",)),
        ("Susie, Thomas and Attis", ("Susie", "Thomas", "Attis")), ("B45 and B47 (rule v0)", ("B45", "B47")),
        ("B45, B47, Susie, Thomas and Attis", ("B45", "B47", "Susie", "Thomas", "Attis"))]
for label, names in SETS:
    for variant, kw in (("as written", {}), ("flipped", dict(flip=-1)), ("flat when quiet", dict(hold=False)), ("10 ticks late", dict(late=10))):
        o = follow.run(37, t=ears, spot_names=names, fut_names=names, **kw)
        rows.append(dict(follow=label, variant=variant, total=round(o["total"]), spot=round(o["spot"]), futures=round(o["futures"]),
                         basket=round(o["basket"]), lots=o["lots"], heard=o["heard_spot"] + o["heard_futures"]))
R = pd.DataFrame(rows)
R.to_csv(f"{RESULTS}/players37-follow.csv", index=False)
print(R.to_string(index=False))

# 3. seed table: score v1 at the end of Day 37, crops and basket scored separately
S = scorecard.scored(37, raw[["tick", "side", "product", "counterparty", "kind"]]).dropna(subset=["x"])
S["fam"] = S["kind"].replace({"spot": "crops"})
g = S.groupby(["counterparty", "fam"])["x"]
seed = pd.DataFrame(dict(fills=g.size(), mean_x=g.mean().round(2), z=(g.sum() / np.sqrt(g.apply(lambda v: (v ** 2).sum()))).round(2))).reset_index()
seed["passes"] = (seed.fills >= scorecard.N_MIN) & (seed.z >= scorecard.Z_ON) & (seed.mean_x >= 1.0)
seed = seed[seed.fills >= 5].sort_values(["passes", "z"], ascending=False)
seed.to_csv(f"{RESULTS}/players37-seeds.csv", index=False)
print(seed.to_string(index=False))

# what one-lot option ears would have cost: one lot per option fill from each player, our side, marked 500 ticks later and at the close
px = pd.read_pickle(f"{D}/my37.pkl")
px = px.assign(tick=px["timestamp"] // 100, ours=np.where(px["buyer"] == "SUBMISSION", 1, -1),
               cp=np.where(px["buyer"] == "SUBMISSION", px["seller"], px["buyer"]))
px = px[px["symbol"].map(kind_of) == "options"]
rows = []
for p, g in px.groupby("cp"):
    if len(g) < 5:
        continue
    at500, close = [], []
    for tk, sym, o, pr in zip(g["tick"], g["symbol"], g["ours"], g["price"]):
        m = col(37, sym)
        close.append(o * (m[~np.isnan(m)][-1] - pr))
        at500.append(o * (m[min(tk + 500, 9999)] - pr))
    rows.append(dict(counterparty=p, fills=len(g), lots=int(g["quantity"].abs().sum()), contracts=g["symbol"].nunique(),
                     per_lot_500=round(np.nanmean(at500), 2), per_lot_close=round(np.nanmean(close), 2),
                     one_lot_ears_500=round(np.nansum(at500)), one_lot_ears_close=round(np.nansum(close))))
E = pd.DataFrame(rows)
E.to_csv(f"{RESULTS}/players37-option-ears.csv", index=False)
print(E.to_string(index=False))

if "short" in sys.argv:
    N, THR = follow.N, 0.5
    ears["fam"] = ears["kind"].replace({"spot": "crops"})
    BOTS = {("B45", "crops"), ("B45", "basket"), ("B47", "futures")}
    PLAY = {(r.counterparty, r.fam) for r in seed.itertuples() if r.passes and r.counterparty in PLAYERS}
    print("followed player families:", sorted(PLAY))

    def tallies(pairs, hl_spot, hl_fut, late=1, flip=1):
        t = ears[[(n, f) in pairs for n, f in zip(ears["counterparty"], ears["fam"])]]
        A, U = {}, {}
        for c in CROPS:
            g = t[(t.fam == "crops") & (t["product"] == c)]
            A[c] = flip * follow.decay_sum(g["tick"], g["side"], hl_spot, late)
            g = t[t.fam.isin(("futures", "options")) & (t.crop == c)]
            U[c] = flip * follow.decay_sum(g["tick"], g["side"], hl_fut, late)
        g = t[t.fam == "basket"]
        K = flip * follow.decay_sum(g["tick"], g["side"], hl_spot, late) + 0.5 * sum(A.values())
        return A, U, K, len(t)

    def side(B, P):
        out, state = np.zeros(N), 0
        for i in range(N):
            state = 1 if B[i] >= THR else -1 if B[i] <= -THR else state
            s = B[i] + P[i]
            out[i] = 1 if s >= THR else -1 if s <= -THR else state
        return out

    def trade(sym, sd, limit):
        b, a, m = col(37, sym, "b1"), col(37, sym, "a1"), col(37, sym)
        bv, av = col(37, sym, "bid_volume_1"), col(37, sym, "ask_volume_1")
        pos, cash, lots = 0, 0.0, 0
        for i in range(N):
            tgt = limit * sd[i]
            if tgt > pos and not np.isnan(a[i]):
                q = int(min(tgt - pos, av[i])); pos += q; cash -= q * a[i]; lots += q
            elif tgt < pos and not np.isnan(b[i]):
                q = int(min(pos - tgt, bv[i])); pos -= q; cash += q * b[i]; lots += q
        return cash + pos * m[~np.isnan(m)][-1], lots

    def book(bots=True, players=True, pflip=1, late=1, pairs=None):
        z = np.zeros(N)
        Ab, Ub, Kb, nb = tallies(BOTS, 200, 1000, late) if bots else ({c: z for c in CROPS}, {c: z for c in CROPS}, z, 0)
        Ap, Up, Kp, n_p = tallies(PLAY if pairs is None else pairs, 100, 500, late, pflip) if players else ({c: z for c in CROPS}, {c: z for c in CROPS}, z, 0)
        out = dict(spot=0.0, futures=0.0, basket=0.0, lots=0, heard=nb + n_p)
        for c in CROPS:
            p, v = trade(c, side(Ab[c], Ap[c]), follow.LIM[c]); out["spot"] += p; out["lots"] += v
            for e, s in futs(37, c):
                if e + 1 - 37 <= 1:
                    continue
                p, v = trade(s, side(Ub[c], Up[c]), follow.FUT_LIM[c]); out["futures"] += p; out["lots"] += v
        p, v = trade("VEGGIE_BASKET", side(Kb, Kp), follow.LIM["VEGGIE_BASKET"]); out["basket"] = p; out["lots"] += v
        out["total"] = out["spot"] + out["futures"] + out["basket"]
        return {k: round(v) for k, v in out.items()}

    rows = [dict(run="bots only (must equal rule v0: 12,252)", **book(players=False)),
            dict(run="bots and the seeded player families", **book()),
            dict(run="same, players' direction flipped", **book(pflip=-1)),
            dict(run="same, 10 ticks late", **book(late=10)),
            dict(run="seeded player families only", **book(bots=False)),
            dict(run="seeded player families only, flipped", **book(bots=False, pflip=-1))]
    for pair in sorted(PLAY):
        rows.append(dict(run=f"bots and only {pair[0]} {pair[1]}", **book(pairs={pair})))
    R = pd.DataFrame(rows)[["run", "total", "spot", "futures", "basket", "lots", "heard"]]
    R.to_csv(f"{RESULTS}/players37-short.csv", index=False)
    print(R.to_string(index=False))
