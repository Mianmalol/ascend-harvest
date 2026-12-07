"""Harvest flow v6 (research arm, not submitted): flow v5 with a cap on each crop's option exposure.

Options guard. Flow v1's option quotes offer 10 lots a side on every option up to 50 lots each, with nothing that
looks at the crop as a whole. A player who wants to be long a crop can buy calls and sell puts from us on every
strike until we carry the opposite position to the close (Day 37: short 151 BROCCOLI calls against 12 futures).
This trader keeps one number per crop, the exposure: futures position plus each option position times its delta
(how much the option moves when the crop moves by one; read from the option prices themselves as the fall in the
call price from one strike to the next, divided by the strike gap; a put's delta is the call's minus one). While
the exposure is at or beyond OPT_CAP times one futures contract's limit, the option quotes that would push it
further are not sent: short the crop, we stop offering calls and stop bidding puts; long, the reverse. If the
one-way-flow guard has switched off the other side at the same time, that crop's options are not quoted at all.
The exposure is updated from our own fills each tick and recomputed exactly every CAP_EVERY ticks and after a
tick on which only a basket take was sent. OPT_CAP = 0 turns the guard off and gives flow v5's orders.

Below is flow v5, the tripwire, unchanged: flow v2 that listens for the informed bots.

The exchange names the bot on the other side of each of our fills, and a few named bots (INFORMED) trade ahead of
price moves. Flow v2 does not quote the basket, so it never hears them there. This trader rests one lot on each
side of the basket, TRIP_DELTA from fair value. The quotes are not there to earn; a fill tells us who is trading.
It keeps a count of the informed bots' trades against our four spot quotes: +1 when one buys from us, -1 when one
sells to us, fading with a half-life of 500 ticks.

FOLLOW "first": while the count is beyond INF_TAKE either way, the basket position follows it (+29 or -29).
Otherwise flow v2's rule applies: the scaled flow of other traders' basket prints decides, at TAKE_Z.
FOLLOW "names": only the count moves the basket, and the direction is kept until the count passes the threshold
the other way; the flow score is ignored.

Either way the position is reached by taking the bots' best quote, never more than the size shown, and a take is
sent alone as in flow v2. Takes start only when the position is REFILL or more lots short of where it should be,
so that single tripwire fills are not chased.

Everything below is flow v1, unchanged.

Spot (the three crops). The center is the mean of the two bot quote levels' midpoints (each level
is fair value plus independent noise, so the mean is a better read of fair value now than any moving average),
plus a drift forecast, minus an inventory lean. The drift forecast has two parts: recent signed taker flow,
divided by its own running size so it reads the same on quiet bot days and busy player days, and four small
order-book terms. Quotes sit a set distance from that center, wherever that lands inside the spread. When the
flow of the last ten or so ticks is clearly one-directional, the side it would hit is not quoted at all.

Futures keep options v1's rules (nearest contracts around a 20-tick average, the three longest-dated contracts
of each crop around their shared level) at hybrid v2's sizes. Options are quoted one tick inside the bots around
their own midpoint, as in options v1, with 10 lots a side instead of 20. Both get the same one-directional-flow
guard, measured per crop: over all of the crop's futures, and over all of its options (a call bought or a put
sold counts as buying).

A symbol the trader does not know (a new spot product, a future or option on an unknown crop) is left alone.
"""
import json
from itertools import compress
from math import ceil, floor, sqrt
from operator import attrgetter, is_

from datamodel import Order

SPOT_LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}

# ---- basket taker
BASKET = "VEGGIE_BASKET"
TAKE_Z = 1.5             # score at which the basket position follows the flow; best of five on bot days 22-29
RACE_FAST = True         # on a tick with a basket take, send only that order
INFORMED = frozenset(("B04", "B16", "B29", "B45", "B47"))   # fixed on bot days 22-29
INF_DECAY = 0.5 ** (1.0 / 500.0)                            # half-life of the count, 500 ticks
INF_TAKE = 1.5                                              # count at which the informed bots decide the direction
FOLLOW = "first"         # "first": informed count when beyond INF_TAKE, flow score otherwise; "names": count only
HOLD = 29                # basket position held, one short of the limit so that both tripwire quotes fit
REFILL = 4               # takes start when the position is this far from where it should be
TRIP_DELTA = 4.5         # tripwire quote distance from fair value
TRIP_SIZE = 1
FUTURE_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
OPTION_LIMIT = 50

# ---- spot
SPOT_DELTA = {"CARROT": 2.0, "POTATO": 2.0, "BROCCOLI": 2.0, "VEGGIE_BASKET": 4.5}  # quote distance from the center
SPOT_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5, "VEGGIE_BASKET": 4}
SPOT_SKEW = 2.0          # center shift at a full position
# fair-value change over the next 50 ticks per unit of scaled flow (slow average); bot days 22-29 only
FLOW_BETA = {"CARROT": 0.40, "POTATO": 0.72, "BROCCOLI": 0.43, "VEGGIE_BASKET": 1.62}
# same horizon, per unit of: last change of the two-level fair, the change before it, level-1 and level-2
# volume imbalance; bot days 22-29 only
BOOK_BETA = {
    "CARROT": (-0.15, -0.08, 0.25, 1.67),
    "POTATO": (-0.13, -0.07, 0.33, 2.89),
    "BROCCOLI": (-0.19, -0.12, 0.21, 0.76),
    "VEGGIE_BASKET": (0.0, 0.03, 0.63, 1.46),
}
SPOT_GUARD = {"CARROT": 0.75, "POTATO": 0.75, "BROCCOLI": 0.75, "VEGGIE_BASKET": 0.4}
Z_CAP = 3.0              # cap on the scaled flow
A_SLOW = 0.03            # averaging speed of the drift signal (about 33 ticks)
A_FAST = 0.1             # averaging speed of the guard signal (about 10 ticks)
A_VAR = 0.002            # averaging speed of the flow's running size
VAR_START = 9.0          # prior for the per-tick flow variance, forgotten at rate 1/(n+25)
NORM_SLOW = sqrt(A_SLOW / (2 - A_SLOW))   # an average of unit-variance noise has this standard deviation
NORM_FAST = sqrt(A_FAST / (2 - A_FAST))

# ---- futures (options v1's rules)
FUT_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5}
FAR_COUNT = 3
SLOPE = {"CARROT": 0.4, "POTATO": 0.0, "BROCCOLI": 0.6}
NET_SKEW = 4.0
FUT_GUARD = 1.0

# ---- options
OPT_SIZE = 10
OPT_SKEW = 4.0
OPT_MIN_DTE = 1
OPT_GUARD = 1.0
OPT_CAP = 2.0            # options guard: exposure cap per crop, in units of one futures contract's limit; 0 = off
CAP_EVERY = 100          # ticks between exact recomputations of exposure and option deltas

SAVE_EVERY = 100
CACHE_MAX = 200000

BUY = attrgetter("buy_orders")
SELL = attrgetter("sell_orders")


class Table(dict):
    """A value per integer key, filled on first use."""

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def __missing__(self, key):
        value = self[key] = self.fn(key)
        return value


def sizes(limit, size):
    buy = Table(lambda p: min(size, limit - p) if p < limit else 0)
    sell = Table(lambda p: -min(size, limit + p) if p > -limit else 0)
    return buy, sell


MODE = (0, 1, 2)          # guard x option sign -> 0 both sides, 1 bid only, 2 ask only (index -1 is the last)


class Trader:
    def __init__(self):
        self.count = -1
        self.day = None
        self.sentinel = None
        self.memo = ""
        self.n = 0
        self.ema = None
        self.cache = {}
        self.s_syms = ()
        self.spot = {}
        self.flow = {}
        self.prev_b = None
        self.prev_a = None
        self.raced = None       # basket position at the last take that was sent alone
        self.inf = 0.0
        self.side = 0
        self.chase = False
        self.w = []             # per symbol in self.all: exposure to its crop per lot (future 1, call delta, put delta - 1)
        self.xi = ()            # per symbol in self.all: its crop's slot in self.expo
        self.expo = []          # per crop: futures position plus option positions times delta
        self.ocap = ()          # per capped crop: (option flow record, crop slot, cap)
        self.copts = ()         # per crop slot: its option symbols
        self.ladders = ()       # per crop and expiry: ((strike, call index, put index), ...) by strike
        self.blocked = ()       # crop slots whose options are not quoted this tick
        self.xn = 0             # ticks until the next exact recomputation

    # ---------------------------------------------------------------- plan
    def _plan(self, listings, day):
        futures = {}
        options = []
        strikes = {}
        spot = []
        for sym, lst in listings.items():
            kind = getattr(lst, "kind", None)
            expiry = getattr(lst, "expiryDay", None)
            if kind in ("call", "put"):
                if lst.underlying in FUTURE_LIMITS and expiry is not None and expiry - day >= OPT_MIN_DTE:
                    options.append((sym, lst.underlying, 1 if kind == "call" else -1))
                    strikes[sym] = (expiry, getattr(lst, "strike", None))
            elif kind == "future":
                if lst.underlying in FUTURE_LIMITS and expiry is not None:
                    futures.setdefault(lst.underlying, []).append((expiry, sym))
            elif sym in SPOT_LIMITS:
                spot.append(sym)
        self.spot_syms = tuple(s for s in SPOT_LIMITS if s in spot and s != BASKET)
        self.has_basket = BASKET in spot
        # one flow record per crop's futures and per crop's options: [fast average, variance, ticks seen]
        names = ["F:" + c for c in futures] + list(dict.fromkeys("O:" + c for _, c, _ in options))
        key = {name: i for i, name in enumerate(names)}
        self.flows = [self.flow.setdefault(name, [0.0, VAR_START, 0]) for name in names]
        self.limits = tuple(FUT_GUARD if name[0] == "F" else OPT_GUARD for name in names)
        single = []
        groups = []
        far_syms = []
        for crop, lst in futures.items():
            lst.sort()
            far = lst[-FAR_COUNT:]
            for _, sym in lst[:len(lst) - len(far)]:
                single.append((sym, crop))
            if far:
                tbar = sum(e for e, _ in far) / len(far)
                members = tuple((sym, SLOPE[crop] * (e - tbar)) for e, sym in far)
                groups.append((crop, members))
                far_syms += [sym for sym, _ in members]
        old = dict(zip(self.s_syms, self.ema)) if self.ema is not None and self.count >= 0 else {}
        self.single = tuple((sym, key["F:" + crop], Table(lambda p, l=FUTURE_LIMITS[crop]: 2.0 * p / l),
                             *sizes(FUTURE_LIMITS[crop], FUT_SIZE[crop]), crop) for sym, crop in single)
        fast_groups = []
        k = len(single)
        for crop, members in groups:
            n = len(members)
            limit = FUTURE_LIMITS[crop]
            fast_groups.append((n, key["F:" + crop], Table(lambda net, n=n, l=limit: NET_SKEW * net / (n * l)),
                                Table(lambda p, l=limit: 2.0 * p / l), *sizes(limit, FUT_SIZE[crop]),
                                tuple((sym, offset, k + j) for j, (sym, offset) in enumerate(members)), crop))
            k += n
        self.groups = tuple(fast_groups)
        self.s_syms = tuple(s for s, _ in single)
        self.ns = len(single)
        self.nfut = len(single) + len(far_syms)
        self.opts = tuple(s for s, _, _ in options)
        self.oidx = tuple(range(len(options)))
        self.okey = tuple((key["O:" + c], g) for _, c, g in options)
        self.all = self.s_syms + tuple(far_syms) + self.opts
        # symbol -> (index in self.all, flow record, +1 when buying it is buying the crop)
        self.info = {sym: (i, key["F:" + crop], 1) for i, (sym, crop) in enumerate(single)}
        i = len(single)
        for crop, members in groups:
            for sym, _ in members:
                self.info[sym] = (i, key["F:" + crop], 1)
                i += 1
        for sym, c, g in options:
            self.info[sym] = (i, key["O:" + c], g)
            i += 1
        self.zeros = (0,) * len(self.all)
        # options guard: crop slots, per-lot exposure weights, strike ladders
        crops = list(dict.fromkeys([crop for _, crop in single] + [crop for crop, _ in groups] + [c for _, c, _ in options]))
        slot = {crop: j for j, crop in enumerate(crops)}
        index = {sym: rec[0] for sym, rec in self.info.items()}
        crop_of = {sym: crop for sym, crop in single}
        for crop, members in groups:
            for sym, _ in members:
                crop_of[sym] = crop
        ladder = {}
        for sym, c, g in options:
            crop_of[sym] = c
            series, k = strikes[sym]
            try:
                k = float(k)
            except (TypeError, ValueError):
                continue                                  # no usable strike: the option keeps its starting weight
            # one ladder per crop and expiry: a delta is read from the neighbouring strikes of the same expiry
            ladder.setdefault((c, series), {}).setdefault(k, [None, None])[0 if g > 0 else 1] = index[sym]
        self.xi = tuple(slot[crop_of[sym]] for sym in self.all)
        self.w = [1.0] * self.nfut + [0.5 * g for _, _, g in options]
        self.expo = [0.0] * len(crops)
        self.ladders = tuple(tuple((k, ci, pi) for k, (ci, pi) in sorted(rungs.items())) for rungs in ladder.values())
        self.copts = tuple(tuple(s for s, c, _ in options if c == crop) for crop in crops)
        self.ocap = tuple((key["O:" + crop], slot[crop], OPT_CAP * FUTURE_LIMITS[crop])
                          for crop in crops if "O:" + crop in key) if OPT_CAP > 0 else ()
        self.blocked = ()
        self.xn = 0
        self.nones = (None,) * len(options)
        self.ema = [old.get(s) for s in self.s_syms] if old else None
        self.nonesingle = (None,) * len(single)
        self.cache = {}
        self.prev_b = self.prev_a = None
        self.count = len(listings)
        self.day = day
        self.sentinel = next((lst[-1][1] for lst in futures.values()), next(iter(listings), None))

    # ---------------------------------------------------------------- run
    def run(self, state):
        listings = state.listings
        day = state.observations.plainValueObservations.get("day", 0)
        if len(listings) != self.count or day != self.day or self.sentinel not in listings:
            self._plan(listings, day)
        td = state.traderData
        if td != self.memo:
            try:
                fair = json.loads(td)["fair"] if td else {}
            except Exception:
                fair = {}
            if not isinstance(fair, dict):
                fair = {}
            self.ema = [fair.get(s) for s in self.s_syms]
        od = state.order_depths
        position = state.position
        own = state.own_trades
        market = state.market_trades

        inf = self.inf * INF_DECAY
        for sym in SPOT_LIMITS:
            trs = own.get(sym)
            if trs:
                for tr in trs:
                    if tr.buyer == "SUBMISSION":
                        if tr.seller in INFORMED:
                            inf -= 1.0
                    elif tr.buyer in INFORMED:
                        inf += 1.0
        self.inf = inf

        result = {}
        if self.has_basket:
            held = position.get(BASKET, 0)
            take, quotes = self._basket(od.get(BASKET), held, market.get(BASKET))
            if take is not None:
                if RACE_FAST and held != self.raced:      # alone only if the last take sent alone was filled
                    self.raced = held
                    self.xn = 0                           # this tick's fills are not read: recompute the exposure next tick
                    return {BASKET: take}, 0, self.memo
                result[BASKET] = take
            elif quotes:
                result[BASKET] = quotes
        for sym in self.spot_syms:
            orders = self._spot(sym, od.get(sym), position.get(sym, 0), market.get(sym), own.get(sym))
            if orders is not None:
                result[sym] = orders
        if self.all:
            try:
                ds = list(map(od.__getitem__, self.all))
            except KeyError:
                self._slow(result, od, position, market, own)
            else:
                try:
                    bbs = list(map(max, map(BUY, ds)))
                    bas = list(map(min, map(SELL, ds)))
                    whole = True
                except ValueError:
                    # an empty side reads as None: fine for an option (it is skipped), not for a future
                    bbs = [max(b) if b else None for b in map(BUY, ds)]
                    bas = [min(a) if a else None for a in map(SELL, ds)]
                    nf = self.nfut
                    whole = None not in bbs[:nf] and None not in bas[:nf]
                if whole:
                    ps = list(map(position.get, self.all, self.zeros))
                    guards = self._guards(bbs, bas, market, own)
                    if self.ocap:
                        if self.xn <= 0:
                            self._expose(bbs, bas, ps)
                            self.xn = CAP_EVERY
                        self.xn -= 1
                        self._cap(guards)
                    self._fast(result, bbs, bas, ps, guards)
                else:
                    self._slow(result, od, position, market, own)
        self.n += 1
        if self.n >= SAVE_EVERY:
            self.n = 0
            self.memo = json.dumps({"fair": dict(zip(self.s_syms, self.ema))}) if self.ema is not None else ""
        return result, 0, self.memo

    # ------------------------------------------------- basket: follow one-way flow by taking the bots' quote
    def _basket(self, depth, position, market):
        if depth is None:
            return None, None
        buys = depth.buy_orders
        sells = depth.sell_orders
        if not buys or not sells:
            return None, None
        bids = sorted(buys, reverse=True)
        asks = sorted(sells)
        bb = bids[0]
        ba = asks[0]
        f = (bb + ba + bids[1] + asks[1]) / 4 if len(bids) > 1 and len(asks) > 1 else (bb + ba) / 2
        st = self.spot.get(BASKET)
        if st is None:
            # previous fair, previous best bid and ask, ticks seen, flow variance, slow average
            st = self.spot[BASKET] = [f, bb, ba, 0, VAR_START, 0.0]
        f1, pbb, pba, n, var, slow = st
        flow = 0
        if market:
            for tr in market:
                p = tr.price
                if p >= pba or (p > pbb and p > f1):
                    flow += tr.quantity
                elif p <= pbb or p < f1:
                    flow -= tr.quantity
        sd = sqrt(var) if var > 1.0 else 1.0
        n += 1
        a = 1.0 / (n + 25)
        st[0] = f
        st[1] = bb
        st[2] = ba
        st[3] = n
        st[4] = var + (a if a > A_VAR else A_VAR) * (flow * flow - var)
        st[5] = slow = slow + A_SLOW * (flow - slow)
        z = slow / (sd * NORM_SLOW)
        inf = self.inf
        d = 1 if inf > INF_TAKE else (-1 if inf < -INF_TAKE else 0)
        if FOLLOW == "names":
            if d:
                self.side = d
            d = self.side
        elif not d:
            d = 1 if z >= TAKE_Z else (-1 if z <= -TAKE_Z else 0)
        if d:
            need = d * HOLD - position
            if need >= REFILL or need <= -REFILL:
                self.chase = True
            if self.chase:
                if need > 0:
                    return [Order(BASKET, ba, min(need, -sells[ba]))], None
                if need < 0:
                    return [Order(BASKET, bb, -min(-need, buys[bb]))], None
                self.chase = False
        else:
            self.chase = False
        limit = SPOT_LIMITS[BASKET]
        quotes = []
        bid = floor(f - TRIP_DELTA)
        ask = ceil(f + TRIP_DELTA)
        if bid >= ba:
            bid = ba - 1
        if ask <= bb:
            ask = bb + 1
        if position + TRIP_SIZE <= limit:
            quotes.append(Order(BASKET, bid, TRIP_SIZE))
        if position - TRIP_SIZE >= -limit:
            quotes.append(Order(BASKET, ask, -TRIP_SIZE))
        return None, quotes

    # ------------------------------------------------- spot
    def _spot(self, sym, depth, position, market, own):
        if depth is None:
            return None
        buys = depth.buy_orders
        sells = depth.sell_orders
        if not buys or not sells:
            return None
        bids = sorted(buys, reverse=True)
        asks = sorted(sells)
        bb = bids[0]
        ba = asks[0]
        two = len(bids) > 1 and len(asks) > 1
        f = (bb + ba + bids[1] + asks[1]) / 4 if two else (bb + ba) / 2
        st = self.spot.get(sym)
        if st is None:
            # previous fair, the one before, previous best bid and ask, ticks seen, flow variance, slow and fast averages
            st = self.spot[sym] = [f, f, bb, ba, 0, VAR_START, 0.0, 0.0]
        f1, f2, pbb, pba, n, var, slow, fast = st
        # signed taker flow of the previous tick, judged against the book the takers saw
        flow = 0
        if market:
            for tr in market:
                p = tr.price
                if p >= pba or (p > pbb and p > f1):
                    flow += tr.quantity
                elif p <= pbb or p < f1:
                    flow -= tr.quantity
        if own:
            for tr in own:
                if tr.buyer == "SUBMISSION":
                    flow -= tr.quantity      # a seller hit our bid
                else:
                    flow += tr.quantity
        sd = sqrt(var) if var > 1.0 else 1.0
        n += 1
        a = 1.0 / (n + 25)
        var += (a if a > A_VAR else A_VAR) * (flow * flow - var)
        slow += A_SLOW * (flow - slow)
        fast += A_FAST * (flow - fast)
        z = slow / (sd * NORM_SLOW)
        if z > Z_CAP:
            z = Z_CAP
        elif z < -Z_CAP:
            z = -Z_CAP
        bv1 = buys[bb]
        av1 = -sells[ba]
        b1, b2, b3, b4 = BOOK_BETA[sym]
        drift = FLOW_BETA[sym] * z + b1 * (f - f1) + b2 * (f1 - f2)
        if bv1 + av1:
            drift += b3 * (bv1 - av1) / (bv1 + av1)
        if two:
            bv2 = buys[bids[1]]
            av2 = -sells[asks[1]]
            if bv2 + av2:
                drift += b4 * (bv2 - av2) / (bv2 + av2)
        st[0] = f
        st[1] = f1
        st[2] = bb
        st[3] = ba
        st[4] = n
        st[5] = var
        st[6] = slow
        st[7] = fast
        limit = SPOT_LIMITS[sym]
        center = f + drift - SPOT_SKEW * position / limit
        delta = SPOT_DELTA[sym]
        bid = floor(center - delta)
        ask = ceil(center + delta)
        if bid >= ba:
            bid = ba - 1
        if ask <= bb:
            ask = bb + 1
        zg = fast / (sd * NORM_FAST)
        guard = SPOT_GUARD[sym]
        size = SPOT_SIZE[sym]
        orders = []
        if position < limit and zg >= -guard:
            orders.append(Order(sym, bid, min(size, limit - position)))
        if position > -limit and zg <= guard:
            orders.append(Order(sym, ask, -min(size, limit + position)))
        return orders

    # ------------------------------------------------- one-directional flow in a crop's futures or options
    def _guards(self, bbs, bas, market, own):
        """Per flow record: +1 when recent flow is buying (do not offer), -1 when selling (do not bid), else 0."""
        info = self.info
        expo = self.expo
        xi = self.xi
        w = self.w
        got = {}
        pb = self.prev_b
        pa = self.prev_a
        if pb is not None:
            for trades in filter(None, market.values()):
                rec = info.get(trades[0].symbol)
                if rec is not None:
                    i, k, sign = rec
                    lo = pb[i]
                    hi = pa[i]
                    if lo is None or hi is None:
                        continue
                    mid2 = lo + hi
                    q = 0
                    for tr in trades:
                        p = tr.price
                        if p >= hi or (p > lo and 2 * p > mid2):
                            q += tr.quantity
                        elif p <= lo or 2 * p < mid2:
                            q -= tr.quantity
                    if q:
                        got[k] = got.get(k, 0) + sign * q
        for trades in filter(None, own.values()):
            rec = info.get(trades[0].symbol)
            if rec is not None:
                q = 0
                for tr in trades:
                    q += -tr.quantity if tr.buyer == "SUBMISSION" else tr.quantity
                got[rec[1]] = got.get(rec[1], 0) + rec[2] * q
                i = rec[0]
                expo[xi[i]] -= q * w[i]                   # q is what the other side bought, so our position fell by q
        self.prev_b = bbs
        self.prev_a = bas
        out = []
        get = got.get
        k = 0
        for st, limit in zip(self.flows, self.limits):
            flow = get(k, 0)
            k += 1
            fast, var, n = st
            sd = sqrt(var) if var > 1.0 else 1.0
            n += 1
            a = 1.0 / (n + 25)
            st[1] = var + (a if a > A_VAR else A_VAR) * (flow * flow - var)
            st[0] = fast = fast + A_FAST * (flow - fast)
            st[2] = n
            zg = fast / (sd * NORM_FAST)
            out.append(1 if zg > limit else (-1 if zg < -limit else 0))
        return out

    def _expose(self, bbs, bas, ps):
        """Option deltas from the call prices across strikes, then each crop's exposure from the positions."""
        w = self.w
        for rungs in self.ladders:
            mids = []
            for _, ci, _ in rungs:
                if ci is None or bbs[ci] is None or bas[ci] is None:
                    mids.append(None)
                else:
                    mids.append((bbs[ci] + bas[ci]) / 2)
            last = len(rungs) - 1
            for m, (_, ci, pi) in enumerate(rungs):
                lo = m - 1 if m > 0 else m
                hi = m + 1 if m < last else m
                if lo == hi or mids[lo] is None or mids[hi] is None:
                    continue
                d = (mids[lo] - mids[hi]) / (rungs[hi][0] - rungs[lo][0])
                d = 0.0 if d < 0.0 else (1.0 if d > 1.0 else d)
                if ci is not None:
                    w[ci] = d
                if pi is not None:
                    w[pi] = d - 1.0
        expo = [0.0] * len(self.expo)
        xi = self.xi
        for i, p in enumerate(ps):
            if p:
                expo[xi[i]] += p * w[i]
        self.expo = expo

    def _cap(self, guards):
        """Past the cap, quote only the option side that brings the crop's exposure back."""
        expo = self.expo
        blocked = ()
        for k, j, cap in self.ocap:
            x = expo[j]
            if x <= -cap:
                want = 1                # short the crop: as if flow were buying (no call offers, no put bids)
            elif x >= cap:
                want = -1
            else:
                continue
            if guards[k] == -want:
                blocked += (j,)
            else:
                guards[k] = want
        self.blocked = blocked

    @staticmethod
    def _option(sym, best_bid, best_ask, position):
        """(both sides, bid only, ask only) for one option book and position."""
        none = []
        if best_bid is None or best_ask is None or best_ask - best_bid <= 2:
            return (none, none, none)
        fair = (best_bid + best_ask) / 2 - OPT_SKEW * position / OPTION_LIMIT
        bid = int(fair - 0.5)
        if bid > best_bid + 1:
            bid = best_bid + 1
        ask = int(fair + 0.5) + 1
        if ask < best_ask - 1:
            ask = best_ask - 1
        b = []
        a = []
        if position < OPTION_LIMIT and bid < best_ask and bid > 0:
            b.append(Order(sym, bid, min(OPT_SIZE, OPTION_LIMIT - position)))
        if position > -OPTION_LIMIT and ask > best_bid:
            a.append(Order(sym, ask, -min(OPT_SIZE, OPTION_LIMIT + position)))
        return (b + a, b, a)

    # ------------------------------------------------- futures and options, every futures book two-sided
    def _fast(self, result, bbs, bas, ps, guards):
        O = Order
        ema = self.ema
        if ema is None:
            ema = self.nonesingle
        new = []
        app = new.append
        for (sym, key, skew, bq, sq, _), best_bid, best_ask, position, previous in zip(self.single, bbs, bas, ps, ema):
            mid = (best_bid + best_ask) / 2
            fair = mid if previous is None else previous + (mid - previous) / 20
            app(fair)
            if best_ask - best_bid <= 2:
                result[sym] = []
                continue
            fair -= skew[position]
            x = fair - 0.5
            bid = best_bid + 1 if x >= best_bid + 1 else int(x)
            x = fair + 0.5
            ask = best_ask - 1 if x < best_ask - 1 else int(x) + 1
            g = guards[key]
            q = bq[position] if g >= 0 else 0
            r = sq[position] if g <= 0 else 0
            if q:
                result[sym] = [O(sym, bid, q), O(sym, ask, r)] if r else [O(sym, bid, q)]
            else:
                result[sym] = [O(sym, ask, r)] if r else []
        self.ema = new

        for n, key, nskew, skew, bq, sq, members, _ in self.groups:
            g = guards[key]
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
                q = bq[position] if g >= 0 else 0
                r = sq[position] if g <= 0 else 0
                if q:
                    result[sym] = [O(sym, bid, q), O(sym, ask, r)] if r else [O(sym, bid, q)]
                else:
                    result[sym] = [O(sym, ask, r)] if r else []

        if self.opts:
            off = self.nfut
            ob = bbs[off:]
            oa = bas[off:]
            op = ps[off:]
            cache = self.cache
            hits = list(map(cache.get, zip(self.oidx, ob, oa, op)))
            if None in hits:
                opts = self.opts
                for i in compress(self.oidx, map(is_, hits, self.nones)):
                    hits[i] = cache[(i, ob[i], oa[i], op[i])] = self._option(opts[i], ob[i], oa[i], op[i])
                if len(cache) > CACHE_MAX:
                    cache.clear()
            result.update(zip(self.opts, [h[MODE[guards[k] * sign]] for h, (k, sign) in zip(hits, self.okey)]))
            if self.blocked:
                for j in self.blocked:
                    for sym in self.copts[j]:
                        result[sym] = []

    # ------------------------------------------------- same rules when a book is missing or a future is one-sided
    def _slow(self, result, depths, pos, market, own):
        O = Order
        get = depths.get
        pget = pos.get

        def top(sym):
            depth = get(sym)
            if depth is None or not depth.buy_orders or not depth.sell_orders:
                return None, None
            return max(depth.buy_orders), min(depth.sell_orders)

        def quote(sym, fair, best_bid, best_ask, position, limit, size, g):
            bid = int(fair - 0.5)
            if bid > best_bid + 1:
                bid = best_bid + 1
            ask = int(fair + 0.5) + 1
            if ask < best_ask - 1:
                ask = best_ask - 1
            orders = []
            if position < limit and bid < best_ask and g >= 0:
                orders.append(O(sym, bid, min(size, limit - position)))
            if position > -limit and ask > best_bid and g <= 0:
                orders.append(O(sym, ask, -min(size, limit + position)))
            return orders

        tops = [top(sym) for sym in self.all]
        bbs = [t[0] for t in tops]
        bas = [t[1] for t in tops]
        guards = self._guards(bbs, bas, market, own)
        if self.ocap:
            self.xn = 0                 # a book is missing: no exact recomputation here, do one on the next whole tick
            self._cap(guards)
        ema = self.ema if self.ema is not None else [None] * self.ns
        new = list(ema)
        for i, (sym, key, skew, bq, sq, crop) in enumerate(self.single):
            best_bid = bbs[i]
            if best_bid is None:
                continue
            best_ask = bas[i]
            mid = (best_bid + best_ask) / 2
            previous = ema[i]
            fair = mid if previous is None else previous + (mid - previous) / 20
            new[i] = fair
            if best_ask - best_bid <= 2:
                result[sym] = []
                continue
            position = pget(sym, 0)
            result[sym] = quote(sym, fair - skew[position], best_bid, best_ask, position,
                                FUTURE_LIMITS[crop], FUT_SIZE[crop], guards[key])
        self.ema = new

        for n, key, nskew, skew, bq, sq, members, crop in self.groups:
            books = []
            total = 0.0
            net = 0
            for sym, offset, k in members:
                best_bid = bbs[k]
                if best_bid is None:
                    continue
                position = pget(sym, 0)
                net += position
                total += (best_bid + bas[k]) / 2 - offset
                books.append((sym, offset, best_bid, bas[k], position))
            if not books:
                continue
            limit = FUTURE_LIMITS[crop]
            level = total / len(books) - NET_SKEW * net / (len(books) * limit)
            for sym, offset, best_bid, best_ask, position in books:
                if best_ask - best_bid <= 2:
                    result[sym] = []
                    continue
                result[sym] = quote(sym, level + offset - skew[position], best_bid, best_ask, position,
                                    limit, FUT_SIZE[crop], guards[key])

        off = self.nfut
        for j, sym in enumerate(self.opts):
            best_bid = bbs[off + j]
            if best_bid is None:
                continue
            k, sign = self.okey[j]
            orders = self._option(sym, best_bid, bas[off + j], pget(sym, 0))[MODE[guards[k] * sign]]
            if orders:
                result[sym] = orders
        for j in self.blocked:
            for sym in self.copts[j]:
                result.pop(sym, None)
