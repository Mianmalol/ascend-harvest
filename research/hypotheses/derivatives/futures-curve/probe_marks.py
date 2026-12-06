"""Mark probe: buy one lot of every future and option at its first ask and hold to the close.

Run as an official backtest. For each held contract, close mark = (product P&L + cost) / position.
"""
from datamodel import Order

class Trader:
    def run(self, state):
        done = set(state.traderData.split(",")) if state.traderData else set()
        result = {}
        for product, depth in state.order_depths.items():
            if product in done:
                continue
            listing = state.listings[product]
            if getattr(listing, "kind", None) is None:
                continue
            if depth.sell_orders:
                result[product] = [Order(product, min(depth.sell_orders), 1)]
                done.add(product)
        return result, 0, ",".join(sorted(done))
