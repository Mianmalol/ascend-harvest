"""Probe, not a strategy: what does the exchange do with orders that could breach a position limit?

Run once as an official backtest (day 36, December 6, 9:57 PM Eastern). BROCCOLI, limit 40. Result in
../../results/limit-probe.txt: if position + all buy quantity (or position - all sell quantity) could pass the
limit, every order in that product is rejected for the tick, including orders on the other side.
"""
from datamodel import Order
S = "BROCCOLI"


class Trader:
    def run(self, state):
        t = state.timestamp // 100
        d = state.order_depths.get(S)
        out = {}
        if not d or not d.buy_orders or not d.sell_orders:
            return out, 0, ""
        a, b = min(d.sell_orders), max(d.buy_orders)
        p = state.position.get(S, 0)
        if t in (100, 200, 300, 400, 500):
            print("t", t, "pos", p, "ask", a, -d.sell_orders[a], "bid", b, d.buy_orders[b])
        if t == 100:
            out[S] = [Order(S, a, 41)]
        elif t == 200:
            out[S] = [Order(S, a, 30), Order(S, a - 1, 30)]
        elif t == 300:
            out[S] = [Order(S, a, 40)]
        elif t == 400:
            out[S] = [Order(S, a, 40 - p + 1), Order(S, b, -5)]
        elif t == 500:
            out[S] = [Order(S, a, 40 - p), Order(S, b, -5)]
        elif t in (101, 201, 301, 401, 501, 510):
            print("t", t, "pos", p)
        return out, 0, ""
