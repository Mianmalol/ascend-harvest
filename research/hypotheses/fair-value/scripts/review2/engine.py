"""Second reviewer's own engine for rule v0 and the section 13 / 14b variants (commit 87b5d27).

Written from the note's description, not from follow.py / weights.py / exits.py. Reads prices through the
author's common.py loaders (col, futs), the fill exports and close-marks.csv directly.

Differences in construction from the author's engine, on purpose:
  * the tally is the closed form  sum_k side_k * 0.5 ** ((i - (tick_k + 1)) / half_life)  for i >= tick_k + 1,
    not an iterated multiply;
  * one simulator for every variant: per tick a wanted position (or "no opinion") and a reduce-only flag.
EDGE: at exactly one half-life after a single fill the closed form is 0.5 (counts as beyond the threshold); an
iterated product can land a hair under. `edge` shifts the threshold by that hair to show how much hangs on it.
"""
import csv
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import col, futs  # noqa: E402  (loaders only)

FILLS = os.environ.get("HARVEST_FILLS", "/home/user/data/raw/fills")
RESULTS = os.path.join(HERE, "..", "..", "results")
MARKS_CSV = os.path.join(HERE, "..", "..", "..", "derivatives", "futures-curve", "results", "close-marks.csv")
RUN_ORDER = ("issue6/center", "edge-study/center", "basket-flow/control", "issue6/midpoint")
T = 10000
CROPS = ("CARROT", "POTATO", "BROCCOLI")
SPOT_LIMIT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40}
FUT_LIMIT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
BASKET, BASKET_LIMIT = "VEGGIE_BASKET", 30
DAYS = list(range(22, 37))

with open(MARKS_CSV) as fh:
    CLOSE_MARK = {(int(r["day"]), r["symbol"]): float(r["close_mark"]) for r in csv.DictReader(fh)}

_fill_cache = {}


def heard(day):
    """Fills of the one saved run used for this day: tick, product, who, side (+1 = the bot bought from us)."""
    if day not in _fill_cache:
        for run in RUN_ORDER:
            path = f"{FILLS}/{run}/day_{day}.csv"
            if os.path.exists(path):
                raw = pd.read_csv(path, sep=";")
                _fill_cache[day] = pd.DataFrame({"tick": raw["timestamp"].values // 100, "product": raw["product"].values,
                                                 "who": raw["counterparty"].values,
                                                 "side": np.where(raw["quantity"].values < 0, 1, -1),
                                                 "qty": np.abs(raw["quantity"].values)})
                break
        else:
            raise FileNotFoundError(day)
    return _fill_cache[day]


def tally(ticks, sides, half_life, delay=1):
    """Closed-form fading sum, first visible `delay` ticks after the fill."""
    out = np.zeros(T)
    grid = np.arange(T)
    for tk, s in zip(np.asarray(ticks), np.asarray(sides)):
        start = int(tk) + delay
        if start < T:
            out[start:] += s * 0.5 ** ((grid[start:] - start) / half_life)
    return out


def simulate(day, sym, limit, score, thr=0.5, exit_after=None, tiers=1, edge=0.0):
    """Full limit while |score| >= thr. Otherwise hold; or, with exit_after = n ticks, step out (reduce only) in `tiers`
    equal parts at n, 2n, ... ticks after the score last was beyond the threshold (n = 0: at once)."""
    bid, ask = col(day, sym, "b1"), col(day, sym, "a1")
    bsz, asz = col(day, sym, "bid_volume_1"), col(day, sym, "ask_volume_1")
    mid = col(day, sym)
    pos, cash, lots, added_on_exit = 0, 0.0, 0, 0
    last_side, last_loud = 0, None
    hi, lo = thr - edge, -(thr - edge)
    for i in range(T):
        s = score[i]
        want = None
        if s >= hi:
            want, last_side, last_loud = limit, 1, i
        elif s <= lo:
            want, last_side, last_loud = -limit, -1, i
        elif exit_after is not None and last_side != 0:
            since = i - last_loud                       # 1 on the first quiet tick
            step = tiers if exit_after == 0 else min(tiers, since // exit_after)
            if step >= 1:
                keep = int(round(limit * (1 - step / tiers)))
                if abs(pos) > keep:                     # only ever towards zero
                    want = keep if pos > 0 else -keep
        if want is None or want == pos:
            continue
        before = abs(pos)
        if want > pos:
            if ask[i] == ask[i] and asz[i] > 0:
                q = int(min(want - pos, asz[i])); pos += q; cash -= q * ask[i]; lots += q
        else:
            if bid[i] == bid[i] and bsz[i] > 0:
                q = int(min(pos - want, bsz[i])); pos -= q; cash += q * bid[i]; lots += q
        if not (abs(s) >= thr - edge) and abs(pos) > before:
            added_on_exit += 1
    mark = CLOSE_MARK.get((day, sym))
    if mark is None:
        mark = mid[~np.isnan(mid)][-1]
    return cash + pos * mark, lots, added_on_exit


def scores(day, spot_voices, fut_voice=("B47", 1000), delay=1, shift=None):
    """spot_voices: {name: (weight, half_life)}. Returns (per-crop spot score, per-crop futures score, basket score).
    shift: optional {name: ticks} circular time shift of that name's fills (placebo)."""
    f = heard(day)
    spot = {c: np.zeros(T) for c in CROPS}
    bask = np.zeros(T)
    for name, (w, hl) in spot_voices.items():
        g = f[f.who == name]
        tk = g["tick"].values
        if shift and name in shift:
            tk = (tk + shift[name]) % T
        for c in CROPS:
            m = g["product"].values == c
            spot[c] += w * tally(tk[m], g["side"].values[m], hl, delay)
        m = g["product"].values == BASKET
        bask += w * tally(tk[m], g["side"].values[m], hl, delay)
    bask = bask + 0.5 * (spot["CARROT"] + spot["POTATO"] + spot["BROCCOLI"])
    fut = {}
    g = f[f.who == fut_voice[0]]
    for c in CROPS:
        m = g["product"].str.match(c + r"_F\d+$").values
        fut[c] = tally(g["tick"].values[m], g["side"].values[m], fut_voice[1], delay)
    return spot, fut, bask


def day_total(day, spot_voices, exit_units=None, tiers=1, edge=0.0, shift=None, parts=False):
    """exit_units: None = hold (v0); k = exit k look-aheads after quiet (200 ticks spot/basket, 1,000 futures)."""
    spot, fut, bask = scores(day, spot_voices, shift=shift)
    ex_fast = None if exit_units is None else int(exit_units * 200)
    ex_slow = None if exit_units is None else int(exit_units * 1000)
    tot = {"spot": 0.0, "futures": 0.0, "basket": 0.0, "lots": 0, "bad": 0}
    for c in CROPS:
        p, n, bad = simulate(day, c, SPOT_LIMIT[c], spot[c], exit_after=ex_fast, tiers=tiers, edge=edge)
        tot["spot"] += p; tot["lots"] += n; tot["bad"] += bad
        for expiry, sym in futs(day, c):
            if expiry <= day:                           # the contract that expires today is left alone
                continue
            p, n, bad = simulate(day, sym, FUT_LIMIT[c], fut[c], exit_after=ex_slow, tiers=tiers, edge=edge)
            tot["futures"] += p; tot["lots"] += n; tot["bad"] += bad
    p, n, bad = simulate(day, BASKET, BASKET_LIMIT, bask, exit_after=ex_fast, tiers=tiers, edge=edge)
    tot["basket"] += p; tot["lots"] += n; tot["bad"] += bad
    tot["total"] = tot["spot"] + tot["futures"] + tot["basket"]
    return tot if parts else tot["total"]


def lead_weights(block="22-29"):
    """Each bot's mean move at its own stopping tick in one block of results/horizons.csv, over B45's."""
    h = pd.read_csv(f"{RESULTS}/horizons.csv")
    h = h[(h["days"] == block) & (h["kind"] == "spot")]
    stop = {"B45": 200, "B16": 100, "B04": 50, "B29": 20}
    lead = {b: float(h[(h["bot"] == b) & (h["horizon"] == s)]["mean"].iloc[0]) for b, s in stop.items()}
    return {b: (lead[b] / lead["B45"], stop[b]) for b in stop}


V0 = {"B45": (1.0, 200)}
