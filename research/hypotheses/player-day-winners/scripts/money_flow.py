"""Who gained on each print? Split the tape by where the print happened and follow the price afterwards.

A print at or through a bot quote ("touch") has a known aggressor: the buyer at the ask, the seller at the bid. For
a print inside the spread the side that traded away from the two-level fair is called the payer (buyer above fair,
seller below). For each class the table gives the lots, what the payers paid away from fair, and the payers' profit
marked at the fair 50, 200 and 1,000 ticks later and at the day's last fair. A touch print's marks do not use the
fair at the time of the print, so they do not depend on how well that fair is estimated.

usage: money_flow.py   -> results/money-flow-spot.csv, results/money-flow-options.csv
"""
from common import *

HS = (50, 200, 1000)


def classify(g, name, day, prod, out):
    q = g.quantity
    r = dict(day=day, product=prod, where=name, prints=len(g), lots=int(q.sum()), paid=float((q * g.d.abs()).sum()))
    for h in ("m50", "m200", "m1000", "mc"):
        r["payer_pnl_" + {"m50": "50", "m200": "200", "m1000": "1000", "mc": "close"}[h]] = float((q * (g.s * g[h] - g.d.abs())).sum())
    out.append(r)


def spot(day, out):
    for prod in SPOT:
        t, f, b = prints(day, prod)
        t["fair"] = f.reindex(t.tick).values
        t["d"] = t.price - t.fair
        for h in HS:
            t[f"m{h}"] = f.shift(-h).ffill().reindex(t.tick).values - t.fair
        t["mc"] = f.iloc[-1] - t.fair
        t["s"] = t.side
        ins = t[~t.touch]
        classify(t[t.touch], "at the bots' quotes", day, prod, out)
        classify(ins[ins.quantity < 8], "inside, under 8 lots", day, prod, out)
        classify(ins[ins.quantity >= 8], "inside, 8 lots or more", day, prod, out)


def options(day, out):
    p, tr = prices(day), trades(day)
    tr = tr[tr.symbol.str.contains(OPTION)].copy()
    p = p[p["product"].str.contains(OPTION)]
    if tr.empty:
        return
    m1 = (p.bid_price_1 + p.ask_price_1) / 2
    m2 = (p.bid_price_2 + p.ask_price_2) / 2
    p = p.assign(fair=((m1 + m2) / 2).where(m2.notna(), m1))
    wide = p.pivot(index="timestamp", columns="product", values="fair").reindex(range(0, 1000000, 100)).ffill().bfill()
    tr = tr.join(p.set_index(["timestamp", "product"])[["bid_price_1", "ask_price_1"]], on=["timestamp", "symbol"])
    tr = tr[tr.symbol.isin(wide.columns)]
    col, row, W = wide.columns.get_indexer(tr.symbol), (tr.timestamp // 100).values, wide.values
    tr["touch"] = (tr.price >= tr.ask_price_1) | (tr.price <= tr.bid_price_1)
    tr["fair"] = W[row, col]
    tr["d"] = tr.price - tr.fair
    for h in HS:
        tr[f"m{h}"] = W[np.minimum(row + h, 9999), col] - tr.fair
    tr["mc"] = W[-1, col] - tr.fair
    tr["s"] = np.where(tr.touch, np.where(tr.price >= tr.ask_price_1, 1, -1), np.sign(tr.d))
    ins = tr[~tr.touch]
    classify(tr[tr.touch], "at the bots' quotes", day, "options", out)
    classify(ins[ins.quantity == 10], "inside, exactly 10 lots", day, "options", out)
    classify(ins[ins.quantity != 10], "inside, other sizes", day, "options", out)


if __name__ == "__main__":
    a, b = [], []
    for day in ROUND1 + ROUND2 + BOT_CHECK:
        spot(day, a)
        options(day, b)
    pd.DataFrame(a).round(1).to_csv(f"{RESULTS}/money-flow-spot.csv", index=False)
    pd.DataFrame(b).round(1).to_csv(f"{RESULTS}/money-flow-options.csv", index=False)
    A = pd.DataFrame(a)
    A["sample"] = np.where(A.day <= 3, "Round 1", np.where(A.day <= 21, "Round 2", "bot days 30-36"))
    cols = ["lots", "paid", "payer_pnl_50", "payer_pnl_200", "payer_pnl_1000", "payer_pnl_close"]
    print(A.groupby(["sample", "where", "product"])[cols].mean().round(0).to_string())
    print(A.groupby(["sample", "where", "day"])[cols].sum().groupby(["sample", "where"]).mean().round(0).to_string())
    B = pd.DataFrame(b)
    print(B.groupby(["day", "where"])[cols].sum().round(0).to_string())
