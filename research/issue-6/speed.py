"""Order-equivalent implementation of the frozen faster-center trader."""
import json

from datamodel import Order


SPOT_LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUTURE_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
QUOTE_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5, "VEGGIE_BASKET": 4}


class Trader:
    def run(self, state):
        fairs = json.loads(state.traderData)["fair"] if state.traderData else {}
        result = {}
        for product, depth in state.order_depths.items():
            listing = state.listings[product]
            kind = getattr(listing, "kind", None)
            if kind in ("call", "put") or not depth.buy_orders or not depth.sell_orders:
                continue

            best_bid = max(depth.buy_orders)
            best_ask = min(depth.sell_orders)
            mid = (best_bid + best_ask) / 2
            previous = fairs.get(product)
            fair = mid if previous is None else previous + (mid - previous) / 20
            fairs[product] = fair

            orders = []
            result[product] = orders
            if best_ask - best_bid <= 2:
                continue
            if product in ("CARROT", "POTATO", "BROCCOLI"):
                fair = (fair + mid) / 2
            underlying = getattr(listing, "underlying", None)
            limit = FUTURE_LIMITS[underlying] if kind == "future" else SPOT_LIMITS[listing.symbol]
            size = QUOTE_SIZE.get(underlying or product, 5)
            position = state.position.get(product, 0)
            fair -= 2.0 * position / limit

            bid = min(best_bid + 1, int(fair - 0.5))
            ask = max(best_ask - 1, int(fair + 0.5) + 1)
            if position < limit and bid < best_ask:
                orders.append(Order(product, bid, min(size, limit - position)))
            if position > -limit and ask > best_bid:
                orders.append(Order(product, ask, -min(size, limit + position)))

        return result, 0, json.dumps({"fair": fairs})
