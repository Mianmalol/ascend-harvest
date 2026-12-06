"""Harvest options v1, fast: the same orders as options v1 for less CPU per call.

Pricing is options v1's, rule for rule: spot crops, the basket and the nearest futures quote one tick inside the
bots around speed.py's centers, the three longest-dated futures of each crop share one fair level, and every option
not expiring today is quoted one tick inside the bots around its midpoint, leaning against inventory. Only the
work per call changes: the books are read in bulk with C-level map() calls, sizes and inventory leans come from
tables, and an option's orders are reused when its best bid, best ask and position repeat. A missing or one-sided
book sends the tick through a plain path that follows options v1 line for line. traderData is a backup written
every 100 ticks.
"""
import json
from itertools import compress
from operator import attrgetter, is_

from datamodel import Order

SPOT_LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUTURE_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
QUOTE_SIZE = {"CARROT": 30, "POTATO": 36, "BROCCOLI": 15, "VEGGIE_BASKET": 12}  # 3x hybrid v2
CROPS = ("CARROT", "POTATO", "BROCCOLI")
OPTION_LIMIT = 50

OPT_SIZE = 20          # lots per side per option
OPT_SKEW = 4.0        # center shift (price units) at a full option position
OPT_MIN_DTE = 1       # skip options in their expiry day

FAR_COUNT = 3         # far futures per crop (the longest-dated ones, all >= 7 days to expiry)
SLOPE = {"CARROT": 0.4, "POTATO": 0.0, "BROCCOLI": 0.6}  # close-mark slope per day of expiry
NET_SKEW = 4.0        # center shift when the crop's far futures sum to a full position on each contract
SAVE_EVERY = 100      # ticks between traderData backups
CACHE_MAX = 200000    # option order lists remembered by (option, best bid, best ask, position)

class Table(dict):
    """A value per integer key, filled on first use with the given function (so it matches options v1 exactly)."""

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def __missing__(self, key):
        value = self[key] = self.fn(key)
        return value


def sizes(limit, size):
    """Buy and sell quantities by position (0 = no order), as options v1 caps them at the limit."""
    buy = Table(lambda p: min(size, limit - p) if p < limit else 0)
    sell = Table(lambda p: -min(size, limit + p) if p > -limit else 0)
    return buy, sell


BUY = attrgetter("buy_orders")
SELL = attrgetter("sell_orders")


class Trader:
    def __init__(self):
        self.count = -1
        self.day = None
        self.sentinel = None
        self.memo = ""
        self.n = 0
        self.ema = None
        self.cache = {}

    # ---------------------------------------------------------------- plan
    def _plan(self, listings, day):
        futures = {}
        spot = []
        options = []
        for sym, lst in listings.items():
            kind = getattr(lst, "kind", None)
            if kind in ("call", "put"):
                if lst.expiryDay - day >= OPT_MIN_DTE:
                    options.append(sym)
            elif kind == "future":
                futures.setdefault(lst.underlying, []).append((lst.expiryDay, sym))
            else:
                spot.append(sym)
        crops = [s for s in spot if s in CROPS]
        single = [(s, SPOT_LIMITS[s], QUOTE_SIZE.get(s, 5), True) for s in crops]
        single += [(s, SPOT_LIMITS[s], QUOTE_SIZE.get(s, 5), False) for s in spot if s not in CROPS]
        groups = []
        far_syms = []
        for crop, lst in futures.items():
            lst.sort()
            far = lst[-FAR_COUNT:]
            for _, sym in lst[:len(lst) - len(far)]:
                single.append((sym, FUTURE_LIMITS[crop], QUOTE_SIZE[crop], False))
            if far:
                tbar = sum(e for e, _ in far) / len(far)
                members = tuple((sym, SLOPE[crop] * (e - tbar)) for e, sym in far)
                groups.append((FUTURE_LIMITS[crop], QUOTE_SIZE[crop], len(far_syms), members))
                far_syms += [sym for sym, _ in members]
        old = dict(zip(self.s_syms, self.ema)) if self.ema is not None and self.count >= 0 else {}
        self.single_info = tuple(single)
        self.group_info = tuple(groups)
        self.single = tuple((sym, crop, Table(lambda p, l=limit: 2.0 * p / l), *sizes(limit, size))
                            for sym, limit, size, crop in single)
        fast_groups = []
        k = len(single)
        for limit, size, start, members in groups:
            n = len(members)
            fast_groups.append((n, Table(lambda net, n=n, l=limit: NET_SKEW * net / (n * l)),
                                Table(lambda p, l=limit: 2.0 * p / l), *sizes(limit, size),
                                tuple((sym, offset, k + j) for j, (sym, offset) in enumerate(members))))
            k += n
        self.groups = tuple(fast_groups)
        self.s_syms = tuple(s for s, _, _, _ in single)
        self.ns = len(single)
        self.nfar = len(far_syms)
        self.opts = tuple(options)
        self.oidx = tuple(range(len(options)))
        self.all = self.s_syms + tuple(far_syms) + self.opts
        self.zeros = (0,) * len(self.all)
        self.nones = (None,) * len(options)
        self.ema = [old.get(s) for s in self.s_syms] if old else None
        self.nonesingle = (None,) * len(single)
        self.cache = {}
        self.count = len(listings)
        self.day = day
        self.sentinel = next((lst[-1][1] for lst in futures.values()), next(iter(listings), None))

    # ---------------------------------------------------------------- run
    def run(self, state):
        listings = state.listings
        day = state.observations.plainValueObservations.get("day", 0)
        if len(listings) != self.count or day != self.day or self.sentinel not in listings:
            if not hasattr(self, "s_syms"):
                self.s_syms = ()
            self._plan(listings, day)
        td = state.traderData
        if td != self.memo:
            fair = json.loads(td)["fair"] if td else {}
            self.ema = [fair.get(s) for s in self.s_syms]
        od = state.order_depths
        pget = state.position.get
        try:
            ds = list(map(od.__getitem__, self.all))
            bbs = list(map(max, map(BUY, ds)))
            bas = list(map(min, map(SELL, ds)))
        except (KeyError, ValueError, AttributeError, TypeError):
            result = self._slow(od, state.position)
        else:
            ps = list(map(pget, self.all, self.zeros))
            result = self._fast(bbs, bas, ps)
        self.n += 1
        if self.n >= SAVE_EVERY:
            self.n = 0
            self.memo = json.dumps({"fair": dict(zip(self.s_syms, self.ema))})
        return result, 0, self.memo

    def _fast(self, bbs, bas, ps):
        O = Order
        result = {}
        ns = self.ns
        ema = self.ema
        if ema is None:
            ema = self.nonesingle
        new = []
        app = new.append
        for (sym, crop, skew, bq, sq), best_bid, best_ask, position, previous in zip(self.single, bbs, bas, ps, ema):
            mid = (best_bid + best_ask) / 2
            fair = mid if previous is None else previous + (mid - previous) / 20
            app(fair)
            if best_ask - best_bid <= 2:
                result[sym] = []
                continue
            if crop:
                fair = (fair + mid) / 2
            fair -= skew[position]
            x = fair - 0.5
            bid = best_bid + 1 if x >= best_bid + 1 else int(x)
            x = fair + 0.5
            ask = best_ask - 1 if x < best_ask - 1 else int(x) + 1
            q = bq[position]
            if q:
                r = sq[position]
                result[sym] = [O(sym, bid, q), O(sym, ask, r)] if r else [O(sym, bid, q)]
            else:
                r = sq[position]
                result[sym] = [O(sym, ask, r)] if r else []
        self.ema = new

        for n, nskew, skew, bq, sq, members in self.groups:
            total = 0.0
            net = 0
            for sym, offset, k in members:
                net += ps[k]
                total += (bbs[k] + bas[k]) / 2 - offset
            level = total / n - nskew[net]
            for sym, offset, k in members:
                best_bid = bbs[k]
                best_ask = bas[k]
                if best_ask - best_bid <= 2:
                    result[sym] = []
                    continue
                position = ps[k]
                fair = level + offset - skew[position]
                x = fair - 0.5
                bid = best_bid + 1 if x >= best_bid + 1 else int(x)
                x = fair + 0.5
                ask = best_ask - 1 if x < best_ask - 1 else int(x) + 1
                q = bq[position]
                if q:
                    r = sq[position]
                    result[sym] = [O(sym, bid, q), O(sym, ask, r)] if r else [O(sym, bid, q)]
                else:
                    r = sq[position]
                    result[sym] = [O(sym, ask, r)] if r else []

        if self.opts:
            off = ns + self.nfar
            ob = bbs[off:]
            oa = bas[off:]
            op = ps[off:]
            cache = self.cache
            lists = list(map(cache.get, zip(self.oidx, ob, oa, op)))
            if None in lists:
                opts = self.opts
                for i in compress(self.oidx, map(is_, lists, self.nones)):
                    lists[i] = cache[(i, ob[i], oa[i], op[i])] = self._option(opts[i], ob[i], oa[i], op[i])
                if len(cache) > CACHE_MAX:
                    cache.clear()
            result.update(zip(self.opts, lists))
        return result

    @staticmethod
    def _option(sym, best_bid, best_ask, position):
        if best_ask - best_bid <= 2:
            return []
        fair = (best_bid + best_ask) / 2 - OPT_SKEW * position / OPTION_LIMIT
        bid = int(fair - 0.5)
        if bid > best_bid + 1:
            bid = best_bid + 1
        ask = int(fair + 0.5) + 1
        if ask < best_ask - 1:
            ask = best_ask - 1
        orders = []
        if position < OPTION_LIMIT and bid < best_ask and bid > 0:
            orders.append(Order(sym, bid, min(OPT_SIZE, OPTION_LIMIT - position)))
        if position > -OPTION_LIMIT and ask > best_bid:
            orders.append(Order(sym, ask, -min(OPT_SIZE, OPTION_LIMIT + position)))
        return orders

    # ------------------------------------------------- exact slow path (missing or one-sided books)
    def _slow(self, depths, pos):
        O = Order
        result = {}
        get = depths.get
        pget = pos.get
        ema = self.ema if self.ema is not None else [None] * self.ns
        new = list(ema)
        for i, (sym, limit, size, crop) in enumerate(self.single_info):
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
            previous = ema[i]
            fair = mid if previous is None else previous + (mid - previous) / 20
            new[i] = fair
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
        self.ema = new

        for limit, size, _, members in self.group_info:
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
                position = pget(sym, 0)
                net += position
                total += (best_bid + best_ask) / 2 - offset
                books.append((sym, offset, best_bid, best_ask, position))
            if not books:
                continue
            level = total / len(books) - NET_SKEW * net / (len(books) * limit)
            for sym, offset, best_bid, best_ask, position in books:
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

        option = self._option
        for sym in self.opts:
            depth = get(sym)
            if depth is None:
                continue
            buys = depth.buy_orders
            sells = depth.sell_orders
            if not buys or not sells:
                continue
            orders = option(sym, max(buys), min(sells), pget(sym, 0))
            if orders:
                result[sym] = orders
        return result
