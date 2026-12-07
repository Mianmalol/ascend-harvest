"""Three structural measurements, all fitted on bot days and then read on the player days.

1. Basket weights and premium: regress basket changes on crop changes (bot days 22-29), then test whether the
   premium over 2 CARROT + 3 POTATO + 1 BROCCOLI, taken against its own slow average, predicts the basket's move.
2. Half-spread against price movement for every product family (days 34-36, the 65-product days).
3. Trend: does the distance of the fair from its own moving average predict the next move?

usage: structure.py   -> results/basket-premium.csv, results/spread-to-move.csv, results/trend-signal.csv
"""
from common import *

SAMPLES = {"bot days 22-29": BOT_FIT, "bot days 30-36": BOT_CHECK, "Round 1 player days": ROUND1, "Round 2 player days": ROUND2}


def fairs(day):
    return pd.DataFrame({p: fair_book(day, p)[0] for p in SPOT})


def premium(F):
    rows = []
    for h in (1, 5, 20, 100):
        X = np.vstack([F[d][list(WEIGHTS)].diff(h).dropna().values[::h] for d in BOT_FIT])
        y = np.concatenate([F[d].VEGGIE_BASKET.diff(h).dropna().values[::h] for d in BOT_FIT])
        w = np.linalg.lstsq(X, y, rcond=None)[0]
        rows.append(dict(measure=f"weights from {h}-tick changes, bot days 22-29", carrot=w[0], potato=w[1], broccoli=w[2],
                         r2=1 - ((y - X @ w) ** 2).sum() / (y ** 2).sum()))
    for name, days in SAMPLES.items():
        acc = {h: [] for h in (50, 200, 500)}
        sd, ac = [], []
        for d in days:
            f = F[d]
            prem = f.VEGGIE_BASKET - sum(w * f[c] for c, w in WEIGHTS.items())
            gap = (prem - prem.ewm(alpha=0.005, adjust=False).mean().shift(1)).iloc[500:]
            sd.append(prem.std()); ac.append(prem.autocorr(200))
            for h in acc:
                y = (f.VEGGIE_BASKET.shift(-h) - f.VEGGIE_BASKET).reindex(gap.index)
                m = y.notna()
                acc[h].append(np.column_stack([gap[m].values, y[m].values]))
        r = dict(measure=f"premium, {name}", premium_sd=np.mean(sd), premium_autocorr_200=np.mean(ac))
        for h, parts in acc.items():
            A = np.vstack(parts)
            r[f"slope_{h}"] = (A[:, 0] * A[:, 1]).sum() / (A[:, 0] ** 2).sum()
            r[f"corr_{h}"] = np.corrcoef(A[:, 0], A[:, 1])[0, 1]
        rows.append(r)
    return pd.DataFrame(rows).round(3)


def spread_to_move():
    rows = []
    for day in (34, 35, 36):
        p = prices(day)
        m1 = (p.bid_price_1 + p.ask_price_1) / 2
        m2 = (p.bid_price_2 + p.ask_price_2) / 2
        p = p.assign(fair=((m1 + m2) / 2).where(m2.notna(), m1), hs=(p.ask_price_1 - p.bid_price_1) / 2)
        for prod, g in p.groupby("product"):
            f = g.set_index(g.timestamp // 100).fair.reindex(range(10000)).ffill()
            fam = (prod.split("_")[0] + " futures" if "_F" in prod else prod.split("_")[0] + " options" if ("_C" in prod or "_P" in prod) else prod)
            rows.append(dict(family=fam, product=prod, half_spread=g.hs.mean(), move_sd_50=(f.shift(-50) - f).std(), move_sd_200=(f.shift(-200) - f).std()))
    R = pd.DataFrame(rows).groupby(["family", "product"]).mean().groupby("family").mean()
    R["half_spread_over_move_50"] = R.half_spread / R.move_sd_50
    return R.round(3).reset_index()


def trend(F):
    rows = []
    for prod in SPOT:
        for name, days in SAMPLES.items():
            r = dict(product=prod, sample=name)
            for h in (50, 200, 1000):
                xs, ys = [], []
                for d in days:
                    f = F[d][prod]
                    x = (f - f.ewm(alpha=0.01, adjust=False).mean()).iloc[300:]
                    y = (f.shift(-h) - f).reindex(x.index)
                    m = y.notna()
                    xs.append(x[m].values[::10]); ys.append(y[m].values[::10])
                x, y = np.concatenate(xs), np.concatenate(ys)
                r[f"corr_{h}"] = np.corrcoef(x, y)[0, 1]
                r[f"slope_{h}"] = (x * y).sum() / (x * x).sum()
            rows.append(r)
    return pd.DataFrame(rows).round(3)


if __name__ == "__main__":
    F = {d: fairs(d) for days in SAMPLES.values() for d in days}
    for name, df in (("basket-premium", premium(F)), ("spread-to-move", spread_to_move()), ("trend-signal", trend(F))):
        df.to_csv(f"{RESULTS}/{name}.csv", index=False)
        print(name); print(df.to_string())
