"""Section 19: are the winning players market makers or takers? Days 37 and 38 from the exchange's files.

usage: makers_takers.py OUT_DIR LIVE_DIR:DAY [LIVE_DIR:DAY ...] [--sides DAY]
Each LIVE_DIR holds prices_day_D.csv, trades_day_D.csv, observations_day_D.csv and my_trades_day_D.csv.
Bot days 34-36 are read from HARVEST_DATA as the baseline. --sides DAY also replays the live entry on that day
(fair-value/scripts/replay_named.py) to record which side its signal held at every tick.

The public tape names nobody, and the price file shows only the bots' two quote layers. So a print is placed against
the bots' best quotes at its tick:
  at the bots   the price is at or through the bots' best bid or ask: an order priced to cross the whole spread.
  inside        the price is strictly between them: at least one side was an order priced inside the bots' spread.
The side that crossed the middle of the market (bought above the mid or sold below it) is called the taker and the
other side the maker; prints exactly at the mid have no side. Every fill of ours (my_trades) is removed from the tape
first, so what is left is everyone else. The tape cannot say which taker is a player and which a taker bot.

Tables written to OUT_DIR:
  makers-takers-tape.csv    per day, product family and part: lots, what the taker paid against the mid, the taker's
                            result a lot 100 and 500 ticks later, the maker's total at 100, 500 and the close.
  makers-takers-bands.csv   inside prints by distance from the mid (thirds of the half spread): the maker's result.
  makers-takers-names.csv   our own fills, which name the other side: per counterparty, family and role (it crossed
                            the mid / it earned the edge / at the mid): lots, its edge at the fill, its result a lot
                            100 and 500 ticks later, the move of the mid in its direction over the 100 ticks before,
                            and the share of its lots on ticks where the rest of the tape shows a take at the bots'
                            quote in the same product and direction.
  makers-takers-runs.csv    per player and product (60 lots or more): lots, net lots, share of fills on the same side
                            as that player's previous fill, the range of the running net, the position limit.
  makers-takers-ours.csv    with --sides: the named players' lots by the side our own signal held at that tick.
  makers-takers-inventory.csv  the range of the bot makers' inventory in each future (the exchange's oi columns).
"""
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "order-flow", "scripts"))

H = (100, 500)
FUT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
BOT = re.compile(r"^B\d+$")
LIMIT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUT_LIMIT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}


def kind(sym):
    if FUT.match(sym):
        return "futures"
    if re.match(r"^(CARROT|POTATO|BROCCOLI)_[CP]\d*_\d+$", sym):
        return "options"
    return "basket" if sym == "VEGGIE_BASKET" else "crops"


def limit(sym):
    m = FUT.match(sym)
    return FUT_LIMIT[m.group(1)] if m else LIMIT.get(sym, 50)


def books(p):
    p = p.copy()
    p["tick"] = p.timestamp // 100
    w = {c: p.pivot(index="tick", columns="product", values=c).reindex(range(10000)) for c in ("bid_price_1", "ask_price_1")}
    bid, ask = w["bid_price_1"].ffill().bfill(), w["ask_price_1"].ffill().bfill()
    return bid, ask, (bid + ask) / 2


def others_tape(t, o):
    """The tape without any fill of ours."""
    drop = o.groupby(["timestamp", "symbol", "price", "quantity"]).size().to_dict()
    keep = []
    for k in zip(t.timestamp, t.symbol, t.price.astype(float), t.quantity):
        if drop.get(k, 0) > 0:
            drop[k] -= 1
            keep.append(False)
        else:
            keep.append(True)
    return t[keep], sum(drop.values())


def place(t, bid, ask, mid):
    """Add the tick, the bots' quotes, the taker's side and the part of the book the print is in."""
    t = t[t.symbol.isin(mid.columns)].copy()
    t["tick"] = (t.timestamp // 100).astype(int)
    i = t.tick.values
    cols = {s: j for j, s in enumerate(mid.columns)}
    j = t.symbol.map(cols).values
    B, A, M = bid.values, ask.values, mid.values
    b, a, m = B[i, j], A[i, j], M[i, j]
    px = t.price.values.astype(float)
    t["bb"], t["ba"], t["mid"] = b, a, m
    t["part"] = np.where((px >= a) | (px <= b), "at the bots", "inside")
    t["side"] = np.where(px > m, 1, np.where(px < m, -1, 0))             # +1: the taker bought
    t["from_mid"] = np.abs(px - m)
    t["kind"] = t.symbol.map(kind)
    for h in H:
        t[f"m{h}"] = M[np.minimum(i + h, 9999), j]
        t[f"b{h}"] = M[np.maximum(i - h, 0), j]
    t["mclose"] = M[9999, j]
    return t


def wsum(g, v):
    return float((g.quantity.values * v).sum())


def tape_table(t, label, days=1):
    rows = []
    for (k, part), g in t.groupby(["kind", "part"]):
        q, s, px = g.quantity.values, g.side.values, g.price.values.astype(float)
        r = dict(days=label, kind=k, part=part, lots_a_day=q.sum() / days, taker_paid_a_lot=(q * s * (px - g.mid.values)).sum() / q.sum())
        for h in H:
            r[f"taker_{h}_a_lot"] = (q * s * (g[f"m{h}"].values - px)).sum() / q.sum()
            r[f"maker_total_{h}_a_day"] = -(q * s * (g[f"m{h}"].values - px)).sum() / days
        r["maker_total_close_a_day"] = -(q * s * (g.mclose.values - px)).sum() / days
        rows.append(r)
    return rows


def bands_table(x, d):
    ins = x[(x.part == "inside") & (x.side != 0)].copy()
    ins["band"] = pd.cut(ins.from_mid / ((ins.ba - ins.bb) / 2), [0, 0.34, 0.67, 1.0], labels=["inner third", "middle third", "outer third"])
    rows = []
    for (k, band), g in ins.groupby(["kind", "band"], observed=True):
        q, s, px = g.quantity.values, g.side.values, g.price.values.astype(float)
        r = dict(day=d, kind=k, distance_from_mid=band, lots=q.sum(), maker_edge_a_lot=wsum(g, g.from_mid.values) / q.sum())
        for h in H:
            r[f"maker_{h}_a_lot"] = -(q * s * (g[f"m{h}"].values - px)).sum() / q.sum()
        r["maker_total_500"] = -(q * s * (g.m500.values - px)).sum()
        r["maker_total_close"] = -(q * s * (g.mclose.values - px)).sum()
        rows.append(r)
    return rows


def named(o, x, bid, ask, mid):
    """Our own fills with the counterparty's name, direction and role."""
    o = place(o, bid, ask, mid)
    we_buy = (o.buyer == "SUBMISSION").values
    o["name"] = np.where(we_buy, o.seller, o.buyer)
    o["s"] = np.where(we_buy, -1, 1)                                      # the counterparty's direction
    o["edge"] = o.s * (o.mid - o.price)                                   # what it earned against the mid at the fill
    o["role"] = np.where(o.edge < 0, "it crossed the mid", np.where(o.edge > 0, "it earned the edge", "at the mid"))
    takes = x[x.part == "at the bots"].groupby(["tick", "symbol", "side"]).quantity.sum().rename("bot_lots").reset_index().rename(columns={"side": "s"})
    return o.merge(takes, on=["tick", "symbol", "s"], how="left")


def names_table(on, d):
    rows = []
    for (name, k, role), g in on.groupby(["name", "kind", "role"]):
        q, s, px = g.quantity.values, g.s.values, g.price.values.astype(float)
        r = dict(day=d, name=name, player=not bool(BOT.match(name)), kind=k, role=role, fills=len(g), lots=q.sum(), its_edge_at_fill=wsum(g, g.edge.values) / q.sum())
        for h in H:
            r[f"its_result_{h}_a_lot"] = (q * s * (g[f"m{h}"].values - px)).sum() / q.sum()
        r["its_total_500"] = (q * s * (g.m500.values - px)).sum()
        r["move_its_way_100_before"] = (q * s * (g.mid.values - g.b100.values)).sum() / q.sum()
        r["share_with_a_take_at_the_bots"] = (q * g.bot_lots.notna().values).sum() / q.sum()
        rows.append(r)
    return rows


def runs_table(on, d):
    rows = []
    g0 = on[~on.name.str.match(BOT) & (on.role == "it crossed the mid")]
    for (name, sym), g in g0.groupby(["name", "symbol"]):
        if g.quantity.sum() < 60:
            continue
        g = g.sort_values("tick")
        q = (g.quantity * g.s).values
        c = np.zeros(10001)
        np.add.at(c, g.tick.values + 1, q)
        c = np.cumsum(c)
        rows.append(dict(day=d, name=name, symbol=sym, lots=np.abs(q).sum(), net_lots=q.sum(), same_side_as_previous_fill=(np.sign(q[1:]) == np.sign(q[:-1])).mean(),
                         range_of_running_net=c.max() - c.min(), position_limit=limit(sym)))
    return rows


class Sides:
    """A probe for replay_named: the side the entry's signal holds in each group at every tick."""
    def __init__(self):
        self.side, self.map = [], None

    def tick(self, tr, ts, pos, last_mid, log):
        self.map = {s: tr.grp[k] for k, s in enumerate(tr.syms) if tr.grp[k] < 7}
        self.side.append(list(tr.side))

    def done(self, d, pos, last_mid):
        return dict(sides=np.array(self.side), groups=self.map)


def ours_table(on, d):
    sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "fair-value", "scripts"))
    import replay_named
    entry = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_jump.py")
    r = replay_named.run(entry, d, {}, probe=Sides())
    side, gmap = r["sides"], r["groups"]
    g = on[~on.name.str.match(BOT) & on.symbol.isin(gmap) & (on.role == "it crossed the mid")].copy()
    ours = side[np.minimum(g.tick.values, len(side) - 1), g.symbol.map(gmap).values.astype(int)]
    g["ours"] = np.where(ours == 0, "we had no side", np.where(ours == g.s.values, "the same side as ours", "against our side"))
    rows = []
    for (name, w), h in g.groupby(["name", "ours"]):
        q, s, px = h.quantity.values, h.s.values, h.price.values.astype(float)
        rows.append(dict(day=d, name=name, our_signal=w, lots=q.sum(), its_result_100_a_lot=(q * s * (h.m100.values - px)).sum() / q.sum(),
                         its_result_500_a_lot=(q * s * (h.m500.values - px)).sum() / q.sum()))
    return rows


def inventory(ob, d):
    rows = []
    for c in ob.columns:
        m = FUT.match(c[3:]) if c.startswith("oi_") else None
        if m and int(m.group(2)) > d:
            v = ob[c].astype(float).values
            rows.append(dict(day=d, contract=c[3:], makers_inventory_min=v.min(), makers_inventory_max=v.max(), range=v.max() - v.min(), at_close=v[-1]))
    return rows


if __name__ == "__main__":
    args = sys.argv[1:]
    sides = int(args[args.index("--sides") + 1]) if "--sides" in args else None
    if sides:
        del args[args.index("--sides"):args.index("--sides") + 2]
    out, jobs = args[0], [a.rsplit(":", 1) for a in args[1:]]
    tape, bands, names, runs, ours, inv = [], [], [], [], [], []
    for data, d in jobs:
        d = int(d)
        p = pd.read_csv(f"{data}/prices_day_{d}.csv", sep=";")
        t = pd.read_csv(f"{data}/trades_day_{d}.csv", sep=";")
        o = pd.read_csv(f"{data}/my_trades_day_{d}.csv", sep=";")
        bid, ask, mid = books(p)
        rest, unmatched = others_tape(t, o)
        print(f"day {d}: tape {len(t)} prints, ours {len(o)} ({unmatched} not found on the tape), others {len(rest)}", file=sys.stderr)
        x = place(rest, bid, ask, mid)
        tape += tape_table(x, f"day {d}")
        bands += bands_table(x, d)
        on = named(o, x, bid, ask, mid)
        names += names_table(on, d)
        runs += runs_table(on, d)
        if sides == d:
            ours += ours_table(on, d)
        inv += inventory(pd.read_csv(f"{data}/observations_day_{d}.csv", sep=";"), d)
    import load
    bt = []
    for d in (34, 35, 36):                                               # bot days: the same split, with no player
        p, t = pd.read_csv(load.raw_path("prices", 3, d), sep=";"), pd.read_csv(load.raw_path("trades", 3, d), sep=";")
        bt.append(place(t, *books(p)))
        inv += inventory(pd.read_csv(load.raw_path("observations", 3, d), sep=";"), d)
    tape += tape_table(pd.concat(bt), "bot days 34-36", days=3)
    for name, rows, nd in (("tape", tape, 3), ("bands", bands, 3), ("names", names, 3), ("runs", runs, 2), ("ours", ours, 2), ("inventory", inv, 1)):
        if rows:
            pd.DataFrame(rows).round(nd).to_csv(f"{out}/makers-takers-{name}.csv", index=False)
    print(pd.DataFrame(tape).round(2).to_string())
