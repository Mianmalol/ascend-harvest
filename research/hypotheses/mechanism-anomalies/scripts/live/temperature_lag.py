"""Section 16: the futures follow the temperature reading with a delay, and who trades on it on Day 37.

usage: temperature_lag.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR MY_TRADES_37.csv
Model, fitted on days 22-29 only, per crop: one-tick change of the crop's futures average
    = sum over lags j = 0..44 of w_j * change in x at t-j,   x = (T - T0)^2 / 2,   T = the temperature reading.
T0 is found by grid search on the same days. Everything after that uses the frozen w and T0.
Writes: temperature-lag-weights.csv, temperature-by-day.csv, weather-series.csv, temperature-day37-takes.csv,
temperature-day37-names.csv, temperature-day37-control.csv,
temperature-takes-by-forecast.csv. With HARVEST_LIVE_DAY=38 the live day is Day 38 and the day37 files are named day38.
"""
import sys

import numpy as np
import pandas as pd

import weather_common as wc

LIVE_DIR, TAPE, CACHE, OUT, MY_TRADES = sys.argv[1:6]
LAGS = np.arange(45)
WEATHER = ["temperature", "sunshine", "rainfall", "humidity", "wind_speed", "soil_moisture"]
LIMIT = dict(CARROT=30, POTATO=40, BROCCOLI=15)
THETAS = (2, 3, 4, 5)
DAYS = list(wc.FIT) + list(wc.CHECK) + [wc.LIVE]

D = {}
for d in DAYS:
    P, t, o = wc.panel(d, LIVE_DIR, TAPE, CACHE)
    bid, ask, mid = wc.quotes(P)
    e = dict(P=P, t=t, o=o, bid=bid, ask=ask, mid=mid, T=o["temperature"].astype(float).values, fut={}, avg={})
    for crop in wc.CROPS:
        e["fut"][crop] = wc.far_futures(mid.columns, crop, d)
        e["avg"][crop] = mid[e["fut"][crop]].mean(axis=1).values
    D[d] = e
IDX = np.arange(60, 9990)


def design(x):
    dx = np.diff(x, prepend=x[0])
    return np.column_stack([dx[IDX - j] for j in LAGS])


def fit(crop, T0, days=wc.FIT):
    X = np.vstack([design((D[d]["T"] - T0) ** 2 / 2) for d in days])
    y = np.concatenate([np.diff(D[d]["avg"][crop], prepend=D[d]["avg"][crop][0])[IDX] for d in days])
    w = np.linalg.lstsq(X, y, rcond=None)[0]
    return w, 1 - ((y - X @ w) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def forecast(T, T0, w, H, span=50):
    """Expected change of the futures average over the next H ticks from readings up to t; later readings are
    replaced by the slow level of x (EMA span 50)."""
    x = (T - T0) ** 2 / 2
    level = pd.Series(x).ewm(span=span, adjust=False).mean().values
    ww = np.concatenate([w, np.zeros(H)])
    k = ww[H:H + len(w)] - w
    p = np.zeros(len(T))
    for i, ki in enumerate(k):
        p[i:] += ki * x[:len(T) - i]
    p -= k.sum() * level
    p[:60] = 0
    return p


def component(T, T0, w):
    dx = np.diff((T - T0) ** 2 / 2, prepend=0.0)
    dx[0] = 0
    c = np.zeros(len(T))
    for j, wj in enumerate(w):
        c[j:] += wj * dx[:len(T) - j]
    return np.cumsum(c)


# ---- fit on days 22-29
MODEL, rows = {}, []
for crop in wc.CROPS:
    grid = [(T0, fit(crop, T0)[1]) for T0 in np.arange(12, 20.01, 0.5)]
    T0 = max(grid, key=lambda r: r[1])[0]
    T0 = max([(t, fit(crop, t)[1]) for t in np.arange(T0 - 0.5, T0 + 0.51, 0.1)], key=lambda r: r[1])[0]
    w, r2 = fit(crop, T0)
    MODEL[crop] = (T0, w)
    rows += [dict(crop=crop, T0=round(T0, 1), lag=j, weight=wj, sum_of_weights=w.sum(), r2_one_tick_fit=r2,
                  r2_if_T0_were_15p5=fit(crop, 15.5)[1]) for j, wj in enumerate(w)]
pd.DataFrame(rows).round(5).to_csv(f"{OUT}/temperature-lag-weights.csv", index=False)

# ---- every weather series, days 22-29: one-tick change on 45 lags of the series' change, adjusted R2 per day
rows = []
for d in wc.FIT:
    e = D[d]
    targets = {}
    for crop in wc.CROPS:
        targets[crop + " futures"] = e["avg"][crop]
        targets[crop + " spot"] = e["mid"][crop].values
    targets["VEGGIE_BASKET"] = e["mid"]["VEGGIE_BASKET"].values
    for series in WEATHER:
        X = np.column_stack([design(e["o"][series].astype(float).values), np.ones(len(IDX))])
        for name, m in targets.items():
            y = np.diff(m, prepend=m[0])[IDX]
            b = np.linalg.lstsq(X, y, rcond=None)[0]
            rows.append(dict(day=d, series=series, target=name,
                             adj_r2=1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum() - len(LAGS) / len(IDX)))
pd.DataFrame(rows).round(5).to_csv(f"{OUT}/weather-series.csv", index=False)

# ---- per day and crop: sensitivity, forecast quality, share explained, taker on the 10-tick forecast
rows = []
for d in DAYS:
    e = D[d]
    T = e["T"]
    for crop in wc.CROPS:
        T0, w = MODEL[crop]
        m = e["avg"][crop]
        dm = np.diff(m, prepend=m[0])
        filt = np.convolve(np.diff(T, prepend=T[0]), w / w.sum())[:10000]      # delayed temperature change, per degree
        X = design((T - T0) ** 2 / 2)
        r = dict(day=d, block=wc.block(d), crop=crop, mean_temperature=T.mean(),
                 points_per_degree=np.polyfit(filt[100:], dm[100:], 1)[0],
                 points_per_degree_first_half=np.polyfit(filt[100:5000], dm[100:5000], 1)[0],
                 points_per_degree_second_half=np.polyfit(filt[5000:], dm[5000:], 1)[0],
                 temperature_first_half=T[:5000].mean(), temperature_second_half=T[5000:].mean(),
                 r2_one_tick=1 - ((dm[IDX] - X @ w) ** 2).sum() / ((dm[IDX] - dm[IDX].mean()) ** 2).sum(),
                 half_spread=((e["ask"][e["fut"][crop]] - e["bid"][e["fut"][crop]]) / 2).mean().mean())
        for H in (5, 10, 20):
            p = forecast(T, T0, w, H)
            i = np.arange(100, 10000 - H)
            r[f"forecast_corr_{H}"] = np.corrcoef(p[i], m[i + H] - m[i])[0, 1]
            r[f"forecast_sd_{H}"] = p[i].std()
        C = component(T, T0, w)
        for H in (10, 50, 200, 1000):
            i = np.arange(100, 10000 - H, max(1, H // 5))
            c = np.corrcoef(m[i + H] - m[i], C[i + H] - C[i])[0, 1]
            r[f"share_explained_{H}"] = np.sign(c) * c * c
        p = forecast(T, T0, w, 10)
        for th in THETAS:
            pnl = lots = 0
            for s in e["fut"][crop]:
                bb, aa = e["bid"][s].values, e["ask"][s].values
                bv, av = e["P"]["bid_volume_1"][s].fillna(0).values, e["P"]["ask_volume_1"][s].fillna(0).values
                pos, cash = 0, 0.0
                for i in np.nonzero(np.abs(p) > th)[0]:
                    target = LIMIT[crop] if p[i] > 0 else -LIMIT[crop]
                    if pos < target:
                        q = int(min(target - pos, av[i])); cash -= q * aa[i]; pos += q; lots += q
                    elif pos > target:
                        q = int(min(pos - target, bv[i])); cash += q * bb[i]; pos -= q; lots += q
                pnl += cash + pos * (bb[-1] + aa[-1]) / 2
            r[f"taker_pnl_theta_{th}"], r[f"taker_lots_theta_{th}"] = pnl, lots
        rows.append(r)
pd.DataFrame(rows).round(4).to_csv(f"{OUT}/temperature-by-day.csv", index=False)

# ---- every day: of the lots that took a bot quote in the futures, what share were buys, by where the forecast pointed
BINS = [-99, -2, -1, -0.5, 0.5, 1, 2, 99]
rows = []
for d in DAYS:
    e = D[d]
    for crop in wc.CROPS:
        p = forecast(e["T"], *MODEL[crop], 10)
        g = e["t"][e["t"].symbol.isin(e["fut"][crop])]
        i = g.tick.values.astype(int)
        a = np.array([e["ask"][s].values[k] for s, k in zip(g.symbol, i)])
        b = np.array([e["bid"][s].values[k] for s, k in zip(g.symbol, i)])
        side = np.where(g.price.values >= a, 1, np.where(g.price.values <= b, -1, 0))
        f = pd.DataFrame(dict(bin=pd.cut(p[i], BINS), buy=g.quantity.values * (side > 0), sell=g.quantity.values * (side < 0)))
        for k, h in f.groupby("bin", observed=True):
            rows.append(dict(day=d, block=wc.block(d), crop=crop, forecast_from=k.left, forecast_to=k.right, buy_lots=h.buy.sum(), sell_lots=h.sell.sum()))
pd.DataFrame(rows).to_csv(f"{OUT}/temperature-takes-by-forecast.csv", index=False)

# ---- Day 37: do the takes on the tape, and the named counterparties of our own fills, agree with the forecast?
e = D[wc.LIVE]
F = {c: forecast(e["T"], *MODEL[c], 10) for c in wc.CROPS}
mid, bid, ask = e["mid"], e["bid"], e["ask"]
tp = e["t"][e["t"].symbol.isin([s for c in wc.CROPS for s in e["fut"][c]])].copy()
tp["crop"] = tp.symbol.str.split("_").str[0]
tk = tp.tick.values.astype(int)
tp["side"] = np.where(tp.price.values >= [ask[s].values[i] for s, i in zip(tp.symbol, tk)], 1,
                      np.where(tp.price.values <= [bid[s].values[i] for s, i in zip(tp.symbol, tk)], -1, 0))
tp = tp[tp.side != 0].copy()
tp["forecast"] = [F[c][i] for c, i in zip(tp.crop, tp.tick.astype(int))]
tp["their_way"] = tp.forecast * tp.side
for H in (10, 100, 500):
    tp[f"gain_{H}"] = [(mid[s].values[min(i + H, 9999)] - px) * sd for s, i, px, sd in zip(tp.symbol, tp.tick.astype(int), tp.price, tp.side)]
tp["forecast_points"] = pd.cut(tp.their_way, [-99, -1.5, -0.5, 0.5, 1.5, 99],
                               labels=["against by 1.5+", "against by 0.5 to 1.5", "within 0.5", "with by 0.5 to 1.5", "with by 1.5+"])


def wmean(g, col):
    return (g.quantity * g[col]).sum() / g.quantity.sum()


def wcorr(a, b, w):
    c = np.cov(a, b, aweights=w)
    return c[0, 1] / np.sqrt(c[0, 0] * c[1, 1])


out = [dict(crop="all", forecast_points=k, lots=g.quantity.sum(), gain_10=wmean(g, "gain_10"), gain_100=wmean(g, "gain_100"),
            gain_500=wmean(g, "gain_500"), total_500=(g.quantity * g.gain_500).sum())
       for k, g in tp.groupby("forecast_points", observed=True)]
out += [dict(crop=c, forecast_points="correlation of side with forecast, by lots", lots=g.quantity.sum(),
             gain_10=wcorr(g.side, g.forecast, g.quantity)) for c, g in tp.groupby("crop")]
pd.DataFrame(out).round(3).to_csv(f"{OUT}/temperature-day{wc.LIVE}-takes.csv", index=False)

my = pd.read_csv(MY_TRADES, sep=";")
my = my[my.symbol.isin([s for c in wc.CROPS for s in e["fut"][c]])].copy()
my["tick"] = (my.timestamp // 100).astype(int)
my["crop"] = my.symbol.str.split("_").str[0]
my["name"] = np.where(my.buyer == "SUBMISSION", my.seller, my.buyer)
my["side"] = np.where(my.buyer == "SUBMISSION", -1, 1)                      # the counterparty's direction
my["forecast"] = [F[c][i] for c, i in zip(my.crop, my.tick)]
for H in (10, 100, 500):
    my[f"gain_{H}"] = [(mid[s].values[min(i + H, 9999)] - px) * sd for s, i, px, sd in zip(my.symbol, my.tick, my.price, my.side)]
my["group"] = np.where(my.name.str.match(r"^B\d+$"), "all bots", "all players")
rows = []
for key in ("group", "name"):
    for k, g in my.groupby(key):
        if g.quantity.sum() < 60:
            continue
        rows.append(dict(counterparty=k, fills=len(g), lots=g.quantity.sum(),
                         share_of_lots_with_forecast=(g.quantity * (g.forecast * g.side > 0)).sum() / g.quantity.sum(),
                         corr_side_forecast=np.corrcoef(g.side, g.forecast)[0, 1] if g.side.nunique() > 1 else np.nan,
                         forecast_their_way=wmean(g.assign(v=g.forecast * g.side), "v"),
                         their_gain_10=wmean(g, "gain_10"), their_gain_100=wmean(g, "gain_100"), their_gain_500=wmean(g, "gain_500")))
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/temperature-day{wc.LIVE}-names.csv", index=False)

# ---- Day 37: does the forecast account for "prices follow recent taking" (section 14)?
rows = []
z = lambda v: (v - v.mean()) / v.std()
for crop in wc.CROPS:
    m, flow = e["avg"][crop], np.zeros(10000)
    g = tp[tp.crop == crop]
    np.add.at(flow, g.tick.values.astype(int), (g.side * g.quantity).values)
    cf = np.cumsum(flow)
    for H in (5, 20, 100):
        p = forecast(e["T"], *MODEL[crop], min(H, 20))
        i = np.arange(200, 10000 - H)
        y, x_flow, x_fc = z(m[i + H] - m[i]), z(cf[i] - cf[i - H]), z(p[i])
        co = lambda X: np.linalg.lstsq(np.column_stack([np.ones(len(y))] + X), y, rcond=None)[0][1:]
        both = co([x_flow, x_fc])
        rows.append(dict(crop=crop, ticks=H, taking_alone=co([x_flow])[0], taking_with_forecast=both[0],
                         forecast_with_taking=both[1], forecast_alone=co([x_fc])[0], corr_taking_forecast=np.corrcoef(x_flow, x_fc)[0, 1]))
pd.DataFrame(rows).round(3).to_csv(f"{OUT}/temperature-day{wc.LIVE}-control.csv", index=False)
