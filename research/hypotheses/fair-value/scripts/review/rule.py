"""Independent implementation of rule v0 from the docstring + raw CSVs."""
import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, pandas as pd
from load import *

MARKS = marks()

def score_series(ticks, sides, half_life, late=1):
    """Decayed count: a fill at tick t first contributes at tick t+late with weight 1, then halves every half_life ticks."""
    x = np.zeros(N)
    for tk, s in zip(ticks, sides):
        j = int(tk) + late
        if j < N:
            x[j] += s
    k = 0.5 ** (1.0 / half_life)
    out = np.empty(N); acc = 0.0
    for i in range(N):
        acc = acc * k + x[i]
        out[i] = acc
    return out

def simulate(book, score, limit, thr=0.5, avail=None, final_px=None, detail=False):
    """Walk the day. avail: optional (ask_avail, bid_avail) arrays overriding displayed size."""
    bid, ask, mid = book["bid_price_1"], book["ask_price_1"], book["mid_price"]
    bv, av = book["bid_volume_1"], book["ask_volume_1"]
    if avail is not None:
        av, bv = avail
    pos = 0; cash = 0.0; lots = 0; spread = 0.0
    path = np.zeros(N) if detail else None
    for i in range(N):
        s = score[i]
        if s >= thr:
            tgt = limit
        elif s <= -thr:
            tgt = -limit
        else:
            tgt = pos
        if tgt > pos and ask[i] == ask[i] and av[i] > 0:
            q = int(min(tgt - pos, av[i]))
            pos += q; cash -= q * ask[i]; lots += q; spread += q * (ask[i] - mid[i])
        elif tgt < pos and bid[i] == bid[i] and bv[i] > 0:
            q = int(min(pos - tgt, bv[i]))
            pos -= q; cash += q * bid[i]; lots += q; spread += q * (mid[i] - bid[i])
        if detail:
            path[i] = pos
    if final_px is None:
        final_px = mid[~np.isnan(mid)][-1]
    res = dict(pnl=cash + pos * final_px, lots=lots, spread=spread, final_pos=pos, cash=cash)
    if detail:
        res["path"] = path
    return res

def scores(d, t, late=1, hl_spot=200, hl_fut=1000, spot_bot="B45", fut_bot="B47", flip=1):
    A, U = {}, {}
    b45 = t[t.counterparty == spot_bot]; b47 = t[t.counterparty == fut_bot]
    for c in CROPS:
        g = b45[b45["product"] == c]
        A[c] = flip * score_series(g["tick"].values, g["bot_side"].values, hl_spot, late)
        g = b47[b47["product"].str.match(c + r"_F\d+$")]
        U[c] = flip * score_series(g["tick"].values, g["bot_side"].values, hl_fut, late)
    g = b45[b45["product"] == "VEGGIE_BASKET"]
    K = flip * score_series(g["tick"].values, g["bot_side"].values, hl_spot, late) + 0.5 * (A["CARROT"] + A["POTATO"] + A["BROCCOLI"])
    return A, U, K

def run_day(d, t=None, mark="exchange", avail_fn=None, **kw):
    """mark: 'exchange' (close-marks.csv for futures, last mid otherwise), 'mid' (last mid everywhere),
    'liquidate' (last bid for longs / last ask for shorts)."""
    P = prices(d)
    if t is None:
        t, _ = ears(d)
    A, U, K = scores(d, t, **kw)
    out = dict(day=d, spot=0.0, futures=0.0, basket=0.0, lots=0, spread=0.0)
    def one(sym, sc, lim, is_fut):
        book = P[sym]
        fp = None
        if mark == "exchange" and is_fut:
            fp = MARKS.get((d, sym))
        r = simulate(book, sc, lim, avail=avail_fn(d, sym) if avail_fn else None, final_px=fp)
        if mark == "liquidate":
            px = book["bid_price_1"][-1] if r["final_pos"] > 0 else book["ask_price_1"][-1]
            r["pnl"] = r["cash"] + r["final_pos"] * px
        return r
    for c in CROPS:
        r = one(c, A[c], SPOT_LIM[c], False)
        out["spot"] += r["pnl"]; out["lots"] += r["lots"]; out["spread"] += r["spread"]
        for e, s in futures_of(d, c):
            if e <= d:      # expires today
                continue
            r = one(s, U[c], FUT_LIM[c], True)
            out["futures"] += r["pnl"]; out["lots"] += r["lots"]; out["spread"] += r["spread"]
    r = one("VEGGIE_BASKET", K, BASKET_LIM, False)
    out["basket"] = r["pnl"]; out["lots"] += r["lots"]; out["spread"] += r["spread"]
    out["total"] = out["spot"] + out["futures"] + out["basket"]
    return out

if __name__ == "__main__":
    mine = pd.DataFrame([run_day(d) for d in range(22, 37)]).set_index("day")
    auth = pd.read_csv("/home/user/ascend-harvest/research/hypotheses/fair-value/results/follow-per-day.csv").set_index("day")
    cmp = pd.DataFrame({"mine": mine.total.round(0), "author": auth.total, "diff": (mine.total - auth.total).round(1),
                        "lots_mine": mine.lots, "lots_auth": auth.lots,
                        "spot_d": (mine.spot - auth.spot).round(1), "fut_d": (mine.futures - auth.futures).round(1),
                        "bask_d": (mine.basket - auth.basket).round(1)})
    print(cmp.to_string())
    for name, sl in (("22-29", slice(22, 29)), ("30-36", slice(30, 36))):
        print(name, "mine", round(mine.loc[sl, "total"].mean()), "author", round(auth.loc[sl, "total"].mean()),
              "| legs mine fut/spot/basket", [round(mine.loc[sl, k].mean()) for k in ("futures", "spot", "basket")])
    mine.to_pickle(__import__("os").environ.get("REVIEW_SCRATCH", "/tmp/review") + "/mine_base.pkl")
