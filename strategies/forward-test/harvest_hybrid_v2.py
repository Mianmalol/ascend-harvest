"""Harvest hybrid v2: spot, basket, futures-curve and options-conversion trader.

Spot crops, the basket and the three nearest futures of each crop keep the validated speed.py quotes.
The three longest-dated futures of each crop share one fair level (CURVE). Conversions (CONV) are off
unless switched on. Memory lives on the instance; traderData is a periodic backup for a cold start.
"""
import json
from math import exp

from datamodel import Order

SPOT_LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUTURE_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
QUOTE_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5, "VEGGIE_BASKET": 4}
CROPS = ("CARROT", "POTATO", "BROCCOLI")
OPTION_LIMIT = 50

CURVE = True          # quote the far futures of a crop around their shared level
FAR_COUNT = 3         # far futures per crop (the longest-dated ones, all >= 7 days to expiry)
SLOPE = {"CARROT": 0.4, "POTATO": 0.0, "BROCCOLI": 0.6}  # close-mark slope per day of expiry
NET_SKEW = 4.0        # center shift when the crop's far futures sum to a full position on each contract
CONV = False          # same-expiry conversion / reversal taker
CONV_EDGE = 2.0
CONV_SIZE = 5
RATE = 0.185
SAVE_EVERY = 10       # ticks between traderData backups


class Trader:
    def __init__(self):
        self.listings = None
        self.count = -1
        self.sentinels = ()
        self.single = ()
        self.groups = ()
        self.chains = ()
        self.fairs = {}
        self.memo = ""
        self.n = SAVE_EVERY

    def _plan(self, listings):
        futures = {}
        chains = {}
        single = []
        for sym, lst in listings.items():
            kind = getattr(lst, "kind", None)
            und = getattr(lst, "underlying", None)
            if kind in ("call", "put"):
                chains.setdefault(und, {}).setdefault(lst.expiryDay, {}).setdefault(lst.strike, [None, None])[
                    0 if kind == "call" else 1] = sym
            elif kind == "future":
                futures.setdefault(und, []).append((lst.expiryDay, sym))
            else:
                single.append((sym, SPOT_LIMITS[sym], QUOTE_SIZE.get(sym, 5), sym in CROPS))
        groups = []
        for crop, lst in futures.items():
            lst.sort()
            far = lst[-FAR_COUNT:] if CURVE else []
            for _, sym in lst[:len(lst) - len(far)]:
                single.append((sym, FUTURE_LIMITS[crop], QUOTE_SIZE[crop], False))
            if far:
                tbar = sum(e for e, _ in far) / len(far)
                groups.append((FUTURE_LIMITS[crop], QUOTE_SIZE[crop],
                               tuple((sym, SLOPE[crop] * (e - tbar)) for e, sym in far)))
        conv = []
        if CONV:
            for crop, by_exp in chains.items():
                e = max(by_exp)
                fsym = f"{crop}_F{e}"
                if fsym in listings:
                    legs = tuple((k, c, p) for k, (c, p) in sorted(by_exp[e].items()) if c and p)
                    conv.append((fsym, e, FUTURE_LIMITS[crop], legs))
        self.single = tuple(single)
        self.groups = tuple(groups)
        self.chains = tuple(conv)
        self.count = len(listings)
        self.sentinels = tuple(lst[-1][1] for lst in futures.values())

    def run(self, state):
        listings = state.listings
        if listings is not self.listings:
            # the exchange may hand over a fresh dict each tick: rebuild only if the listed contracts changed
            if len(listings) != self.count or any(s not in listings for s in self.sentinels):
                self._plan(listings)
            self.listings = listings
        td = state.traderData
        if td != self.memo:
            self.fairs = json.loads(td)["fair"] if td else {}
            self.n = SAVE_EVERY
        fairs = self.fairs
        depths = state.order_depths
        pget = state.position.get
        get = depths.get
        fget = fairs.get
        O = Order
        result = {}

        skip = ()
        if self.chains:
            skip = self._conversions(state, result)

        for sym, limit, size, crop in self.single:
            depth = get(sym)
            if depth is None:
                continue
            buys = depth.buy_orders
            sells = depth.sell_orders
            if not buys or not sells:
                continue
            best_bid = max(buys)
            best_ask = min(sells)
            mid = (best_bid + best_ask) / 2
            previous = fget(sym)
            fair = mid if previous is None else previous + (mid - previous) / 20
            fairs[sym] = fair
            if sym in skip:
                continue
            if best_ask - best_bid <= 2:
                result[sym] = []
                continue
            if crop:
                fair = (fair + mid) / 2
            position = pget(sym, 0)
            fair -= 2.0 * position / limit
            bid = int(fair - 0.5)
            if bid > best_bid + 1:
                bid = best_bid + 1
            ask = int(fair + 0.5) + 1
            if ask < best_ask - 1:
                ask = best_ask - 1
            if position < limit and bid < best_ask:
                if position > -limit and ask > best_bid:
                    result[sym] = [O(sym, bid, min(size, limit - position)), O(sym, ask, -min(size, limit + position))]
                else:
                    result[sym] = [O(sym, bid, min(size, limit - position))]
            elif position > -limit and ask > best_bid:
                result[sym] = [O(sym, ask, -min(size, limit + position))]
            else:
                result[sym] = []

        for limit, size, members in self.groups:
            books = []
            total = 0.0
            net = 0
            for sym, offset in members:
                depth = get(sym)
                if depth is None:
                    continue
                buys = depth.buy_orders
                sells = depth.sell_orders
                if not buys or not sells:
                    continue
                best_bid = max(buys)
                best_ask = min(sells)
                mid = (best_bid + best_ask) / 2
                previous = fget(sym)
                fairs[sym] = mid if previous is None else previous + (mid - previous) / 20
                position = pget(sym, 0)
                net += position
                total += mid - offset
                books.append((sym, offset, best_bid, best_ask, position))
            if not books:
                continue
            level = total / len(books) - NET_SKEW * net / (len(books) * limit)
            for sym, offset, best_bid, best_ask, position in books:
                if sym in skip:
                    continue
                if best_ask - best_bid <= 2:
                    result[sym] = []
                    continue
                fair = level + offset - 2.0 * position / limit
                bid = int(fair - 0.5)
                if bid > best_bid + 1:
                    bid = best_bid + 1
                ask = int(fair + 0.5) + 1
                if ask < best_ask - 1:
                    ask = best_ask - 1
                orders = []
                if position < limit and bid < best_ask:
                    orders.append(O(sym, bid, min(size, limit - position)))
                if position > -limit and ask > best_bid:
                    orders.append(O(sym, ask, -min(size, limit + position)))
                result[sym] = orders

        self.n += 1
        if self.n >= SAVE_EVERY:
            self.n = 0
            self.memo = json.dumps({"fair": fairs})
        return result, 0, self.memo

    def _conversions(self, state, result):
        depths = state.order_depths
        pos = state.position
        day = state.observations.plainValueObservations.get("day")
        done = set()
        if day is None:
            return done
        for fsym, e, flim, legs in self.chains:
            fd = depths.get(fsym)
            if fd is None or not fd.buy_orders or not fd.sell_orders:
                continue
            df = exp(-RATE * (e + 1 - day - state.timestamp / 1e6) / 365.0)
            fb = max(fd.buy_orders)
            fa = min(fd.sell_orders)
            fpos = pos.get(fsym, 0)
            best = None
            for k, c, p in legs:
                dc = depths.get(c)
                dp = depths.get(p)
                if dc is None or dp is None or not dc.buy_orders or not dc.sell_orders or not dp.buy_orders or not dp.sell_orders:
                    continue
                ca, cb = min(dc.sell_orders), max(dc.buy_orders)
                pa, pb = min(dp.sell_orders), max(dp.buy_orders)
                e1 = fb - k - (ca - pb) / df
                e2 = k + (cb - pa) / df - fa
                if e1 > CONV_EDGE and (best is None or e1 > best[0]):
                    q = min(CONV_SIZE, fd.buy_orders[fb], -dc.sell_orders[ca], dp.buy_orders[pb],
                            flim + fpos, OPTION_LIMIT - pos.get(c, 0), OPTION_LIMIT + pos.get(p, 0))
                    if q > 0:
                        best = (e1, ((fsym, fb, -q), (c, ca, q), (p, pb, -q)))
                if e2 > CONV_EDGE and (best is None or e2 > best[0]):
                    q = min(CONV_SIZE, -fd.sell_orders[fa], dc.buy_orders[cb], -dp.sell_orders[pa],
                            flim - fpos, OPTION_LIMIT + pos.get(c, 0), OPTION_LIMIT - pos.get(p, 0))
                    if q > 0:
                        best = (e2, ((fsym, fa, q), (c, cb, -q), (p, pa, q)))
            if best:
                for s, px, q in best[1]:
                    result[s] = [Order(s, px, q)]
                    done.add(s)
        return done
