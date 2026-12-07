"""Distributions a naive market model gets wrong, from the published books and tape of the bot days.

Naive model: one fair value that moves by small normal steps, quoted at a fixed width and size, traded by
arrivals of one typical size. Writes, for days 22-29 (discovery) and 30-36 (check):
  results/quote-structure.csv   share of ticks at each spread and each size, per product and quote level
  results/tape-sizes.csv        share of prints at each size, per product
  results/tick-changes.csv      histogram of one-tick changes in fair value, per product
  results/jumps.csv             every one-tick change of more than 10 in BROCCOLI's fair value
  results/jump-decay.csv        share of a jump still in the price h ticks later, per sample
  results/jump-linked.csv       move of each linked contract around a jump, in the jump's direction
Data root: $HARVEST_DATA, read through the order-flow study's loader.
"""
import os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "order-flow", "scripts"))
import load

RES = os.path.join(HERE, "..", "results")
SPOT = ("VEGGIE_BASKET", "CARROT", "POTATO", "BROCCOLI")
SAMPLES = {"days 22-29": range(22, 30), "days 30-36": range(30, 37)}
JUMP = 10.0


def fair(b):
    f = (b.bid_price_1 + b.ask_price_1 + b.bid_price_2 + b.ask_price_2) / 4
    return f.fillna((b.bid_price_1 + b.ask_price_1) / 2)


def shares(values, **labels):
    vc = pd.Series(values).dropna().astype(int).value_counts(normalize=True).sort_index()
    return [dict(labels, value=int(k), share=round(float(v), 5)) for k, v in vc.items()]


def main():
    quote, tape, ticks, jumps, linked = [], [], [], [], []
    decay = {s: {} for s in SAMPLES}
    horizons = (1, 5, 10, 20, 50, 100, 200, 400, 700, 1000)
    around = list(range(-5, 6)) + [10, 20, 50, 100, 200]
    for sample, days in SAMPLES.items():
        books = {p: [load.book(d, p) for d in days] for p in SPOT}
        for p in SPOT:
            b = pd.concat(books[p])
            for lvl in (1, 2):
                quote += shares(b[f"ask_price_{lvl}"] - b[f"bid_price_{lvl}"], sample=sample, product=p, level=lvl, kind="spread")
                quote += shares(pd.concat([b[f"bid_volume_{lvl}"], b[f"ask_volume_{lvl}"]]), sample=sample, product=p, level=lvl, kind="size")
            tr = pd.concat([load.trades(d) for d in days])
            tape += shares(tr[tr.symbol == p].quantity, sample=sample, product=p)
            ch = np.concatenate([np.diff(fair(x).values) for x in books[p]])
            ch = ch[~np.isnan(ch)]
            edges = np.arange(-45.125, 45.25, 0.25)
            hist = np.histogram(ch, bins=edges)[0]
            sd = 1.4826 * np.median(np.abs(ch - np.median(ch)))
            for lo, n in zip(edges[:-1], hist):
                if n:
                    ticks.append(dict(sample=sample, product=p, change=round(lo + 0.125, 3), ticks=int(n), robust_sd=round(sd, 4), total=len(ch)))
        for d, b in zip(days, books["BROCCOLI"]):
            f = fair(b).ffill().values
            r = np.diff(f)
            p_all = load.prices(d)
            futs = sorted(x for x in p_all["product"].unique() if x.startswith("BROCCOLI_F"))
            series = {"BROCCOLI": f, "VEGGIE_BASKET": fair(load.book(d, "VEGGIE_BASKET")).ffill().values,
                      "nearest BROCCOLI future": load.book(d, futs[0]).mid_price.ffill().values,
                      "farthest BROCCOLI future": load.book(d, futs[-1]).mid_price.ffill().values}
            for t in np.flatnonzero(np.abs(r) > JUMP):
                jumps.append(dict(sample=sample, day=d, tick=int(t), change=float(r[t])))
                s, size = np.sign(r[t]), abs(r[t])
                for h in horizons:
                    if t + h < len(f):
                        decay[sample].setdefault(h, []).append(s * (f[t + h] - f[t]) / size)
                if 5 <= t < len(f) - 200:
                    for name, x in series.items():
                        for k in around:
                            linked.append((sample, name, k, s * (x[t + k] - x[t])))
    pd.DataFrame(quote).to_csv(os.path.join(RES, "quote-structure.csv"), index=False)
    pd.DataFrame(tape).to_csv(os.path.join(RES, "tape-sizes.csv"), index=False)
    pd.DataFrame(ticks).to_csv(os.path.join(RES, "tick-changes.csv"), index=False)
    pd.DataFrame(jumps).round(2).to_csv(os.path.join(RES, "jumps.csv"), index=False)
    rows = [dict(sample=s, ticks_after=h, jumps=len(v), share_remaining=round(float(np.mean(v)), 4),
                 standard_error=round(float(np.std(v, ddof=1) / np.sqrt(len(v))), 4)) for s, d in decay.items() for h, v in sorted(d.items())]
    pd.DataFrame(rows).to_csv(os.path.join(RES, "jump-decay.csv"), index=False)
    ln = pd.DataFrame(linked, columns=["sample", "contract", "ticks_from_jump", "move"])
    ln.groupby(["sample", "contract", "ticks_from_jump"]).move.agg(["mean", "count"]).round(3).reset_index().to_csv(os.path.join(RES, "jump-linked.csv"), index=False)
    j = pd.DataFrame(jumps)
    for s, g in j.groupby("sample"):
        gaps = np.concatenate([np.diff(x.tick.values) for _, x in g.groupby("day")])
        print(s, "jumps", len(g), "per day", round(len(g) / g.day.nunique(), 1), "mean size", round(g.change.abs().mean(), 1),
              "up share", round((g.change > 0).mean(), 2), "gap mean", round(gaps.mean()), "gap sd", round(gaps.std()))


if __name__ == "__main__":
    main()
