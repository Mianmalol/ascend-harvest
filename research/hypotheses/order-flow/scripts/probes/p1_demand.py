"""Probe P1: how much taker flow do spot quotes attract at each distance from fair, and from which bot?

Quotes both sides of each spot product at floor(f - d) / ceil(f + d), where f is the mean of the two bot levels'
midpoints and d cycles through DELTAS in blocks of BLOCK ticks. The trader keeps its own fill statistics and prints
them as one JSON line on the last tick.
"""
import json
from math import ceil, floor
from datamodel import Order

LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
SIZE = {"CARROT": 15, "POTATO": 15, "BROCCOLI": 15, "VEGGIE_BASKET": 6}
DELTAS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5)
BLOCK = 100
HORIZONS = (10, 50, 200)
LAST = 9999


class Trader:
    def __init__(self):
        self.f = {s: [] for s in LIMITS}
        self.quotes = {}
        self.fills = []
        self.one = {s: 0 for s in LIMITS}
        self.nq = {}
        self.chk = {s: [0.0] * 10 for s in LIMITS}

    def run(self, state):
        t = state.timestamp // 100
        result = {}
        for sym, trs in state.own_trades.items():
            q = self.quotes.get(sym)
            if q is None:
                continue
            for tr in trs:
                side = 1 if tr.buyer == "SUBMISSION" else -1
                cp = tr.seller if side > 0 else tr.buyer
                self.fills.append((sym, q[0], side, tr.price, tr.quantity, q[1], cp))
        self.quotes = {}
        for k, sym in enumerate(LIMITS):
            d = state.order_depths.get(sym)
            hist = self.f[sym]
            if d is None or not d.buy_orders or not d.sell_orders:
                hist.append(hist[-1] if hist else 0.0)
                continue
            bids = sorted(d.buy_orders, reverse=True)
            asks = sorted(d.sell_orders)
            m = (bids[0] + asks[0]) / 2
            if len(bids) > 1 and len(asks) > 1:
                f = (m + (bids[1] + asks[1]) / 2) / 2
            else:
                f = m
            hist.append(f)
            self.chk[sym][t // 1000] += m
            di = (t // BLOCK + k) % len(DELTAS)
            dl = DELTAS[di]
            bid = floor(f - dl)
            ask = ceil(f + dl)
            if bid >= ask:
                if t % 2:
                    bid = ask - 1
                else:
                    ask = bid + 1
            if bid >= asks[0]:
                bid = asks[0] - 1
            if ask <= bids[0]:
                ask = bids[0] + 1
            pos = state.position.get(sym, 0)
            lim = LIMITS[sym]
            one = self.one[sym]
            if pos > 0.6 * lim:
                one = -1
            elif pos < -0.6 * lim:
                one = 1
            elif abs(pos) < 0.2 * lim:
                one = 0
            self.one[sym] = one
            orders = []
            if one >= 0:
                qb = min(SIZE[sym], lim - pos)
                if qb > 0:
                    orders.append(Order(sym, bid, qb))
                    key = (sym, di, 1)
                    self.nq[key] = self.nq.get(key, 0) + 1
            if one <= 0:
                qs = min(SIZE[sym], lim + pos)
                if qs > 0:
                    orders.append(Order(sym, ask, -qs))
                    key = (sym, di, -1)
                    self.nq[key] = self.nq.get(key, 0) + 1
            self.quotes[sym] = (t, di)
            result[sym] = orders
        if t == LAST:
            self.report()
        return result, 0, ""

    def report(self):
        agg = {}
        for sym, t, side, px, qty, di, cp in self.fills:
            hist = self.f[sym]
            f0 = hist[t]
            row = agg.setdefault(f"{sym}|{di}|{side}|{cp}", [0, 0, 0.0] + [0.0] * len(HORIZONS) + [0] * len(HORIZONS))
            row[0] += 1
            row[1] += qty
            row[2] += qty * side * (f0 - px)
            for j, h in enumerate(HORIZONS):
                if t + h < len(hist):
                    row[3 + j] += qty * side * (hist[t + h] - px)
                    row[3 + len(HORIZONS) + j] += qty
        out = {"nq": {f"{s}|{di}|{sd}": n for (s, di, sd), n in self.nq.items()},
               "agg": {k: [round(x, 2) for x in v] for k, v in agg.items()},
               "chk": {s: [round(x, 1) for x in v] for s, v in self.chk.items()}}
        print("P1JSON" + json.dumps(out, separators=(",", ":")))
