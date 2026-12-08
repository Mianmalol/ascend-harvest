"""Section 11b: can a trader tell during the day who is informed? Score v0, fixed in the note before this was run.

usage: scorecard.py          (reads HARVEST_NPZ, HARVEST_FILLS; writes ../results/scorecard-detection.csv,
                              scorecard-summary.csv, scorecard-day37.csv)

For each fill from name N in product P at tick t, side s (+1 if N bought): after h ticks (100 for a crop or the basket,
500 for a future) x = s x (mid(t+h) - mid(t)) / half the bots' spread at t. Per name and family keep n, sum x, sum x^2;
z = sum x / sqrt(sum x^2). Informed when n >= 10 and z >= 3; dropped when z < 2. Cold start: empty. With priors: 30
pseudo-fills at the name's mean and variance on the other bot days.

Score v1 was written AFTER v0's result was seen (v0 missed its pass mark), so it is a proposal, not a test:
the prior counts at its real weight (the name's fills on the other bot days, capped at 300), and a name is informed
only while its mean x is also at least 1 (the lead pays for crossing the spread once); dropped when z < 2 or mean < 0.5.
"""
import sys

import numpy as np
import pandas as pd

import follow
from common import CROPS, D, RESULTS, col, crop_of, far, futs, kind_of

H = {"spot": 100, "futures": 500, "options": 500}
INFORMED = {"spot": ("B45", "B16", "B04", "B29"), "futures": ("B47",)}
KNOWS = ("B45", "B16", "B04", "B29", "B47", "B33")
N_MIN, Z_ON, Z_OFF = 10, 3.0, 2.0


def family(sym):
    k = kind_of(sym)
    return "spot" if k in ("spot", "basket") else k


def scored(d, t):
    """Add family, the tick the fill can be scored, and x (in half-spreads) to a fills table with tick, side, product."""
    t = t.copy()
    t["family"] = t["product"].map(family)
    t = t[t.family.isin(H)].reset_index(drop=True)
    x = np.full(len(t), np.nan)
    for sym, g in t.groupby("product"):
        fam, tk, s = g["family"].iloc[0], g["tick"].values, g["side"].values
        if fam == "options":
            c = crop_of(sym)
            if c not in CROPS:
                continue
            fs = [f for e, f in futs(d, c) if e + 1 - d >= 7]
            m = far(d, c)
            half = np.nanmean([(col(d, f, "a1") - col(d, f, "b1")) / 2 for f in fs], axis=0)
            s = s * (1 if "_C" in sym else -1)
            t.loc[g.index, "side"] = s
        else:
            m, half = col(d, sym), (col(d, sym, "a1") - col(d, sym, "b1")) / 2
        h = H[fam]
        ok = tk + h <= 9999
        v = np.full(len(g), np.nan)
        v[ok] = s[ok] * (m[tk[ok] + h] - m[tk[ok]]) / half[tk[ok]]
        x[g.index] = v
    t["x"] = x
    t["known_at"] = t["tick"] + t["family"].map(H)
    return t


def run_card(t, prior=None, cap=30, mean_on=None, mean_off=None):
    """Replay the day. Returns (per-fill flag: was the name informed when this fill arrived, log of status by name)."""
    S = {}                                   # (name, family) -> [n, sx, sxx, informed, first_tick, ticks_informed, since]
    N0 = {}

    def is_on(st):
        z = st[1] / np.sqrt(st[2]) if st[2] > 0 else 0.0
        return st[0] >= N_MIN and z >= Z_ON and (mean_on is None or st[1] / st[0] >= mean_on)

    def is_off(st):
        z = st[1] / np.sqrt(st[2]) if st[2] > 0 else 0.0
        return z < Z_OFF or (mean_off is not None and st[1] / st[0] < mean_off)

    if prior:
        for key, (mu, var, n) in prior.items():
            n0 = min(n, cap)
            N0[key] = n0
            S[key] = [n0, n0 * mu, n0 * (var + mu * mu), False, None, 0, None]
            if is_on(S[key]):
                S[key][3], S[key][4], S[key][6] = True, 0, 0
    order = t.sort_values("tick").reset_index(drop=True)
    pending = order.dropna(subset=["x"]).sort_values("known_at")
    pi, pk, px, pkey = 0, pending["known_at"].values, pending["x"].values, list(zip(pending["counterparty"], pending["family"]))
    flag = np.zeros(len(order), bool)
    for i, (tk, name, fam) in enumerate(zip(order["tick"].values, order["counterparty"].values, order["family"].values)):
        while pi < len(pk) and pk[pi] <= tk + 1:              # everything scorable by the tick we act on this fill
            st = S.setdefault(pkey[pi], [0, 0.0, 0.0, False, None, 0, None])
            st[0] += 1; st[1] += px[pi]; st[2] += px[pi] ** 2
            if not st[3] and is_on(st):
                st[3], st[6] = True, pk[pi]
                if st[4] is None:
                    st[4] = int(pk[pi])
            elif st[3] and is_off(st):
                st[3] = False; st[5] += pk[pi] - st[6]
            pi += 1
        st = S.get((name, fam))
        flag[i] = bool(st and st[3])
    while pi < len(pk):                                       # finish the day for the log
        st = S.setdefault(pkey[pi], [0, 0.0, 0.0, False, None, 0, None])
        st[0] += 1; st[1] += px[pi]; st[2] += px[pi] ** 2
        if not st[3] and is_on(st):
            st[3], st[6] = True, pk[pi]
            if st[4] is None:
                st[4] = int(pk[pi])
        elif st[3] and is_off(st):
            st[3] = False; st[5] += pk[pi] - st[6]
        pi += 1
    log = []
    for (name, fam), st in S.items():
        n0 = N0.get((name, fam), 0)
        ticks_on = st[5] + (10000 - st[6] if st[3] else 0)
        log.append(dict(name=name, family=fam, fills=st[0] - n0, z_end=round(st[1] / np.sqrt(st[2]), 2) if st[2] > 0 else 0.0,
                        mean_x=round(st[1] / st[0], 3) if st[0] else np.nan, first_flagged=st[4],
                        informed_at_end=st[3], share_of_day_flagged=round(ticks_on / 10000, 3)))
    order["flag"] = flag
    return order, pd.DataFrame(log)


def main():
    days = range(22, 37)
    T = {d: scored(d, follow.ears(d)[0]) for d in days}
    stats = {}                                                # per day: name-family -> (n, sum, sumsq)
    for d in days:
        g = T[d].dropna(subset=["x"]).groupby(["counterparty", "family"])["x"]
        stats[d] = pd.DataFrame(dict(n=g.size(), s=g.sum(), ss=g.apply(lambda v: (v ** 2).sum())))

    def prior_without(d):
        tot = sum(stats[k] for k in days if k != d)
        tot = pd.concat([stats[k] for k in days if k != d]).groupby(level=[0, 1]).sum()
        out = {}
        for key, r in tot.iterrows():
            if r.n >= 30:
                mu = r.s / r.n
                out[key] = (mu, r.ss / r.n - mu * mu, int(r.n))
        return out

    det, value = [], []
    V1 = "v1 (after v0): priors at full weight, lead at least one half-spread"
    STARTS = ("cold start", "with priors", V1)
    for start in STARTS:
        for d in days:
            if start == V1:
                order, log = run_card(T[d], prior_without(d), cap=300, mean_on=1.0, mean_off=0.5)
            else:
                order, log = run_card(T[d], prior_without(d) if start == "with priors" else None)
            log["day"], log["start"] = d, start
            det.append(log)
            acc = order[order.flag & order.family.isin(("spot", "futures"))]
            names = tuple(acc["counterparty"].unique()) or ("none",)
            o = follow.run(d, t=acc, spot_names=names, fut_names=names)
            value.append(dict(start=start, day=d, total=o["total"], spot=o["spot"], futures=o["futures"], basket=o["basket"],
                              fills_followed=len(acc)))
    DET = pd.concat(det)
    DET.to_csv(f"{RESULTS}/scorecard-detection.csv", index=False)
    V = pd.DataFrame(value)

    rows = []
    for start in STARTS:
        Dd = DET[DET.start == start]
        for fam, names in INFORMED.items():
            for name in names:
                g = Dd[(Dd.name == name) & (Dd.family == fam)]
                ff = g["first_flagged"]
                rows.append(dict(start=start, item=f"{name} ({fam} family)", by_2500=int((ff <= 2500).sum()),
                                 by_5000=int((ff <= 5000).sum()), by_10000=int(ff.notna().sum()), days=15,
                                 median_first_tick=ff.median() if ff.notna().any() else np.nan,
                                 mean_share_of_day_flagged=round(g["share_of_day_flagged"].mean(), 3),
                                 fills_per_day=round(g["fills"].mean(), 1), mean_z_end=round(g["z_end"].mean(), 2)))
        other = Dd[~Dd.name.isin(KNOWS) & (Dd.fills >= N_MIN)]
        rows.append(dict(start=start, item="false alarms: other names ever flagged (name-days)", by_10000=int(other["first_flagged"].notna().sum()),
                         days=len(other), mean_share_of_day_flagged=round(other["share_of_day_flagged"].mean(), 4)))
        fa = other[other["first_flagged"].notna()].groupby("name").size().to_dict()
        rows.append(dict(start=start, item="false alarms by name: " + (", ".join(f"{k} {v}" for k, v in sorted(fa.items())) or "none")))
        v = V[V.start == start].set_index("day")
        rows.append(dict(start=start, item="E4 value: rule v0 following the names flagged at that moment (per day, days 22-29 / 30-36)",
                         by_2500=round(v.loc[22:29, "total"].mean()), by_5000=round(v.loc[30:36, "total"].mean()),
                         by_10000=int((v["total"] > 0).sum()), days=15, fills_per_day=round(v["fills_followed"].mean(), 1)))
    SUM = pd.DataFrame(rows)
    SUM.to_csv(f"{RESULTS}/scorecard-summary.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 110)
    print(SUM.to_string(index=False))
    V.round(0).to_csv(f"{RESULTS}/scorecard-value-by-day.csv", index=False)
    print(V.pivot(index="day", columns="start", values="total").round(0).astype(int).to_string())

    # Day 37, test only: our real fills
    my = pd.read_pickle(f"{D}/my37.pkl")
    buy = my["buyer"] == "SUBMISSION"
    t = pd.DataFrame(dict(tick=my["timestamp"] // 100, product=my["symbol"], side=np.where(buy, -1, 1),
                          counterparty=np.where(buy, my["seller"], my["buyer"])))
    t37 = scored(37, t)
    allp = pd.concat([stats[k] for k in days]).groupby(level=[0, 1]).sum()
    prior = {k: (r.s / r.n, r.ss / r.n - (r.s / r.n) ** 2, int(r.n)) for k, r in allp.iterrows() if r.n >= 30}
    pd.DataFrame([dict(name=k[0], family=k[1], fills=v[2], mean_x=round(v[0], 3), sd_x=round(v[1] ** 0.5, 2),
                       z_15_days=round(v[0] * v[2] / np.sqrt(v[2] * (v[1] + v[0] ** 2)), 1)) for k, v in prior.items()]
                 ).sort_values(["family", "mean_x"], ascending=[True, False]).to_csv(f"{RESULTS}/scorecard-priors.csv", index=False)
    out = []
    for start, pr, kw in (("cold start", None, {}), ("with priors", prior, {}), (V1, prior, dict(cap=300, mean_on=1.0, mean_off=0.5))):
        _, log = run_card(t37, pr, **kw)
        log["start"] = start
        out.append(log)
    L = pd.concat(out)
    L = L[(L.fills >= 5) | L.first_flagged.notna()].sort_values(["start", "family", "z_end"], ascending=[True, True, False])
    L.to_csv(f"{RESULTS}/scorecard-day37.csv", index=False)
    print(L.to_string(index=False))


if __name__ == "__main__":
    main()
