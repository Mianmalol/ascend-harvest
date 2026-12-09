"""Review 9, item 1: the entry and the candidate side by side on the same states, with the rule written again as an oracle.

Not run by itself: a trader file for replay_named.run (see run_twin.py). Each tick both traders get the same state and
the candidate's orders go back to the replay, so the path is the candidate's. Apart from self.want the two hold the
same state, so on every tick the candidate's orders must be the entry's, except where the reviewer's own statement of
the rule says a take waits:
    a take is "wanted" when the entry's follow step returns a take while the position is strictly inside the limits;
    a run is consecutive ticks wanting a take in one direction; on a tick less than 5 after the run's first, with two
    levels on both sides and cost (best quote against the mean of the best two bids and the best two asks) above the
    group's CUT, the candidate sends the two one-lot quotes instead (nothing when the entry has no quotes there).
Jump ticks must be equal. Also checked on the candidate's final orders, against the position it was shown: the
exchange's limit rule, and that no bid of ours is at or above an ask of ours.
FUZZ > 0 (set through --set) perturbs what both traders see: levels dropped, one-sided, missing and crossed books,
and stretches of made-up positions including the limits, so that the edges of the rule are exercised.
"""
import importlib.util
import os
import random
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test")
FUZZ = 0
WAIT = 5


def load(name):
    spec = importlib.util.spec_from_file_location("twin_" + name, os.path.join(FT, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ENTRY, CAND = load("harvest_listen_v1_jump"), load("harvest_listen_v1_patient")


def key(orders):
    return tuple((o.symbol, o.price, o.quantity) for o in orders or ())


def spy(tr, store):
    orig = tr._act

    def _act(k, p, bb, ba, depth, quotes):
        out = orig(k, p, bb, ba, depth, quotes)
        store[k] = (p, bb, ba, depth, quotes, out)
        return out
    tr._act = _act
    orig_jump = tr._jump

    def _jump(*a):
        store["jump"] = True
        return orig_jump(*a)
    tr._jump = _jump


class Trader:
    def __init__(self):
        self.E, self.C = ENTRY.Trader(), CAND.Trader()
        self.ea, self.ca = {}, {}
        spy(self.E, self.ea)
        spy(self.C, self.ca)
        self.rng = random.Random(FUZZ)
        self.fake = {}                                   # symbol -> [ticks left, position shown]
        self.runs = {}                                   # k -> (last tick wanted, first tick of the run, direction)
        self.streak = {}                                 # k -> [consecutive skipped ticks, lots the entry wanted at the first, position then, side]
        self.stat = Counter()
        self.waits, self.ends, self.bad = Counter(), Counter(), []
        self.skips = []                                  # (tick, symbol, group, side, direction, ticks into the run)

    # the replay's probes read these through the candidate
    def __getattr__(self, name):
        return getattr(self.__dict__["C"], name)

    def perturb(self, state):
        r, od, pos = self.rng, dict(state.order_depths), dict(state.position)
        syms = [s for s in od if "_C" not in s and "_P" not in s]
        for s in syms:
            x = r.random()
            if x < 0.10:
                d, new = od[s], type(od[s])()
                b, a = dict(d.buy_orders), dict(d.sell_orders)
                if x < 0.03 and len(b) > 1:
                    b = {max(b): b[max(b)]}
                elif x < 0.06 and len(a) > 1:
                    a = {min(a): a[min(a)]}
                elif x < 0.07 and len(b) > 1 and len(a) > 1:
                    b, a = {max(b): b[max(b)]}, {min(a): a[min(a)]}
                elif x < 0.08:
                    b = {}
                elif x < 0.085:
                    a = {}
                elif x < 0.09 and a and b:
                    b[min(a) + 1] = 3                    # a crossed book
                elif x < 0.095:
                    del od[s]
                    continue
                new.buy_orders, new.sell_orders = b, a
                od[s] = new
        if r.random() < 0.02:
            s = r.choice(syms)
            L = self.C.lim[self.C.ix[s]] if getattr(self.C, "count", -1) > 0 and s in self.C.ix else 15
            self.fake[s] = [r.randint(1, 14), r.choice((-L, L, L - 1, 1 - L, 0, r.randint(-L, L), r.randint(-L, L)))]
        for s in list(self.fake):
            left, p = self.fake[s]
            if r.random() < 0.15:
                p = -p if r.random() < 0.5 else p + r.choice((-1, 1, -3, 3))
            pos[s] = p
            self.fake[s] = [left - 1, p]
            if left <= 1:
                del self.fake[s]
        return type(state)(state.traderData, state.timestamp, state.listings, od, state.own_trades, state.market_trades, pos, state.observations)

    def run(self, state):
        if FUZZ:
            state = self.perturb(state)
        t = state.timestamp // 100
        ea, ca, st = self.ea, self.ca, self.stat
        ea.clear(); ca.clear()
        re, rc = self.E.run(state)[0], self.C.run(state)[0]
        C = self.C
        if (ea.get("jump") or False) != (ca.get("jump") or False):
            self.bad.append((t, "jump fired in one arm only"))
        for k, sym in enumerate(C.syms):
            e, c = ea.get(k), ca.get(k)
            if (e is None) != (c is None):
                self.bad.append((t, sym, "follow step called in one arm only"))
                continue
            L, g = C.lim[k], C.grp[k]
            p = state.position.get(sym, 0)
            final = rc.get(sym) or []
            buys = sum(o.quantity for o in final if o.quantity > 0)
            sells = -sum(o.quantity for o in final if o.quantity < 0)
            # the limit rule is the trader's to keep only from a position inside the limits (a made-up one can be outside)
            if -L <= p <= L and (p + buys > L or p - sells < -L):
                self.bad.append((t, sym, "limit rule", p, key(final)))
            bp, ap = [o.price for o in final if o.quantity > 0], [o.price for o in final if o.quantity < 0]
            if bp and ap and max(bp) >= min(ap):
                self.bad.append((t, sym, "own orders cross", key(final)))
            want = None
            if e is None:
                expect = key(re.get(sym))
            else:
                p_, bb, ba, depth, quotes, out = e
                take = out[0] if out and ((out[0].quantity > 0 and out[0].price == ba) or (out[0].quantity < 0 and out[0].price == bb)) else None
                expect_act = key(out)
                if take is not None:
                    st["take ticks, entry"] += 1
                    if not -L < p_ < L:
                        st["handed back at the limit"] += 1
                if take is not None and -L < p_ < L:
                    d = 1 if take.quantity > 0 else -1
                    last, first, was = self.runs.get(k, (-9, 0, 0))
                    if last != t - 1 or was != d:
                        first = t
                    want = (t, first, d)
                    nb, na = len(depth.buy_orders), len(depth.sell_orders)
                    if nb > 1 and na > 1:
                        b2, a2 = sorted(depth.buy_orders)[-2], sorted(depth.sell_orders)[1]
                        fv = (bb + ba + b2 + a2) / 4
                        cost = ba - fv if d > 0 else fv - bb
                        if nb > 2 or na > 2:
                            st["wanted with a third level shown"] += 1
                        if t - first < WAIT and cost > CAND.CUT[g]:
                            expect_act = key(quotes)
                            st["skip ticks"] += 1
                            self.skips.append((t, sym, g, C.side[g] if g < 7 else 0, d, t - first))
                            s = self.streak.setdefault(k, [0, abs(take.quantity), p_, C.side[g]])
                            s[0] += 1
                    else:
                        st["wanted with one level on a side (no wait)"] += 1
                    st["wanted ticks"] += 1
                if key(c[5]) != expect_act:
                    self.bad.append((t, sym, "follow step differs from the oracle", p_, bb, ba, key(out), key(c[5]), expect_act))
                if key(c[5]) != key(out) and ea.get("jump") and re.get(sym) is not out:
                    st["skip overridden by a jump order"] += 1
                # the final orders: the follow step's unless the jump rule replaced them, which it must do alike in both
                expect = key(re.get(sym)) if re.get(sym) is not out else expect_act
                if rc.get(sym) is not c[5] and re.get(sym) is out or rc.get(sym) is c[5] and re.get(sym) is not out:
                    self.bad.append((t, sym, "jump replaced the orders in one arm only"))
            if key(rc.get(sym)) != expect:
                self.bad.append((t, sym, "final orders differ from the oracle", key(re.get(sym)), key(rc.get(sym)), expect))
            # how a stretch of skipped ticks ends
            s = self.streak.get(k)
            if s is not None and not (e is not None and key(c[5]) != key(e[5])):
                took = e is not None and want is not None
                self.waits[s[0]] += 1
                why = "take" if took else "jump order" if ea.get("jump") and re.get(sym) is not (e[5] if e else None) else \
                    "back inside the band" if e is None else "no take wanted"
                self.ends[why] += 1
                if not took:
                    st["lots wanted when a wait was dropped"] += s[1]
                del self.streak[k]
            if want is None:
                self.runs.pop(k, None)
            else:
                self.runs[k] = want
        return rc, 0, ""
