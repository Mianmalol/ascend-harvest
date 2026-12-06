"""
Sample trader for the Ascend Algo Challenge. It shows every input you get and one simple way to use them:
quote around a fair value, lean on your inventory, and remember things between ticks.
Change anything you like. Only the Trader class and its run() method are required.

Speed matters. At the same price, orders queue by how much CPU time run() used that tick (fastest first),
after the bots' quotes. Keep run() lean: no heavy loops over long histories every tick.
"""
import json
import math
from typing import Dict, List, Optional, Tuple

from datamodel import Order, OrderDepth, TradingState

# Position limits. If your orders for a product could take you past its limit, ALL of them are rejected that tick.
LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUTURE_LIMIT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}  # each future, on its own
OPTION_LIMIT = 50  # every option symbol, each on its own

# Parameters for the example strategy below
QUOTE_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5, "VEGGIE_BASKET": 4}
INVENTORY_SKEW = 2.0  # how far (in ticks) to shift your quotes when you hold the full limit
FAIR_EMA_TICKS = 20   # smoothing for the example fair value


def ema(previous, value, n):
    """Exponential moving average over roughly n ticks. Works for prices and for any feature."""
    return value if previous is None else previous + (value - previous) / n


def book(depth: OrderDepth):
    """Order book levels, best first: bids [(price, volume)], asks [(price, volume)] with positive volumes."""
    bids = sorted(depth.buy_orders.items(), key=lambda x: -x[0])
    asks = sorted(((p, -v) for p, v in depth.sell_orders.items()), key=lambda x: x[0])
    return bids, asks


def days_left(listing, day: int, timestamp: int) -> Optional[float]:
    """Days until a future or option expires (0 at the close of its expiry day); None for spot products."""
    expiry = getattr(listing, "expiryDay", None)
    if expiry is None:
        return None
    return max(expiry + 1 - day - timestamp / 1_000_000, 0.0)


def limit_of(listing) -> int:
    kind = getattr(listing, "kind", None)
    if kind == "future":
        return FUTURE_LIMIT[listing.underlying]
    if kind in ("call", "put"):
        return OPTION_LIMIT
    return LIMITS[listing.symbol]


def norm_cdf(x: float) -> float:
    """Standard normal CDF (scipy isn't available; statistics.NormalDist().cdf works too)."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black76(forward: float, strike: float, days: float, vol: float, discount: float, kind: str) -> float:
    """
    European option on a forward price, discounted: discount = the discount factor to expiry (1 with zero rates).
    days: days_left(...); vol: annualised volatility (T = days / 365).
    Example: black76(1080, 1100, 15.0, 1.0, 0.993, "call")
    """
    t = max(days, 0.0) / 365.0
    if t <= 0.0 or vol <= 0.0 or forward <= 0.0:
        return discount * (max(forward - strike, 0.0) if kind == "call" else max(strike - forward, 0.0))
    sd = vol * math.sqrt(t)
    d1 = math.log(forward / strike) / sd + 0.5 * sd
    d2 = d1 - sd
    if kind == "call":
        return discount * (forward * norm_cdf(d1) - strike * norm_cdf(d2))
    return discount * (strike * norm_cdf(-d2) - forward * norm_cdf(-d1))


class Trader:
    def run(self, state: TradingState):
        # ---------------------------------------------------------------- memory between ticks
        # traderData is the string you returned last tick (up to 50,000 characters). JSON is the easy way.
        memory = json.loads(state.traderData) if state.traderData else {"fair": {}, "counterparties": {}}

        # ---------------------------------------------------------------- features published this tick
        # Numbers: sunshine, rainfall, temperature, humidity, wind_speed, soil_moisture, day.
        # Text: weather ("sunny", "cloudy", "rain", "storm") and pest_alert ("none", "low", "high").
        # Futures and options: oi_<SYMBOL> (the market makers' net open position in it, carried from day to day).
        # Single readings are noisy; history is in observations.csv (and in your own memory, if you keep it).
        features = state.observations.plainValueObservations
        day = int(features.get("day", 0))
        temperature = features.get("temperature")

        # ---------------------------------------------------------------- your fills since last tick
        # The other side is named: another player's name, or a bot's id. You are "SUBMISSION".
        for product, trades in state.own_trades.items():
            for trade in trades:
                bought = trade.buyer == "SUBMISSION"
                counterparty = trade.seller if bought else trade.buyer
                stats = memory["counterparties"].setdefault(counterparty, {"bought": 0, "sold": 0})
                stats["bought" if bought else "sold"] += trade.quantity

        result: Dict[str, List[Order]] = {}
        for product, depth in state.order_depths.items():
            listing = state.listings[product]
            # The example strategy trades spot and futures. Options: listing.kind is "call" or "put", with
            # listing.strike and listing.expiryDay; black76() gives a starting point for a value.
            if getattr(listing, "kind", None) in ("call", "put"):
                continue
            bids, asks = book(depth)
            if not bids or not asks:
                continue
            best_bid, best_bid_volume = bids[0]
            best_ask, best_ask_volume = asks[0]
            mid = (best_bid + best_ask) / 2
            spread = best_ask - best_bid
            position = state.position.get(product, 0)
            limit = limit_of(listing)

            # ---------------------------------------------------------------- example strategy
            # Fair value: a smoothed mid price, shifted against your inventory so you don't pile up one side.
            fair = ema(memory["fair"].get(product), mid, FAIR_EMA_TICKS)
            memory["fair"][product] = fair
            fair -= INVENTORY_SKEW * position / limit

            orders: List[Order] = []
            size = QUOTE_SIZE.get(getattr(listing, "underlying", None) or product, 5)
            room_to_buy = limit - position
            room_to_sell = limit + position

            # Quote one tick inside the spread when there is room, never crossing your fair value.
            if spread > 2:
                bid = min(best_bid + 1, int(fair - 0.5))
                ask = max(best_ask - 1, int(fair + 0.5) + 1)
                if product in ("CARROT", "POTATO", "BROCCOLI"):
                    center = (memory["fair"][product] + mid) / 2 - INVENTORY_SKEW * position / limit
                    center_bid = min(best_bid + 1, int(center - 0.5))
                    center_ask = max(best_ask - 1, int(center + 0.5) + 1)
                    # A half-tick center shift rounds down on even ticks and up on odd ticks.
                    parity = (state.timestamp // 100) % 2
                    shift = (center_bid + center_ask - bid - ask + parity) // 2
                    shift = max(best_bid + 1 - ask, min(shift, best_ask - 1 - bid))
                    bid += shift
                    ask += shift
                if room_to_buy > 0 and bid < best_ask:
                    orders.append(Order(product, bid, min(size, room_to_buy)))     # positive quantity = buy
                if room_to_sell > 0 and ask > best_bid:
                    orders.append(Order(product, ask, -min(size, room_to_sell)))   # negative quantity = sell

            result[product] = orders

        # print() shows up in your backtest output and day logs (keep it light: it costs CPU time)
        if state.timestamp % 100000 == 0:
            print(f"day={day} t={state.timestamp} positions={state.position} temperature={temperature}")

        conversions = 0  # not used in this competition
        return result, conversions, json.dumps(memory)
