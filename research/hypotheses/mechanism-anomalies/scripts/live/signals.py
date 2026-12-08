"""Section 15: what a trader can see at a tick, against (a) the lots taken from the makers on that tick and
(b) the price change that follows, per futures contract, on bot days 22-36 and on Day 37.

usage: signals.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT.csv
One row per day, crop and signal: correlation of the signal with the signed lots taken on the same tick, and with the
contract's own mid change over the next 20, 100 and 500 ticks. Contracts of a crop are pooled. Needs HARVEST_DATA.
Every signal uses the bots' book and the observations row at tick t or earlier; nothing is fitted.
"""
import os
import pickle
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "order-flow", "scripts"))
import load                      # noqa: E402

LIVE_DIR, TAPE, CACHE, OUT = sys.argv[1:5]
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
OPT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_([CP])(\d*)_(\d+)$")
CROPS = ("CARROT", "POTATO", "BROCCOLI")
COLS = ["bid_price_1", "ask_price_1", "bid_price_2", "ask_price_2", "bid_volume_1", "ask_volume_1", "bid_volume_2", "ask_volume_2"]
WEATHER = ["temperature", "sunshine", "rainfall", "humidity", "wind_speed", "soil_moisture"]
HORIZONS = (20, 100, 500)
OLD_SERIES_EXPIRY = 33          # the series without an expiry in its name


def day_files(day):
    if day == 37:
        return (pd.read_csv(f"{LIVE_DIR}/prices_day_37.csv", sep=";"), pd.read_csv(TAPE, sep=";"),
                pd.read_csv(f"{LIVE_DIR}/observations_day_37.csv", sep=";"))
    return load.prices(day), load.trades(day), load.obs(day)


def panel(day):
    f = f"{CACHE}/signals_panel_{day}.pkl"
    if os.path.exists(f):
        return pickle.load(open(f, "rb"))
    p, t, o = day_files(day)
    p["tick"] = p.timestamp // 100
    P = {c: p.pivot(index="tick", columns="product", values=c).reindex(range(10000)).astype("float64") for c in COLS}
    t = t[["timestamp", "symbol", "price", "quantity"]].copy()
    t["tick"] = t.timestamp // 100
    out = (P, t, o.reset_index(drop=True))
    pickle.dump(out, open(f, "wb"))
    return out


def ema(x, span):
    return x.ewm(span=span, adjust=False).mean()


def taken(t, sym, bid, ask):
    """Signed lots taken from the makers per tick: prints at or through a bot quote, signed by which quote."""
    g = t[t.symbol == sym]
    i = g.tick.values.astype(int)
    b, a, px, q = bid[i], ask[i], g.price.values, g.quantity.values
    side = np.where(px >= a, 1, np.where(px <= b, -1, 0))
    f = np.zeros(10000)
    np.add.at(f, i, side * q)
    return f


def implied_forward(mid, crop, day):
    """Forward implied by calls minus puts of the series that has a future of the same expiry, and that future's name."""
    best = None
    series = {}
    for s in mid.columns:
        m = OPT.match(s)
        if m and m.group(1) == crop:
            series.setdefault(int(m.group(3)) if m.group(3) else OLD_SERIES_EXPIRY, {}).setdefault(int(m.group(4)), {})[m.group(2)] = s
    for exp, ks in series.items():
        fut = f"{crop}_F{exp}"
        if fut in mid.columns and exp > day:
            pairs = [(k, v["C"], v["P"]) for k, v in ks.items() if "C" in v and "P" in v]
            if pairs:
                best = (pd.concat([k + mid[c] - mid[p] for k, c, p in pairs], axis=1).mean(axis=1), fut)
    return best


def corr(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 100 or a[ok].std() == 0 or b[ok].std() == 0:
        return np.nan
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


rows = []
for day in range(22, 38):
    P, t, o = panel(day)
    bid, ask = P["bid_price_1"].ffill().bfill(), P["ask_price_1"].ffill().bfill()
    mid = (bid + ask) / 2
    mid2 = ((P["bid_price_2"] + P["ask_price_2"]) / 2)
    favg = {}
    futs = {}
    for crop in CROPS:
        futs[crop] = [s for s in mid.columns if FUT.match(s) and s.startswith(crop) and int(FUT.match(s).group(2)) > day]
        favg[crop] = mid[futs[crop]].mean(axis=1)
    for crop in CROPS:
        fs = futs[crop]
        spot = mid[crop]
        others = [c for c in CROPS if c != crop]
        common = {
            "crop: futures minus spot, less slow average": (favg[crop] - spot) - ema(favg[crop] - spot, 200),
            "spot leads: spot 5-tick move minus futures'": spot.diff(5) - favg[crop].diff(5),
            "other crops: 5-tick move": sum(favg[c].diff(5) / favg[c].diff(5).std() for c in others) / 2,
        }
        fw = implied_forward(mid, crop, day)
        if fw is not None:
            gap = fw[0] - mid[fw[1]]
            common["options: implied forward minus future, less slow average"] = gap - ema(gap, 200)
        for w in WEATHER:
            common[f"weather: 1-tick change in {w}"] = o[w].astype(float).diff(1)
        acc = {}
        for s in fs:
            m = mid[s]
            sib = m - mid[[x for x in fs if x != s]].mean(axis=1)
            oi = o[f"oi_{s}"].astype(float) if f"oi_{s}" in o else None
            b1, a1, b2, a2 = (P[c][s] for c in ("bid_volume_1", "ask_volume_1", "bid_volume_2", "ask_volume_2"))
            sig = {
                "last move: mid, 1 tick": m.diff(1), "last move: mid, 5 ticks": m.diff(5), "last move: mid, 20 ticks": m.diff(20),
                "last move: ask alone, 1 tick": ask[s].diff(1), "last move: bid alone, 1 tick": bid[s].diff(1),
                "distance: mid minus 20-tick average": m - ema(m, 20), "distance: mid minus 200-tick average": m - ema(m, 200),
                "outer layer: second-level mid minus first": mid2[s] - m,
                "siblings: contract minus the crop's other futures, less slow average": sib - ema(sib, 200),
                "book: bid size minus ask size, level 1": (b1 - a1) / (b1 + a1), "book: bid size minus ask size, level 2": (b2 - a2) / (b2 + a2),
            }
            if oi is not None:
                sig["makers' inventory: minus its slow average"] = oi - ema(oi, 200)
                sig["makers' inventory: change over 20 ticks"] = oi.diff(20)
            sig.update(common)
            flow = taken(t, s, bid[s].values, ask[s].values)
            mv = m.values
            fwd = {h: np.concatenate([mv[h:] - mv[:-h], np.full(h, np.nan)]) for h in HORIZONS}
            for name, x in sig.items():
                a = acc.setdefault(name, {"x": [], "flow": [], **{h: [] for h in HORIZONS}})
                v = np.asarray(x, dtype=float).copy()
                v[:200] = np.nan                                   # let the slow averages settle
                a["x"].append(v); a["flow"].append(flow)
                for h in HORIZONS:
                    a[h].append(fwd[h])
        for name, a in acc.items():
            x = np.concatenate(a["x"]); fl = np.concatenate(a["flow"])
            active = fl != 0
            row = dict(day=day, crop=crop, signal=name, sd=float(np.nanstd(x)), with_taking=corr(x, fl),
                       with_taking_direction=corr(x[active], np.sign(fl[active])), lots=float(np.abs(fl).sum()))
            for h in HORIZONS:
                row[f"with_next_{h}"] = corr(x, np.concatenate(a[h]))
            rows.append(row)
    print(day, flush=True)
R = pd.DataFrame(rows).round(5)
R.to_csv(OUT, index=False)
