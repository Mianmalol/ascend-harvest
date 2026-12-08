"""Reviewer's own loaders (independent of the repository scripts)."""
import re
import numpy as np
import pandas as pd

FUTRE = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
CROPS = ("CARROT", "POTATO", "BROCCOLI")


def live_dir(d):
    return f"/home/user/data/raw/day{d}"


def bot_file(kind, d):
    return f"/home/user/data/raw/round_3/round_3/{kind}_round_3_day_{d}.csv"


def load_book(path):
    p = pd.read_csv(path, sep=";")
    p["tick"] = (p.timestamp // 100).astype(int)
    W = {}
    for c in ("bid_price_1", "ask_price_1", "bid_volume_1", "ask_volume_1"):
        W[c] = p.pivot(index="tick", columns="product", values=c).reindex(range(10000))
    W["mid"] = (W["bid_price_1"] + W["ask_price_1"]) / 2
    W["mid_col"] = p.pivot(index="tick", columns="product", values="mid_price").reindex(range(10000))
    return W


def classify(symbols, ticks, prices, W):
    """+1 taker bought (price at/through best ask), -1 sold (at/through best bid), 0 otherwise; at: exactly at best."""
    a = W["ask_price_1"].values
    b = W["bid_price_1"].values
    col = {s: j for j, s in enumerate(W["ask_price_1"].columns)}
    j = np.array([col[s] for s in symbols])
    aa = a[ticks, j]
    bb = b[ticks, j]
    side = np.where(prices >= aa, 1, np.where(prices <= bb, -1, 0))
    at = np.where(side > 0, prices == aa, np.where(side < 0, prices == bb, False))
    return side, at, aa, bb


def tape_minus_ours(d, W):
    """Remove our own takes (bought at/above best ask, sold at/below best bid) from the anonymous tape, 1:1 match."""
    t = pd.read_csv(f"{live_dir(d)}/trades_day_{d}.csv", sep=";")
    m = pd.read_csv(f"{live_dir(d)}/my_trades_day_{d}.csv", sep=";")
    t["tick"] = (t.timestamp // 100).astype(int)
    m["tick"] = (m.timestamp // 100).astype(int)
    we_buy = (m.buyer == "SUBMISSION").values
    a = W["ask_price_1"]
    b = W["bid_price_1"]
    aa = np.array([a.at[k, s] for k, s in zip(m.tick, m.symbol)])
    bb = np.array([b.at[k, s] for k, s in zip(m.tick, m.symbol)])
    took = np.where(we_buy, m.price.values >= aa, m.price.values <= bb)
    ours = m[took]
    # also check every one of our fills (takes or not) appears on the tape
    from collections import Counter
    tape_keys = Counter(zip(t.timestamp, t.symbol, t.price.astype(float), t.quantity))
    all_keys = Counter(zip(m.timestamp, m.symbol, m.price.astype(float), m.quantity))
    unmatched_all = sum(max(0, v - tape_keys.get(k, 0)) for k, v in all_keys.items())
    need = Counter(zip(ours.timestamp, ours.symbol, ours.price.astype(float), ours.quantity))
    keep = np.ones(len(t), bool)
    for idx, k in enumerate(zip(t.timestamp, t.symbol, t.price.astype(float), t.quantity)):
        if need.get(k, 0) > 0:
            need[k] -= 1
            keep[idx] = False
    info = dict(our_takes=len(ours), our_take_lots=int(ours.quantity.sum()), removed=int((~keep).sum()),
                removed_lots=int(t.quantity[~keep].sum()), unmatched_takes=sum(need.values()),
                our_fills=len(m), our_fills_unmatched_on_tape=unmatched_all)
    return t[keep].reset_index(drop=True), t, m, info


def far_futures(cols, crop, d):
    return sorted([s for s in cols if FUTRE.match(s) and s.startswith(crop + "_") and int(FUTRE.match(s).group(2)) > d],
                  key=lambda s: int(FUTRE.match(s).group(2)))


def kind(sym):
    if re.match(r"^(CARROT|POTATO|BROCCOLI)_F\d+$", sym):
        return "futures"
    if re.match(r"^(CARROT|POTATO|BROCCOLI)_[CP]\d*_\d+$", sym):
        return "options"
    if sym == "VEGGIE_BASKET":
        return "basket"
    return "crops"


def frozen_lag_model():
    W = pd.read_csv("/home/user/ascend-harvest/research/hypotheses/mechanism-anomalies/results/temperature-lag-weights.csv")
    return {c: (float(g.T0.iloc[0]), g.sort_values("lag").weight.values) for c, g in W.groupby("crop")}


def forecast_direct(T, T0, w, H, span=50):
    """Independent form: E[m(t+H) - m(t)] where m(t) = sum_j w_j x(t-j) (+const),
    x(s) for s > t replaced by EMA(span) of x up to t. NaN where history is short (< len(w))."""
    x = (T - T0) ** 2 / 2
    n = len(x)
    L = len(w)
    alpha = 2.0 / (span + 1)
    lev = np.empty(n)
    lev[0] = x[0]
    for i in range(1, n):
        lev[i] = alpha * x[i] + (1 - alpha) * lev[i - 1]
    out = np.full(n, np.nan)
    for t in range(L - 1, n):
        fut = 0.0
        for j in range(L):
            s = t + H - j
            fut += w[j] * (x[s] if s <= t else lev[t])
        now = np.dot(w, x[t - np.arange(L)])
        out[t] = fut - now
    return out
