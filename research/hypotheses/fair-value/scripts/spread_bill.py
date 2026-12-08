"""Section 24: where the entry's spread bill goes, and which side changes do not pay for it. Local replay.

usage: spread_bill.py [--days 22-29,37,38] [--out RESULTS_DIR]
Runs the live entry (harvest_listen_v1_jump.py) in replay_named.py with a probe that records, every tick, each traded
product's position and mid, each group's side and confidence, our takes and the spread paid on them, and which trusted
bots' fills reached the resting quotes. Then:
  spread-lag.csv       position P&L with no spread (sum of position x next mid change), with the whole position path
                       delayed by L ticks, per day block and group: how fast the value of a position decays after we
                       take it, which bounds what building a position more slowly could save.
  spread-episodes.csv  one row per position episode: from a change of side (the aim turns from long to short or back)
                       to the next. Columns: group, start tick, length, confidence at the start, ticks since the
                       previous change, the trusted bots whose fills on our resting quotes arrived in the 4 ticks before the start (ticks
                       start-4 to start-1; a fill at tick t is first seen at t+1), position P&L, spread paid, lots
                       taken. Facts known at the start (confidence, ticks since the last change, who was heard) are the
                       ones a rule could use.
  spread-resting.csv   lots filled on our resting quotes and lots taken, per day and group, and the resting fill rate
                       per tick, side and product.
Days 22-29 are the design block; Days 37 and 38 are described, not used to choose anything.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay_named  # noqa: E402
from common import RESULTS  # noqa: E402

ENTRY = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_jump.py")
TRUSTED = ("B45", "B16", "B04", "B29", "B47")
LAGS = (0, 1, 2, 3, 5, 10, 20, 50, 100)
NAMES = ("CARROT", "POTATO", "BROCCOLI", "basket", "CARROT futures", "POTATO futures", "BROCCOLI futures")


class Probe:
    def __init__(self):
        self.syms, self.n = None, 0

    def tick(self, tr, ts, pos, last_mid, log):
        if self.syms is None or len(tr.syms) != self.nall:
            self.nall = len(tr.syms)
            self.syms = [s for k, s in enumerate(tr.syms) if tr.grp[k] < 7]
            self.grp = [tr.grp[tr.ix[s]] for s in self.syms]
            self.col = {s: i for i, s in enumerate(self.syms)}
            self.rec = {k: [] for k in ("pos", "mid", "side", "take", "spr", "conf", "who", "rest")}
        m, who = len(self.syms), [""] * 7
        tk, sp, rs = np.zeros(m), np.zeros(m), np.zeros(m)
        for _, s, q, px, name in log[self.n:]:
            i = self.col.get(s)
            if i is None:
                continue
            if name == "BOOK":
                tk[i] += q
                sp[i] += q * (last_mid[s] - px)
            else:
                rs[i] += abs(q)
            if name in TRUSTED:
                who[self.grp[i]] += name + ("+" if q < 0 else "-") + " "      # + = it bought from us
        self.n = len(log)
        c0, c1, c2, c3, u0, u1, u2 = [sum(tr.X[c]) for c in tr.cut]
        r = self.rec
        r["pos"].append([pos.get(s, 0) for s in self.syms])
        r["mid"].append([last_mid.get(s, np.nan) for s in self.syms])
        r["side"].append(list(tr.side))
        r["take"].append(tk)
        r["spr"].append(sp)
        r["conf"].append((c0, c1, c2, c3 + 0.5 * (c0 + c1 + c2), u0, u1, u2))
        r["who"].append(who)
        r["rest"].append(rs)

    def done(self, d, pos, last_mid):
        out = {k: np.array(v) for k, v in self.rec.items()}
        out["grp"] = np.array(self.grp)
        return out


def one(d):
    r = replay_named.run(ENTRY, d, (), probe=Probe())
    mid = r["mid"]
    for j in range(mid.shape[1]):                        # carry the last mid over ticks without a two-sided book
        m = mid[:, j]
        idx = np.where(~np.isnan(m), np.arange(len(m)), 0)
        np.maximum.accumulate(idx, out=idx)
        mid[:, j] = m[idx]
    dm = np.nan_to_num(np.vstack([np.diff(mid, axis=0), np.zeros((1, mid.shape[1]))]))   # dm[t] = mid[t+1] - mid[t]
    pos, grp, T = r["pos"].astype(float), r["grp"], len(r["pos"])
    lag = []
    for L in LAGS:
        p = np.vstack([np.zeros((L, pos.shape[1])), pos[:T - L]])
        v = (p * dm).sum(0)
        lag += [dict(day=d, lag=L, group=NAMES[g], pnl=v[grp == g].sum()) for g in range(7)]
    lag += [dict(day=d, lag=-1, group=NAMES[g], pnl=r["spr"][:, grp == g].sum()) for g in range(7)]   # lag -1 = spread paid
    rest = [dict(day=d, group=NAMES[g], products=int((grp == g).sum()), resting_lots=int(r["rest"][:, grp == g].sum()),
                 taken_lots=int(np.abs(r["take"][:, grp == g]).sum()), ticks=T) for g in range(7)]
    eps = []
    for g in range(7):
        mem = np.where(grp == g)[0]
        if not len(mem):
            continue
        aim, cur = np.zeros(T, int), 0
        for t in range(T):
            if r["side"][t, g] in (1, -1):
                cur = r["side"][t, g]
            aim[t] = cur
        starts = [t for t in range(T) if aim[t] and (t == 0 or aim[t] != aim[t - 1])]
        pnl, sp = (pos[:, mem] * dm[:, mem]).sum(1), r["spr"][:, mem].sum(1)
        lots = np.abs(r["take"][:, mem]).sum(1)
        for e, (a, b) in enumerate(zip(starts, starts[1:] + [T])):
            eps.append(dict(day=d, group=NAMES[g], start=a, length=b - a, aim=aim[a], confidence=round(r["conf"][a, g], 3),
                            since_last=a - starts[e - 1] if e else -1, heard=" ".join("".join(r["who"][max(0, a - 4):a, g]).split()),
                            pnl=round(pnl[a:b].sum(), 1), spread=round(sp[a:b].sum(), 1), lots=int(lots[a:b].sum())))
    return lag, eps, rest


def days_arg(s):
    out = []
    for part in s.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-29,37,38")
    ap.add_argument("--out", default=RESULTS)
    a = ap.parse_args()
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(one, days_arg(a.days)))
    lag = pd.DataFrame([x for r in res for x in r[0]])
    eps = pd.DataFrame([x for r in res for x in r[1]])
    rest = pd.DataFrame([x for r in res for x in r[2]])
    rest["per_tick_per_side_per_product"] = (rest.resting_lots / rest.ticks / 2 / rest.products).round(4)
    rest.to_csv(f"{a.out}/spread-resting.csv", index=False)
    lag.round(1).to_csv(f"{a.out}/spread-lag.csv", index=False)
    eps.to_csv(f"{a.out}/spread-episodes.csv", index=False)
    blk = lambda d: "design 22-29" if d < 30 else f"Day {d}"
    lag["block"] = lag.day.map(blk)
    t = lag.groupby(["block", "lag", "day"]).pnl.sum().groupby(["block", "lag"]).mean().unstack(0)
    print("position P&L a day with no spread, path delayed by lag ticks (lag -1 = spread paid)")
    print(t.round(0).to_string())
