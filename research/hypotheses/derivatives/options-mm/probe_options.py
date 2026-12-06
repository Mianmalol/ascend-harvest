"""Option mark probe: buy one lot of every option at its first ask and hold to the close.

Run as an official backtest (POST /algo/api/backtest) on each day. For each option,
close mark = fill price + product P&L / position. Futures are skipped here; the futures
version is ../futures-curve/probe_marks.py, which buys both and was the one actually run.
"""
from datamodel import Order


class Trader:
    def run(self, state):
        done = set(state.traderData.split(",")) if state.traderData else set()
        result = {}
        for product, depth in state.order_depths.items():
            if product in done:
                continue
            if getattr(state.listings[product], "kind", None) not in ("call", "put"):
                continue
            if depth.sell_orders:
                result[product] = [Order(product, min(depth.sell_orders), 1)]
                done.add(product)
        return result, 0, ",".join(sorted(done))
