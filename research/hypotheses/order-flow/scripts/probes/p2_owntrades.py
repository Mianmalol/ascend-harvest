"""Probe P2: what do own_trades and market_trades hold on the tick after a fill, and do they persist?"""
from datamodel import Order


class Trader:
    def __init__(self):
        self.n = 0
        self.seen = 0
        self.persist = 0
        self.lines = 0

    def run(self, state):
        self.n += 1
        d = state.order_depths.get("CARROT")
        out = {}
        if d and d.buy_orders and d.sell_orders:
            bb, ba = max(d.buy_orders), min(d.sell_orders)
            pos = state.position.get("CARROT", 0)
            if ba - bb > 2 and abs(pos) < 40:
                out["CARROT"] = [Order("CARROT", bb + 1, 5), Order("CARROT", ba - 1, -5)]
        ot = state.own_trades.get("CARROT") or []
        mt = state.market_trades.get("CARROT") or []
        if ot and self.lines < 12:
            fresh = [t for t in ot if t.timestamp == state.timestamp - 100]
            self.lines += 1
            print("T", state.timestamp, "own", [(t.buyer, t.seller, t.quantity, t.price, t.timestamp) for t in ot][:4],
                  "fresh", len(fresh), "mkt", [(t.buyer, t.seller, t.quantity, t.price, t.timestamp) for t in mt][:3],
                  "keys", len(state.own_trades), len(state.market_trades))
        if self.n == 9999:
            print("END types", type(state.timestamp).__name__, "obs", list(state.observations.plainValueObservations.items())[:12])
        return out, 0, ""
