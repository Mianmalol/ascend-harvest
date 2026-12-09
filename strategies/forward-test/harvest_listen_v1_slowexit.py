"""Harvest listen v1 with the jump rule and the slow exit (candidate of note section 23, not submitted).

The Day 38 entry (harvest_listen_v1_jump.py, revision 9150e94) with one addition, the slow exit below. With OUT = 0
it sends that file's orders.

The exchange names the other side of each of our fills, and a few bots trade ahead of the price. This trader holds
no view of fair value. It rests one lot on each side of the three crops, the basket and every future, one tick
inside the bots' quote, to hear who is trading, and it follows the names it trusts.

Tally. A trusted bot's fill on a crop or basket quote adds its weight to that bot's fading tally: plus when it
bought from us (lifted our ask), minus when it sold to us. B47's fills on a crop's futures feed a slower tally.
A crop's confidence is the sum of its spot tallies; the basket's is its own tallies plus half of the three crops';
a crop's futures use the B47 tally.

Follow. While confidence is at or beyond THR either way, the position moves toward RESERVE lots short of the limit
on that side by taking the bots' best quote, never more than the size shown. While it is inside THR the position
held is kept, so a position is only undone by confidence the other way. Inside SLACK lots of the aim nothing is
topped up, and one lot is handed back only at the full limit, so that both one-lot quotes can keep resting. A
future expiring today is listened to and not traded. Confidence is read at every trusted fill and otherwise every
EVERY ticks.

Only a fill on one of our resting quotes counts, for bots and players alike; our own takes are never read as a signal.

Players. A name that is not a bot code is scored on its fills against our resting quotes: the move its way after
100 ticks (500 for futures) in half-spreads, counted by episode (fills less than one horizon apart share an
outcome). It is followed while its episode score and mean lead are high enough, and then each of its fills adds
NEW_W to a separate tally that fades quickly. When that tally fades, a position it caused goes back to where it stood
before the player's tally took over.
SEEDS are the Day 37 basket episodes of three players, which leave them just under the line.

Jump rule. BROCCOLI's price moves in one-tick jumps, and B33 trades on our BROCCOLI quote one or two ticks before
each one, in its direction. When that fill arrives and the price has not yet jumped, then for this one tick the
bots still quote the old price: in BROCCOLI, its futures and the basket one order takes the bots' first JUMP_LEVELS
price levels that way, to one lot short of the limit, and the one-lot quote the jump would run over is left out.
Afterwards the follow rule's band takes the position back toward its aim; where it has no side, the position
returns to where it stood, the way a player-led position does.

Slow exit. The entry keeps a position after its confidence has faded and undoes it only on confidence the other
way. Here, once the confidence of a group's lapsed side, read in that side's direction, is below OUT x THR (with OUT
= 1/8 about three half-lives after the lapse), the group is taken back to within SLACK lots of zero by taking the
bots' best quote, once. Each product is freed as soon as it is there and is not flattened again; the exit ends when
every product is freed or after FLAT_MAX ticks. Then the position is free until a new side is set.
A position that a followed player caused goes back to where it stood when the player's tally fades; if the lapsed
side's exit is due by then, it goes straight to zero instead. A jump order that arrives while a group is going flat
is taken back to flat with the rest. An exit is judged only when the confidence is read.

Evidence and tests: research/hypotheses/fair-value/README.md, sections 5 and 12 to 23.
"""
from itertools import compress
from math import ceil, floor, sqrt
from operator import add, attrgetter, gt, is_, lt, mul

from datamodel import Order

SPOT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40}   # crop -> spot position limit
FUT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}     # crop -> limit of each futures contract
BASKET, BASKET_LIMIT = "VEGGIE_BASKET", 30

# trusted bots: name -> (weight, half-life in ticks), fixed on bot days 22-29
VOICES = {"B45": (1.0, 200), "B16": (1.0, 100), "B04": (1 / 3, 50), "B29": (1 / 3, 20)}   # fills on crops and the basket
FUT_VOICES = {"B47": (1.0, 1000)}                                                         # fills on futures
THR = 0.5          # confidence that sets the side
RESERVE = 2        # the aim is this many lots short of the limit
SLACK = 2          # no top-up while this close to the aim
FLIP = 1           # -1 follows the wrong way (the control)
FRONT = 0          # untested: above 0, quote this fraction of the bots' half-spread from the mid when that is tighter

# players: (name, family) -> (episodes, sum and sum of squares of episode leads, fills) from Day 37; family 1 = basket
SEEDS = {("Thomas", 1): (28, 111.8, 1648.6, 60), ("Susie", 1): (25, 149.1, 3298.3, 57), ("Attis", 1): (26, 203.5, 9664.7, 79)}
SCORE_BOTS = False                 # True scores bot codes too (the cold-start report)
NEW_W = 0.4                        # weight of a followed name's fill
H = (100, 100, 500)                # scoring horizon and fade of a followed name: crops, basket, futures
EP_MIN, EP_TODAY, Z_ON, Z_OFF, X_ON, X_OFF = 10, 5, 3.0, 2.0, 1.0, 0.5
WIDE = 1 << 14                     # quote cache key; two books can only share a key if a spread exceeds this
EVERY = 4                          # with no trusted fill, confidence is read again every this many ticks

JUMP_BOT, JUMP_CROP = "B33", "BROCCOLI"   # this bot's fill on this crop's spot quote announces a jump; None = off
JUMP_MIN = 8                       # a move this large since the last tick means the jump has already shown
JUMP_LEVELS = 2                    # price levels of the bots' book one jump order may take

OUT = 1 / 8                        # go flat once a lapsed side's confidence is below OUT x THR; 0 = never (the entry)
FLAT_MAX = 50                      # ticks after which an exit that has not reached flat is given up

BUY = attrgetter("buy_orders")
SELL = attrgetter("sell_orders")
GROUPS = range(7)                  # 0-2 the crops' spot, 3 the basket, 4-6 the crops' futures; 7 = listened to only


class Trader:
    def __init__(self):
        self.count = -1

    def _plan(self, listings, day):
        crops = list(SPOT)
        rows = [(c, SPOT[c], j, j, j) for j, c in enumerate(crops) if c in listings]     # symbol, limit, group, column, crop
        if BASKET in listings:
            rows.append((BASKET, BASKET_LIMIT, 3, 3, -1))
        for sym, lst in listings.items():
            c, expiry = getattr(lst, "underlying", None), getattr(lst, "expiryDay", None)
            if getattr(lst, "kind", None) == "future" and c in FUT and expiry is not None:
                j = crops.index(c)
                rows.append((sym, FUT[c], 4 + j if expiry > day else 7, -1, j))
        self.syms = tuple(r[0] for r in rows)
        n = len(rows)
        self.idx, self.zeros, self.nones = tuple(range(n)), (0,) * n, (None,) * n
        self.ix = {s: k for k, s in enumerate(self.syms)}
        self.lim = [r[1] for r in rows]
        self.grp = [r[2] for r in rows]
        self.col = [r[3] for r in rows]                  # tally column of a crop or the basket, else -1
        self.crop = [r[4] for r in rows]
        self.members = [[k for k in self.idx if self.grp[k] == g] for g in GROUPS]
        self.lo = [1 - L for L in self.lim]              # positions inside [lo, hi] need no order
        self.hi = [L - 1 for L in self.lim]
        self.side = [0] * 7                              # per group: 0 keep the position, 1 or -1 move to that side, 2 go home, 3 go flat
        self.exits = bool(OUT)
        self.fresh = [-1] * 7                            # tick the confidence last stood at or beyond THR; -1 = nothing to exit
        self.flat = set()                                # products still going flat
        self.out_t = [0] * 7                             # tick each group's exit began
        self.t = 0
        self.was = [0] * 7                               # the side it set then
        self.led = set()                                 # groups whose position a followed player caused
        self.home = [0] * n                              # where each position stood when the player's tally took over
        # every fading tally in one list: a row of four per voice (three crops and the basket), a row of three per
        # futures voice (the crops), then one per group for the followed players
        a, b = 4 * len(VOICES), 4 * len(VOICES) + 3 * len(FUT_VOICES)
        self.X = [0.0] * (b + 7)
        half = [hl for _, hl in VOICES.values() for _ in range(4)] + [hl for _, hl in FUT_VOICES.values() for _ in range(3)]
        half += [H[0]] * 3 + [H[1]] + [H[2]] * 3
        self.keep = [[0.5 ** (age / hl) for hl in half] for age in range(EVERY + 1)]    # what is left after age ticks
        self.age = 0                                     # ticks since the tallies were brought up to date
        self.cut = [slice(j, a, 4) for j in range(4)] + [slice(a + j, b, 3) for j in range(3)]
        self.pbase = b
        self.live = False                                # some scored name is being followed
        self.roles = {name: (1, 4 * i, w * FLIP) for i, (name, (w, _)) in enumerate(VOICES.items())}
        self.roles.update((name, (2, a + 3 * i, w * FLIP)) for i, (name, (w, _)) in enumerate(FUT_VOICES.items()))
        self.due = {}                                    # tick -> fills whose outcome can be read then
        self.cache = [{} for _ in rows]                  # per product: best bid x WIDE + best ask -> [our bid, our ask]
        self.wide = (WIDE,) * n
        self.one = [({}, {}) for _ in rows]              # per product: price -> our one-lot bid, our one-lot ask
        self.pb = self.pa = None                         # the previous tick's best bids and asks
        self.jk, self.jgroups = -1, ()
        if JUMP_BOT and JUMP_CROP in self.ix:
            j = crops.index(JUMP_CROP)
            self.jk, self.jgroups = self.ix[JUMP_CROP], (j, 3, 4 + j)      # the trigger; the groups a jump moves
            self.roles[JUMP_BOT] = (4,)
        self.count = len(listings)

    def run(self, state):
        t = self.t = state.timestamp // 100
        if not t or len(state.listings) != self.count:   # a new day, or a product came or went
            self._plan(state.listings, state.observations.plainValueObservations.get("day", 0))
        syms = self.syms
        if not syms:
            return {}, 0, ""

        # ---- listen: last tick's fills, by name
        roles, ix, adds, pb, pa = self.roles, self.ix, [], self.pb, self.pa
        jump = 0
        for trades in filter(None, map(state.own_trades.get, syms)):
            for tr in trades:
                if tr.buyer == "SUBMISSION":
                    name, s = tr.seller, -1              # it sold to us
                else:
                    name, s = tr.buyer, 1                # it bought from us
                role = roles.get(name)
                if role is None:
                    role = self._role(name)
                kind = role[0]
                if not kind:
                    continue
                k = ix[tr.symbol]
                if pb is None or not pb[k] < tr.price < pa[k]:
                    continue                             # not a fill on our resting quote: a take of ours says nothing
                if kind == 1:
                    if self.col[k] >= 0:
                        adds.append((role[1] + self.col[k], s * role[2]))
                elif kind == 2:
                    if self.col[k] < 0:
                        adds.append((role[1] + self.crop[k], s * role[2]))
                elif kind == 4:
                    if k == self.jk:
                        jump += s
                else:
                    self._heard(role, k, s, t, adds)

        # ---- confidence per group, and what it asks of the position
        ps = list(map(state.position.get, syms, self.zeros))
        lo, hi = self.lo, self.hi
        self.age += 1
        if adds or self.age >= EVERY or self.live:       # a tally only moves a side at a fill or by fading
            X = self.X = list(map(mul, self.X, self.keep[self.age]))
            self.age = 0
            for i, v in adds:
                X[i] += v
            c0, c1, c2, c3, u0, u1, u2 = [sum(X[c]) for c in self.cut]
            conf = (c0, c1, c2, c3 + 0.5 * (c0 + c1 + c2), u0, u1, u2)
            if self.live or self.led:
                self._sides(conf, ps, t)
            else:
                side = self.side
                for g, s in zip(GROUPS, conf):
                    w = 1 if s >= THR else -1 if s <= -THR else 0
                    if self.exits:
                        if w:
                            self.fresh[g], self.was[g] = t, w
                        else:
                            w = self._fade(g, s, t, ps)
                    if w != side[g]:
                        self._aim(g, w)

        # ---- books and the two one-lot quotes of every product
        od = state.order_depths
        try:
            ds = list(map(od.__getitem__, syms))
            bbs = list(map(max, map(BUY, ds)))
            bas = list(map(min, map(SELL, ds)))
        except (KeyError, ValueError):                   # a missing or one-sided book reads as 0, 0 and is left alone
            ds = list(map(od.get, syms))
            ok = [d is not None and bool(d.buy_orders) and bool(d.sell_orders) for d in ds]
            bbs = [max(d.buy_orders) if o else 0 for d, o in zip(ds, ok)]
            bas = [min(d.sell_orders) if o else 0 for d, o in zip(ds, ok)]
        keys = list(map(add, map(mul, bbs, self.wide), bas))
        quotes = list(map(dict.get, self.cache, keys))
        if None in quotes:
            for k in compress(self.idx, map(is_, quotes, self.nones)):
                quotes[k] = self.cache[k][keys[k]] = self._quotes(k, bbs[k], bas[k])
        result = dict(zip(syms, quotes))

        # ---- follow: only products outside their band need more than the two quotes
        if True in map(lt, ps, lo) or True in map(gt, ps, hi):
            for k in self.idx:
                if ps[k] < lo[k] or ps[k] > hi[k]:
                    result[syms[k]] = self._act(k, ps[k], bbs[k], bas[k], ds[k], quotes[k])

        if jump:
            k = self.jk
            w = 1 if jump > 0 else -1
            if bas[k] and w * (bbs[k] + bas[k] - pb[k] - pa[k]) < 2 * JUMP_MIN:      # the jump has not shown yet
                self._jump(w, ps, bbs, bas, ds, quotes, result)

        if self.due:
            done = self.due.pop(t, None)
            if done:
                self._score(done, bbs, bas)
        self.pb, self.pa = bbs, bas
        return result, 0, ""

    def _quotes(self, k, bb, ba):
        """One lot each side, one tick inside the bots' quote; nothing when the spread leaves no room."""
        if ba - bb < 3:
            return []
        bid, ask = bb + 1, ba - 1
        if FRONT:
            mid, e = (bb + ba) / 2, FRONT * (ba - bb) / 2
            bid, ask = max(bid, floor(mid - e)), min(ask, ceil(mid + e))
        bids, asks = self.one[k]
        ob, oa = bids.get(bid), asks.get(ask)
        if ob is None:
            ob = bids[bid] = Order(self.syms[k], bid, 1)
        if oa is None:
            oa = asks[ask] = Order(self.syms[k], ask, -1)
        return [ob, oa]

    def _fade(self, g, s, t, ps):
        """The slow exit, for a group with no side set: 3 while some of its products are going flat, else 0."""
        if self.side[g] == 3:                            # going flat: free each product once it is there
            flat, lo, hi, left = self.flat, self.lo, self.hi, False
            for k in self.members[g]:
                if k in flat:
                    if lo[k] <= ps[k] <= hi[k]:
                        flat.discard(k)
                        lo[k], hi[k] = 1 - self.lim[k], self.lim[k] - 1
                    else:
                        left = True
            return 3 if left and t - self.out_t[g] < FLAT_MAX else 0
        if self._due(g, s):
            self.fresh[g] = -1
            return 3
        return 0

    def _due(self, g, s):
        """A lapsed side whose confidence has faded below OUT x THR in its own direction."""
        return self.fresh[g] >= 0 and self.was[g] * s < OUT * THR

    def _sides(self, conf, ps, t):
        """The sides when a followed player's tally can be live: it adds to the bots' confidence for a while."""
        side, led, lo, hi = self.side, self.led, self.lo, self.hi
        P = self.X[self.pbase:]
        P[3] += 0.5 * (P[0] + P[1] + P[2])
        for g, s, e in zip(GROUPS, conf, P):
            w = b = 1 if s >= THR else -1 if s <= -THR else 0
            if e:
                s += e
                w = 1 if s >= THR else -1 if s <= -THR else 0
            if w and w != b:                             # the player's tally makes or turns this side
                if g not in led:
                    led.add(g)
                    for k in self.members[g]:
                        self.home[k] = ps[k]
            elif w:                                      # the bots' own confidence is in charge
                led.discard(g)
                if self.exits:
                    self.fresh[g], self.was[g] = t, w
            elif g in led:                               # the player's tally has faded: back to where the position stood
                w = 2
                if self.exits and self._due(g, s):       # and the lapsed side's exit is due: straight to zero
                    self.fresh[g] = -1
                    for k in self.members[g]:
                        self.home[k] = 0
                    self._aim(g, 2)
                elif side[g] == 2 and all(lo[k] <= ps[k] <= hi[k] for k in self.members[g]):
                    led.discard(g)
                    w = 0
            elif self.exits:
                w = self._fade(g, s, t, ps)
            if w != side[g]:
                self._aim(g, w)

    def _aim(self, g, w):
        """Set what a group's position should do and the band of positions that need no order."""
        self.side[g] = w
        if w == 3:
            self.flat.update(self.members[g])
            self.out_t[g] = self.t
        elif self.flat:
            self.flat.difference_update(self.members[g])
        for k in self.members[g]:
            L = self.lim[k]
            a, h = w * (L - RESERVE), 0 if w == 3 else self.home[k]
            self.lo[k], self.hi[k] = ((1 - L, L - 1) if not w else (max(1 - L, h - SLACK), min(L - 1, h + SLACK)) if w >= 2
                                      else (a - SLACK, L - 1) if w > 0 else (1 - L, a + SLACK))

    def _act(self, k, p, bb, ba, depth, quotes):
        """A product outside its band: take toward the aim, or hand one lot back at the full limit."""
        if ba <= bb:
            return []
        L, g = self.lim[k], self.grp[k]
        buy = sell = 0
        w = self.side[g] if g < 7 else 0
        if w == 3 and k not in self.flat:                # freed from going flat
            w = 0
        if w:
            need = (self.home[k] if w == 2 else 0 if w == 3 else w * (L - RESERVE)) - p
            if need > SLACK:
                buy = need
            elif need < -SLACK:
                sell = -need
        if p >= L:
            sell = max(sell, p - L + 1)
        elif p <= -L:
            buy = max(buy, -p - L + 1)
        sym = self.syms[k]
        out = []
        if buy:
            buy = min(buy, -depth.sell_orders[ba])
            out.append(Order(sym, ba, buy))
        elif sell:
            sell = min(sell, depth.buy_orders[bb])
            out.append(Order(sym, bb, -sell))
        if quotes:                                       # the quote on the side of a take would cross it: leave it out
            if not sell and p + buy < L:
                out.append(quotes[0])
            if not buy and p - sell > -L:
                out.append(quotes[1])
        return out

    def _jump(self, w, ps, bbs, bas, ds, quotes, result):
        """The tick before a jump: take the bots' stale quotes that way in everything the jump moves."""
        side, led, home, syms = self.side, self.led, self.home, self.syms
        for g in self.jgroups:
            if not side[g] and g not in led:             # no side of its own: come back here once the jump is done
                for k in self.members[g]:
                    home[k] = ps[k]
                led.add(g)
                self._aim(g, 2)
            elif side[g] == 3:                           # going flat: the jump's lots go back to flat with the rest
                self._aim(g, 3)
            for k in self.members[g]:
                if bas[k] <= bbs[k]:                     # a missing, one-sided or crossed book is left alone
                    continue
                depth = ds[k]
                room = self.lim[k] - 1 - w * ps[k]
                out = []
                if room > 0:
                    book = depth.sell_orders if w > 0 else depth.buy_orders
                    q = price = 0
                    for px in sorted(book, reverse=w < 0)[:JUMP_LEVELS]:
                        q += abs(book[px])
                        price = px
                        if q >= room:
                            break
                    if q:
                        out.append(Order(syms[k], price, w * min(q, room)))
                if room >= 0 and quotes[k]:              # the quote on the far side stays; the near one would be run over
                    out.append(quotes[k][0 if w > 0 else 1])
                result[syms[k]] = out

    # ---- players: score names on our resting quotes, follow the ones that lead
    def _role(self, name):
        if not name or (not SCORE_BOTS and name[0] == "B" and name[1:].isdigit()):
            role = (0,)                                  # an unlisted bot code: ignored
        else:
            role = (3, {}, name)                         # scored: one card per family, made at the first fill
        self.roles[name] = role
        return role

    def _heard(self, role, k, s, t, adds):
        pb = self.pb
        j = self.col[k]
        f, g = (2, 4 + self.crop[k]) if j < 0 else (1, 3) if j == 3 else (0, j)
        card = role[1].get(f)
        if card is None:                                 # episodes done, their sum and sum of squares, fills scored,
            e, s1, s2, n = SEEDS.get((role[2], f), (0, 0.0, 0.0, 0))
            card = role[1][f] = [e, s1, s2, n, 0.0, -10 ** 9, 0, False]   # this episode's sum, last fill, episodes today, followed
        if t - card[5] >= H[f]:                          # a new episode: close the last one
            if card[6]:
                card[0] += 1
                card[1] += card[4]
                card[2] += card[4] * card[4]
                card[4] = 0.0
            card[6] += 1
        card[5] = t
        self.due.setdefault(t - 1 + H[f], []).append((card, k, s, (pb[k] + self.pa[k]) / 2, (self.pa[k] - pb[k]) / 2))
        if card[7]:
            adds.append((self.pbase + g, s * NEW_W * FLIP))

    def _score(self, done, bbs, bas):
        for card, k, s, mid, half in done:
            if not bas[k] or not mid:
                continue
            card[4] += s * ((bbs[k] + bas[k]) / 2 - mid) / half
            card[3] += 1
            total, sq = card[1] + card[4], card[2] + card[4] * card[4]
            z, mean = (total / sqrt(sq) if sq > 0 else 0.0), total / card[3]
            if card[7]:
                card[7] = z >= Z_OFF and mean >= X_OFF
            elif card[0] + 1 >= EP_MIN and card[6] >= EP_TODAY and z >= Z_ON and mean >= X_ON:
                card[7] = self.live = True
