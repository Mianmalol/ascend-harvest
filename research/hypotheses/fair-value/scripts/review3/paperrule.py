"""Independent check: given only the fills log (what the trader heard and held) and the raw book, what would the paper rule
(B2: aim two short, 2 lots of slack, one lot back at the full limit; decay then add one tick after the fill) have taken on
each tick?  Compare with the BOOK fills in the same log.  No repo code is imported."""
import re, sys
from collections import defaultdict
import numpy as np, pandas as pd
import os
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
LIM = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FL = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
CROPS = list(LIM)[:3]
N = 10000

def decay(ticks_sides, hl):
    x = np.zeros(N + 1)
    for tk, s in ticks_sides:
        if tk + 1 <= N: x[tk + 1] += s                # heard one tick after the fill
    a, acc, out = 0.5 ** (1 / hl), 0.0, np.zeros(N)
    for i in range(N):
        acc = acc * a + x[i]                          # decay, then add
        out[i] = acc
    return out

def check(d, log_path, spot_voices, fut_voices, thr=0.5, lag_ok=0):
    px = pd.read_csv(f"{R3}/prices_round_3_day_{d}.csv", sep=";")
    syms = [s for s in px["product"].unique() if s in LIM or re.fullmatch(r"[A-Z]+_F\d+", s)]
    bk = {}
    for s, g in px[px["product"].isin(syms)].groupby("product"):
        g = g.set_index(g.timestamp // 100).reindex(range(N))
        bk[s] = (g.bid_price_1.values, g.bid_volume_1.values, g.ask_price_1.values, g.ask_volume_1.values)
    L = pd.read_csv(log_path, sep=";"); L["tick"] = L.timestamp // 100
    ears = L[L.counterparty != "BOOK"]
    side = -np.sign(ears.quantity)                    # +1: the name bought from us
    conf = {}
    A = {}
    for c in CROPS:
        A[c] = sum(w * decay(zip(ears.tick[(ears.counterparty == n) & (ears["product"] == c)], side[(ears.counterparty == n) & (ears["product"] == c)]), hl)
                   for n, (w, hl) in spot_voices.items())
        m = ears["product"].str.fullmatch(c + r"_F\d+")
        conf[c + "_F"] = sum(w * decay(zip(ears.tick[(ears.counterparty == n) & m], side[(ears.counterparty == n) & m]), hl) for n, (w, hl) in fut_voices.items())
        conf[c] = A[c]
    b = "VEGGIE_BASKET"
    conf[b] = sum(w * decay(zip(ears.tick[(ears.counterparty == n) & (ears["product"] == b)], side[(ears.counterparty == n) & (ears["product"] == b)]), hl)
                  for n, (w, hl) in spot_voices.items()) + 0.5 * sum(A.values())
    res = dict(day=d, product_ticks=0, same=0, paper_takes=0, trader_takes=0, trader_only=0, paper_only=0, size_differs=0, lots_paper=0, lots_trader=0, near_thr=0)
    examples = []
    for s in syms:
        m = re.fullmatch(r"([A-Z]+)_F(\d+)", s)
        if m:
            lim = FL[m.group(1)]; sc = conf[m.group(1) + "_F"] if int(m.group(2)) > d else None
        else:
            lim = LIM[s]; sc = conf[s]
        g = L[L["product"] == s]
        dq = np.zeros(N); np.add.at(dq, g.tick.values, g.quantity.values)
        start = np.concatenate([[0], np.cumsum(dq)[:-1]]).astype(int)           # position shown to the trader at tick i
        tk = g[g.counterparty == "BOOK"]
        took = np.zeros(N); np.add.at(took, tk.tick.values, tk.quantity.values)
        bb, bv, ba, av = bk[s]
        for i in range(N):
            p = start[i]; want = 0
            if bb[i] == bb[i] and ba[i] == ba[i]:
                c = sc[i] if sc is not None else 0.0
                if c >= thr and p < lim - 4: want = min(lim - 2 - p, av[i])
                elif c <= -thr and p > 4 - lim: want = -min(p + lim - 2, bv[i])
                q = p + want
                if q >= lim: want -= min(q - lim + 1, bv[i])
                elif q <= -lim: want += min(-q - lim + 1, av[i])
            res["product_ticks"] += 1
            if want: res["paper_takes"] += 1; res["lots_paper"] += abs(want)
            if took[i]: res["trader_takes"] += 1; res["lots_trader"] += abs(took[i])
            if want == took[i]: res["same"] += 1
            else:
                near = sc is not None and any(abs(abs(sc[j]) - thr) < 1e-9 for j in range(max(0, i - 4), i + 1))
                # lag: the paper rule wanted this within the last lag_ok ticks (side read late)
                kind = "trader_only" if not want else "paper_only" if not took[i] else "size_differs"
                res[kind] += 1; res["near_thr"] += near
                if len(examples) < 6: examples.append((i, s, int(p), "conf", None if sc is None else round(float(sc[i]), 4), "conf-1", None if sc is None else round(float(sc[i - 1]), 4), "paper", int(want), "trader", int(took[i]), (bb[i], bv[i], ba[i], av[i])))
    return res, examples

if __name__ == "__main__":
    d0, vset = sys.argv[1], sys.argv[2]
    spot = {"B45": (1.0, 200)} if vset == "v0" else {"B45": (1.0, 200), "B16": (1.0, 100), "B04": (1 / 3, 50), "B29": (1 / 3, 20)}
    rows = []
    for d in [int(x) for x in sys.argv[3:]]:
        r, ex = check(d, f"{d0}/day_{d}.csv", spot, {"B47": (1.0, 1000)})
        rows.append(r)
        for e in ex[:4]: print("   ", d, e)
    pd.set_option("display.width", 250); print(pd.DataFrame(rows).set_index("day").to_string())
