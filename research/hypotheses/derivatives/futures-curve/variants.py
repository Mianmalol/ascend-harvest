"""Development trader for the component tests. Switches: CURVE + LEVEL ("fwd" = arm Afwd, "mid" = arm Amid), CONV = arm B."""
import json
from math import exp

from datamodel import Order

SPOT_LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUTURE_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
QUOTE_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5, "VEGGIE_BASKET": 4}
OPTION_LIMIT = 50

# ---- component switches (replaced per experiment)
CURVE = False        # anchor far futures (>= FAR_DAYS to expiry) on a shared crop level
LEVEL = "fwd"        # "fwd" = options parity forward, "mid" = mean of far futures mids
FAR_DAYS = 7
SLOPE = {"CARROT": 0.4, "POTATO": 0.0, "BROCCOLI": 0.6}  # mark-curve slope per day of expiry
NET_SKEW = 4.0       # extra center shift per full net far-futures position in the crop
TAKE = 0             # cross the spread when center beats the far touch by this much (0 = off)
CONV = False         # same-expiry conversion / reversal arbitrage
CONV_EDGE = 2.0
CONV_SIZE = 5
RATE = 0.185


class Trader:
    def __init__(self):
        self.info = None

    def setup(self, state):
        info = {}
        chains = {}
        for sym, lst in state.listings.items():
            kind = getattr(lst, "kind", None)
            und = getattr(lst, "underlying", None)
            if kind in ("call", "put"):
                chains.setdefault(und, {}).setdefault(lst.expiryDay, {}).setdefault(lst.strike, [None, None])[
                    0 if kind == "call" else 1] = sym
                continue
            if kind == "future":
                info[sym] = (und, FUTURE_LIMITS[und], QUOTE_SIZE[und], lst.expiryDay)
            else:
                info[sym] = (None, SPOT_LIMITS[sym], QUOTE_SIZE.get(sym, 5), None)
        self.info = info
        self.chains = {}
        for crop, by_exp in chains.items():
            exp_day = max(by_exp)
            self.chains[crop] = (exp_day, [(k, c, p) for k, (c, p) in sorted(by_exp[exp_day].items()) if c and p])

    def forward(self, crop, depths, day, ts):
        exp_day, legs = self.chains[crop]
        t = (exp_day + 1 - day - ts / 1e6) / 365.0
        df = exp(-RATE * t)
        tot = 0.0
        n = 0
        for k, c, p in legs:
            dc = depths.get(c)
            dp = depths.get(p)
            if dc is None or dp is None or not dc.buy_orders or not dc.sell_orders or not dp.buy_orders or not dp.sell_orders:
                continue
            tot += k + ((max(dc.buy_orders) + min(dc.sell_orders)) - (max(dp.buy_orders) + min(dp.sell_orders))) / (2 * df)
            n += 1
        return (tot / n if n else None), df, exp_day

    def run(self, state):
        if self.info is None or any(s not in self.info for s in state.order_depths if s in state.listings and getattr(state.listings[s], "kind", None) not in ("call", "put")):
            self.setup(state)
        mem = json.loads(state.traderData) if state.traderData else {}
        fairs = mem.get("fair", {})
        day = int(state.observations.plainValueObservations.get("day", mem.get("day", 0)))
        mem_day = day
        depths = state.order_depths
        positions = state.position
        ts = state.timestamp
        result = {}

        # ---- crop-level references for far futures
        levels = {}
        if CURVE or CONV:
            far = {}
            for sym, (und, lim, size, expd) in self.info.items():
                if expd is not None and expd + 1 - day >= FAR_DAYS:
                    d = depths.get(sym)
                    if d is not None and d.buy_orders and d.sell_orders:
                        far.setdefault(und, []).append((sym, expd, (max(d.buy_orders) + min(d.sell_orders)) / 2))
            for crop, lst in far.items():
                tbar = sum(e for _, e, _ in lst) / len(lst)
                slope = SLOPE[crop]
                if LEVEL == "fwd":
                    fwd, df, _ = self.forward(crop, depths, day, ts)
                    if fwd is None:
                        continue
                    base = fwd
                else:
                    base = sum(m - slope * (e - tbar) for _, e, m in lst) / len(lst)
                net = sum(positions.get(s, 0) for s, _, _ in lst)
                lim = FUTURE_LIMITS[crop]
                levels[crop] = (base, tbar, slope, NET_SKEW * net / (len(lst) * lim), {s for s, _, _ in lst})

        # ---- conversion arbitrage on the same-expiry future
        conv_syms = set()
        if CONV:
            for crop, (exp_day, legs) in self.chains.items():
                fsym = f"{crop}_F{exp_day}"
                fd = depths.get(fsym)
                if fd is None or not fd.buy_orders or not fd.sell_orders:
                    continue
                t = (exp_day + 1 - day - ts / 1e6) / 365.0
                df = exp(-RATE * t)
                fb = max(fd.buy_orders)
                fa = min(fd.sell_orders)
                flim = FUTURE_LIMITS[crop]
                fpos = positions.get(fsym, 0)
                best = None
                for k, c, p in legs:
                    dc = depths.get(c)
                    dp = depths.get(p)
                    if dc is None or dp is None or not dc.buy_orders or not dc.sell_orders or not dp.buy_orders or not dp.sell_orders:
                        continue
                    ca, cb = min(dc.sell_orders), max(dc.buy_orders)
                    pa, pb = min(dp.sell_orders), max(dp.buy_orders)
                    e1 = fb - k - (ca - pb) / df       # short future, long call, short put
                    e2 = k + (cb - pa) / df - fa       # long future, short call, long put
                    if e1 > CONV_EDGE and (best is None or e1 > best[0]):
                        q = min(CONV_SIZE, fd.buy_orders[fb], -dc.sell_orders[ca], dp.buy_orders[pb],
                                flim + fpos, OPTION_LIMIT - positions.get(c, 0), OPTION_LIMIT + positions.get(p, 0))
                        if q > 0:
                            best = (e1, [(fsym, fb, -q), (c, ca, q), (p, pb, -q)])
                    if e2 > CONV_EDGE and (best is None or e2 > best[0]):
                        q = min(CONV_SIZE, -fd.sell_orders[fa], dc.buy_orders[cb], -dp.sell_orders[pa],
                                flim - fpos, OPTION_LIMIT + positions.get(c, 0), OPTION_LIMIT - positions.get(p, 0))
                        if q > 0:
                            best = (e2, [(fsym, fa, q), (c, cb, -q), (p, pa, q)])
                if best:
                    for s, px, q in best[1]:
                        result[s] = [Order(s, px, q)]
                        conv_syms.add(s)

        # ---- market making (speed.py rules unless the curve anchor applies)
        for product, (und, limit, size, expd) in self.info.items():
            depth = depths.get(product)
            if depth is None or not depth.buy_orders or not depth.sell_orders:
                continue
            best_bid = max(depth.buy_orders)
            best_ask = min(depth.sell_orders)
            mid = (best_bid + best_ask) / 2
            previous = fairs.get(product)
            fair = mid if previous is None else previous + (mid - previous) / 20
            fairs[product] = fair
            if product in conv_syms:
                continue
            orders = []
            result[product] = orders
            if best_ask - best_bid <= 2:
                continue
            position = positions.get(product, 0)
            lv = levels.get(und) if (CURVE and und is not None) else None
            if lv is not None and product in lv[4]:
                base, tbar, slope, net_shift, _ = lv
                fair = base + slope * (expd - tbar) - net_shift
            elif product in ("CARROT", "POTATO", "BROCCOLI"):
                fair = (fair + mid) / 2
            fair -= 2.0 * position / limit

            if TAKE and lv is not None and product in lv[4]:
                if fair - best_ask >= TAKE and position < limit:
                    q = min(size, limit - position, -depth.sell_orders[best_ask])
                    orders.append(Order(product, best_ask, q))
                    continue
                if best_bid - fair >= TAKE and position > -limit:
                    q = min(size, limit + position, depth.buy_orders[best_bid])
                    orders.append(Order(product, best_bid, -q))
                    continue

            bid = min(best_bid + 1, int(fair - 0.5))
            ask = max(best_ask - 1, int(fair + 0.5) + 1)
            if position < limit and bid < best_ask:
                orders.append(Order(product, bid, min(size, limit - position)))
            if position > -limit and ask > best_bid:
                orders.append(Order(product, ask, -min(size, limit + position)))

        return result, 0, json.dumps({"fair": fairs, "day": mem_day})
