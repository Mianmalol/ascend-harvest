"""Can the basket's next move be read from the book alone, with everything fitted on bot-only days?

Features known at tick t: the basket premium against its slow average, the gap between the bots' two quote layers,
the basket's distance from its own moving average (trend), the same trend built from the crops, the size imbalance
at the best quotes, and the scaled slow flow of the basket and of the crops. Target: change of the basket's
two-level fair over the next 200 ticks. Least squares on bot days 22-29 (every 10th tick); the taker threshold is
picked on those days too. Days 30-36 check stability; the six player days are scored once and never fitted.

The taker holds +30 baskets when the forecast is at or above the threshold, -30 at or below minus the threshold,
taking the bots' best quote (at most its displayed size per tick). Research simulation, no price impact modelled.

usage: book_signal.py   -> results/book-signal.csv
"""
from common import *
from follower_sim import LIMIT

H = 200
SETS = {"book only": ["premium_gap", "layer_gap", "trend", "crop_trend", "size_imbalance"],
        "book and flow": ["premium_gap", "layer_gap", "trend", "crop_trend", "size_imbalance", "basket_flow", "crop_flow"]}
SAMPLES = {"bot days 22-29 (fit)": BOT_FIT, "bot days 30-36 (check)": BOT_CHECK, "Round 1 player days": ROUND1, "Round 2 player days": ROUND2}
_c = {}


def feats(day):
    if day in _c:
        return _c[day]
    f, b = fair_book(day, "VEGGIE_BASKET")
    crops = {c: fair_book(day, c)[0] for c in WEIGHTS}
    synth = sum(w * crops[c] for c, w in WEIGHTS.items())
    prem = f - synth
    X = pd.DataFrame(index=f.index)
    X["premium_gap"] = prem - prem.ewm(alpha=0.005, adjust=False).mean()
    m1, m2 = (b.bid_price_1 + b.ask_price_1) / 2, (b.bid_price_2 + b.ask_price_2) / 2
    X["layer_gap"] = (m1 - m2).fillna(0)
    X["trend"] = f - f.ewm(alpha=0.01, adjust=False).mean()
    X["crop_trend"] = synth - synth.ewm(alpha=0.01, adjust=False).mean()
    X["size_imbalance"] = ((b.bid_volume_1 - b.ask_volume_1) / (b.bid_volume_1 + b.ask_volume_1)).fillna(0)
    X["basket_flow"] = frame(day, "VEGGIE_BASKET")[0].slow.values
    X["crop_flow"] = sum(frame(day, c)[0].slow.values for c in WEIGHTS)
    y = f.shift(-H) - f
    q = quotes(day, "VEGGIE_BASKET")
    _c[day] = (X, y, q)
    return _c[day]


def fit(cols):
    A, Y = [], []
    for d in BOT_FIT:
        X, y, _ = feats(d)
        m = y.notna().values & (np.arange(len(y)) >= 500) & (np.arange(len(y)) % 10 == 0)
        A.append(X[cols].values[m]); Y.append(y.values[m])
    A, Y = np.vstack(A), np.concatenate(Y)
    return np.linalg.lstsq(A, Y, rcond=None)[0]


def taker(day, cols, w, th):
    X, y, q = feats(day)
    z = X[cols].values @ w
    pos, cash, lots, lim = 0, 0.0, 0, LIMIT["VEGGIE_BASKET"]
    for t in range(500, 10000):
        target = lim if z[t] >= th else -lim if z[t] <= -th else pos
        if target > pos:
            k = min(target - pos, int(q["av"][t])); cash -= k * q["ask"][t]; pos += k; lots += k
        elif target < pos:
            k = min(pos - target, int(q["bv"][t])); cash += k * q["bid"][t]; pos -= k; lots += k
    return cash + pos * q["fair"][-1], lots


if __name__ == "__main__":
    rows = []
    for name, cols in SETS.items():
        w = fit(cols)
        print(name, dict(zip(cols, np.round(w, 3))))
        grid = {th: np.mean([taker(d, cols, w, th)[0] for d in BOT_FIT]) for th in (2, 4, 6, 8, 10, 12)}
        th = max(grid, key=grid.get)
        print("  threshold grid on days 22-29:", {k: round(v) for k, v in grid.items()}, "picked", th)
        for sample, days in SAMPLES.items():
            cors, pnls, lots = [], [], []
            for d in days:
                X, y, _ = feats(d)
                m = y.notna().values & (np.arange(len(y)) >= 500)
                cors.append(np.corrcoef(X[cols].values[m] @ w, y.values[m])[0, 1])
                p, l = taker(d, cols, w, th); pnls.append(p); lots.append(l)
            rows.append(dict(features=name, sample=sample, forecast_corr_200=np.mean(cors), threshold=th, taker_pnl_per_day=np.mean(pnls),
                             days_up=f"{sum(p > 0 for p in pnls)}/{len(pnls)}", lots_per_day=np.mean(lots),
                             by_day=" ".join(f"{p:.0f}" for p in pnls)))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS, "book-signal.csv"), index=False, float_format="%.3f")
    print(out.to_string())
