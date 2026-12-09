"""Section 27: would waiting for a cheap tick lower the spread the entry pays on its takes? Sizing, design days only.

usage: patient_size.py [--days 22-29] [--cut-days 22-29] [--name patient-size.csv] [--out RESULTS_DIR]
The bots redraw the width of their quotes every tick (mechanism note, section 1), so the cost of crossing changes
from tick to tick for no reason. This replays the entry, records every take (tick, product, lots, price), and asks
what the same lots would have cost a patient trader: the entry's takes become a queue of lots to trade, and the
queue is filled from the bots' best quote, up to the size shown there, only on a tick whose cost against the fair
value (the mean of the four prices of the bots' two layers) is at or below a quantile of that product group's cost on
these days, or once the oldest lot has waited N ticks. A take the other way cancels lots still queued. The saving
is the entry's price minus the patient price, in the take's direction, so the drift of the price while waiting is
counted. The jump rule is switched off for the replay (a jump take cannot wait). What a later fill does to hearing
and to the trader's own later decisions is not modelled: this is a sizing, not a test. Writes patient-size.csv.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import replay_named  # noqa: E402

ENTRY = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_jump.py")
GROUP = ("CARROT", "POTATO", "BROCCOLI", "basket", "CARROT futures", "POTATO futures", "BROCCOLI futures")
WAITS, QUANTILES = (1, 2, 3, 5, 10, 20), (0.1, 0.2, 0.35, 0.5)


class Takes:
    def __init__(self):
        self.n, self.rows = 0, []

    def tick(self, tr, ts, pos, last_mid, log):
        for _, s, q, px, name in log[self.n:]:
            k = tr.ix.get(s)
            if name == "BOOK" and k is not None and tr.grp[k] < 7:
                self.rows.append((ts // 100, s, tr.grp[k], q, px))
        self.n = len(log)
        self.grp = {s: tr.grp[k] for k, s in enumerate(tr.syms) if tr.grp[k] < 7}

    def done(self, d, pos, last_mid):
        return dict(takes=self.rows, groups=self.grp)


def one(job):
    d, over = job
    r = replay_named.run(ENTRY, d, over, None, False, Takes())
    return d, r["takes"], r["groups"]


def book(d, sym):
    b1, a1, b2, a2 = (common.col(d, sym, k) for k in ("bid_price_1", "ask_price_1", "bid_price_2", "ask_price_2"))
    return b1, a1, (b1 + a1 + b2 + a2) / 4, common.col(d, sym, "bid_volume_1"), common.col(d, sym, "ask_volume_1")


def patient(takes, b1, a1, fv, vb, va, cut, wait):
    """One product, one day. The entry's takes become a queue of lots still to trade; the patient trader fills the
    queue from the best quote, up to the size shown, on a tick whose cost is at or below cut or once the oldest lot
    has waited wait ticks. A take the other way first cancels lots still queued (neither trade happens).
    Returns the saving against the entry's own prices, the lots cancelled and the lot-ticks waited."""
    by_tick = {}
    for t, q, px in takes:
        by_tick.setdefault(t, []).append((q, px))
    queue, saving, cancelled, waited = [], 0.0, 0, 0                 # queue: [tick, signed lots left, the entry's price]
    last = max(by_tick) if by_tick else -1
    for t in range(min(by_tick, default=0), 10000):
        for q, px in by_tick.get(t, ()):
            while q and queue and queue[0][1] * q < 0:               # opposite lots still waiting: cancel both
                n = min(abs(q), abs(queue[0][1]))
                sgn = 1 if q > 0 else -1
                saving += n * sgn * (px - queue[0][2])                # the entry bought at px and had sold at the queued price, or the reverse
                cancelled += n
                q -= sgn * n
                queue[0][1] += sgn * n
                if not queue[0][1]:
                    queue.pop(0)
            if q:
                queue.append([t, q, px])
        if not queue:
            if t > last:
                break
            continue
        buy = queue[0][1] > 0
        cost, price, room = (a1[t] - fv[t], a1[t], va[t]) if buy else (fv[t] - b1[t], b1[t], vb[t])
        if np.isnan(price) or not (cost <= cut or t - queue[0][0] >= wait):
            continue
        room = int(room)
        while room and queue:
            n = min(room, abs(queue[0][1]))
            saving += n * ((queue[0][2] - price) if buy else (price - queue[0][2]))
            waited += n * (t - queue[0][0])
            room -= n
            queue[0][1] -= n if buy else -n
            if not queue[0][1]:
                queue.pop(0)
    return saving, cancelled, waited


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="22-29")
    ap.add_argument("--out", default=common.RESULTS)
    ap.add_argument("--cut-days", help="take the cost quantiles from these days instead (frozen thresholds for a test block)")
    ap.add_argument("--name", default="patient-size.csv")
    a = ap.parse_args()

    def span(x):
        lo, _, hi = x.partition("-")
        return list(range(int(lo), int(hi or lo) + 1))
    days, cut_days = span(a.days), span(a.cut_days or a.days)
    with ProcessPoolExecutor(4) as ex:
        allruns = {r[0]: r for r in ex.map(one, [(d, (("JUMP_BOT", "None"),)) for d in sorted(set(days) | set(cut_days))])}   # the listening takes only: a jump take cannot wait
    runs = [allruns[d] for d in days]
    costs = {g: [] for g in range(7)}
    for d, _, groups in (allruns[d] for d in cut_days):
        for s, g in groups.items():
            b1, a1, fv, _, _ = book(d, s)
            costs[g].append(np.r_[a1 - fv, fv - b1])
    cut = {q: {g: np.nanquantile(np.concatenate(v), q) for g, v in costs.items()} for q in QUANTILES}
    rows = []
    for d, takes, groups in runs:
        per = {}
        for t, s, g, q, px in takes:
            per.setdefault(s, []).append((t, q, px))
        for s, tk in per.items():
            g, bk = groups[s], book(d, s)
            lots = sum(abs(q) for _, q, _ in tk)
            for n in WAITS:
                for qq in QUANTILES:
                    sav, canc, wt = patient(tk, *bk, cut[qq][g], n)
                    rows.append((d, g, n, qq, lots, sav, canc, wt))
    R = pd.DataFrame(rows, columns=["day", "g", "wait_up_to", "cost_quantile", "lots", "saving", "cancelled", "waited"])
    nd = len(days)
    out = R.groupby(["wait_up_to", "cost_quantile"]).apply(lambda v: pd.Series(dict(
        lots_a_day=v.lots.sum() / nd, saving_a_day=v.saving.sum() / nd, days_ahead=int((v.groupby("day").saving.sum() > 0).sum()),
        worst_day=v.groupby("day").saving.sum().min(), best_day=v.groupby("day").saving.sum().max(), lots_cancelled_a_day=v.cancelled.sum() / nd,
        mean_ticks_waited=v.waited.sum() / v.lots.sum(), **{GROUP[g]: v[v.g == g].saving.sum() / nd for g in range(7)}))).round(1).reset_index()
    out.to_csv(os.path.join(a.out, a.name), index=False)
    pd.set_option("display.width", 250)
    print(out.to_string())
