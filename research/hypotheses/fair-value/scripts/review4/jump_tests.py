"""Review 4 (section 20): targeted tests of harvest_listen_v1_jump.Trader, driving run() with constructed states.

usage: python3 jump_tests.py      HARVEST_ROUND3 (default /home/user/data/raw/round_3/round_3) holds datamodel.py;
                                  HARVEST_TRADER (default strategies/forward-test/harvest_listen_v1_jump.py);
                                  HARVEST_BASE (default strategies/forward-test/harvest_listen_v1.py).
A: limit rule, self-cross, size and kept quote on the firing tick at every position, both directions, 1-3 levels, each side state.
B: the return path in a small closed loop (my own matching: limit rule, takes against displayed levels, scripted arrivals).
C: the same loop with random jumps, B33, trusted bots and a player: invariants on side / led and against listen v1.
D: JUMP_BOT = None against listen v1, order for order, on random states.   E: odd input.
"""
import importlib.util, os, random, sys, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..", "..", "..")
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
s = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py"); dm = importlib.util.module_from_spec(s); s.loader.exec_module(dm); sys.modules["datamodel"] = dm


def load(path, name):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


J = load(os.environ.get("HARVEST_TRADER") or os.path.join(ROOT, "strategies", "forward-test", "harvest_listen_v1_jump.py"), "jump_t")
B0 = load(os.environ.get("HARVEST_BASE") or os.path.join(ROOT, "strategies", "forward-test", "harvest_listen_v1.py"), "base_t")
DAY = 30
CROPS = {"CARROT": (80, 30, 900), "POTATO": (100, 40, 550), "BROCCOLI": (40, 15, 2500)}
L, LIM, MID0 = {}, {}, {}
for c, (sl, fl, px) in CROPS.items():
    L[c] = dm.Listing(c, c, "SEASHELLS"); LIM[c] = sl; MID0[c] = px
    for e in range(DAY, DAY + 15, 3):
        sym = f"{c}_F{e}"; L[sym] = dm.Listing(sym, sym, "SEASHELLS", c, "future", None, e); LIM[sym] = fl; MID0[sym] = px + 20
L["VEGGIE_BASKET"] = dm.Listing("VEGGIE_BASKET", "VEGGIE_BASKET", "SEASHELLS"); LIM["VEGGIE_BASKET"] = 30; MID0["VEGGIE_BASKET"] = 6500
JP = ["BROCCOLI", "VEGGIE_BASKET"] + [f"BROCCOLI_F{e}" for e in range(DAY + 3, DAY + 15, 3)]      # what a firing may trade
EXP = f"BROCCOLI_F{DAY}"


def depth(bb, ba, bids, asks):
    d = dm.OrderDepth(); d.buy_orders = {bb - 2 * i: q for i, q in enumerate(bids)}; d.sell_orders = {ba + 2 * i: -q for i, q in enumerate(asks)}; return d


def state(t, depths, own, pos, listings=L):
    return dm.TradingState("", t * 100, listings, depths, own, {}, {k: v for k, v in pos.items() if v}, dm.Observation({"day": DAY}, {}))


def std_books(shift=0, half=3, bids=(8, 18, 20), asks=(8, 18, 20)):
    out = {}
    for sym in L:
        m = MID0[sym] + (shift if sym.startswith("BROCCOLI") or sym == "VEGGIE_BASKET" else 0)
        out[sym] = depth(m - half, m + half, bids, asks)
    return out


def b33(w, books, name="B33", sym="BROCCOLI", t=0):
    d = books[sym]; bb, ba = max(d.buy_orders), min(d.sell_orders)
    return dm.Trade(sym, ba - 1, 1, name, "SUBMISSION", t * 100) if w > 0 else dm.Trade(sym, bb + 1, 1, "SUBMISSION", name, t * 100)


def check(orders, sym, p, d, bad, tag):
    lim = LIM[sym]
    buys = sum(o.quantity for o in orders if o.quantity > 0); sells = -sum(o.quantity for o in orders if o.quantity < 0)
    bp = [o.price for o in orders if o.quantity > 0]; sp = [o.price for o in orders if o.quantity < 0]
    if p + buys > lim or p - sells < -lim: bad.append((tag, sym, p, "limit", orders))
    if bp and sp and max(bp) >= min(sp): bad.append((tag, sym, p, "selfcross", orders))
    if d is None or not d.buy_orders or not d.sell_orders:
        if orders: bad.append((tag, sym, p, "orders without a two-sided book", orders))
        return
    bb, ba = max(d.buy_orders), min(d.sell_orders)
    for o in orders:
        if o.quantity == 0: bad.append((tag, sym, p, "zero", orders))
        if o.quantity > 0 and o.price >= ba and o.quantity > -sum(v for q, v in d.sell_orders.items() if q <= o.price): bad.append((tag, sym, p, "oversize", orders))
        if o.quantity < 0 and o.price <= bb and -o.quantity > sum(v for q, v in d.buy_orders.items() if q >= o.price): bad.append((tag, sym, p, "oversize", orders))


def test_a(seeds=6):
    """The firing tick: every position, both directions, 1-3 levels, side 0 / +1 / -1 / 2, random sizes and spreads."""
    bad, n, fired, shapes = [], 0, 0, {}
    for seed in range(seeds):
        rnd = random.Random(seed)
        for i in range(81):
            for w in (1, -1):
                for nlev in (1, 2, 3):
                    for sd in (0, 1, -1, 2):
                        tr = J.Trader()
                        b0 = std_books()
                        tr.run(state(0, b0, {}, {}))
                        pos = {sym: -LIM[sym] + (i * (1 + seed) + 7 * seed) % (2 * LIM[sym] + 1) for sym in JP}
                        pos[EXP] = rnd.randint(-15, 15)
                        if sd:
                            for g in tr.jgroups:
                                if sd == 2:
                                    for k in tr.members[g]:
                                        tr.home[k] = max(-LIM[tr.syms[k]], min(LIM[tr.syms[k]], pos[tr.syms[k]] + rnd.randint(-6, 6)))
                                    tr.led.add(g)
                                tr._aim(g, sd)
                        b1 = {}
                        for sym in L:
                            half = rnd.choice((1, 1, 2, 3, 3, 4, 6)); m = MID0[sym] + rnd.randint(-3, 3)
                            b1[sym] = depth(m - half, m - half + rnd.choice((2, 3, 5, 6, 7, 12)), [rnd.choice((1, 2, 5, 8, 18, 40, 90)) for _ in range(nlev)], [rnd.choice((1, 2, 5, 8, 18, 40, 90)) for _ in range(nlev)])
                        own = {"BROCCOLI": [b33(w, b0)]}
                        before = (list(tr.side), set(tr.led))
                        res = tr.run(state(1, b1, own, pos))[0]
                        n += 1
                        d = b1["BROCCOLI"]; mv = w * ((max(d.buy_orders) + min(d.sell_orders)) / 2 - MID0["BROCCOLI"])
                        for sym in JP:
                            orders = res.get(sym, []); d = b1[sym]; p = pos[sym]
                            check(orders, sym, p, d, bad, (seed, i, w, nlev, sd))
                            if mv >= 8: continue
                            if w > 0 and any(o.quantity < 0 for o in orders): bad.append(((seed, i, w, nlev, sd), sym, p, "near-side order kept", orders))
                            if w < 0 and any(o.quantity > 0 for o in orders): bad.append(((seed, i, w, nlev, sd), sym, p, "near-side order kept", orders))
                            book = sorted(d.sell_orders) if w > 0 else sorted(d.buy_orders, reverse=True)
                            take = [o for o in orders if (o.price >= book[0] if w > 0 else o.price <= book[0])]
                            room = LIM[sym] - 1 - w * p
                            want = max(0, min(room, sum(abs((d.sell_orders if w > 0 else d.buy_orders)[x]) for x in book[:2])))
                            got = sum(abs(o.quantity) for o in take)
                            if got != want or len(take) > 1 or (take and w * (take[0].price - book[min(1, len(book) - 1)]) > 0):
                                bad.append(((seed, i, w, nlev, sd), sym, p, f"take {got} want {want}", orders))
                            shapes[(len(take), len(orders) - len(take))] = shapes.get((len(take), len(orders) - len(take)), 0) + 1
                        if mv < 8: fired += 1
                        if res.get(EXP) and any(abs(o.quantity) > 1 for o in res[EXP]) and abs(pos[EXP]) < 15: bad.append(("expiring future traded", res[EXP]))
    print(f"A: {n} firing-tick states, {fired} past the guard, violations {len(bad)}; (takes, quotes) per product: {dict(sorted(shapes.items()))}")
    for b in bad[:8]: print("   ", b)
    return bad


class Sim:
    """A small closed loop: static books that jump once, my own matching, scripted arrivals on our resting quotes."""
    def __init__(self, mod, pos0=None, jump_at=None, jump=25, arrivals=(), missing=(), overrides=None):
        for k, v in (overrides or {}).items(): setattr(mod, k, v)
        self.tr = mod.Trader(); self.pos = {s: 0 for s in L}; self.pos.update(pos0 or {})
        self.jump_at, self.jump, self.arr, self.missing = jump_at, jump, list(arrivals), set(missing)
        self.own, self.t, self.cash, self.refused, self.log, self.hooks = {}, 0, 0.0, 0, [], {}
    def books(self, t):
        if isinstance(self.jump_at, dict):
            b = std_books(sum(v for k, v in self.jump_at.items() if k <= t))
        else:
            b = std_books(self.jump if self.jump_at is not None and t >= self.jump_at else 0)
        return {s: d for s, d in b.items() if (s, t) not in self.missing}
    def step(self):
        t = self.t
        if t in self.hooks: self.hooks[t](self.tr)
        b = self.books(t)
        res = self.tr.run(state(t, b, self.own, self.pos))[0]
        own, bad = {}, []
        for sym, orders in res.items():
            if not orders: continue
            p = self.pos[sym]; check(orders, sym, p, b.get(sym), bad, t)
            buys = sum(o.quantity for o in orders if o.quantity > 0); sells = -sum(o.quantity for o in orders if o.quantity < 0)
            if p + buys > LIM[sym] or p - sells < -LIM[sym]: self.refused += 1; continue
            d = b.get(sym)
            if d is None: continue
            asks, bids = dict(d.sell_orders), dict(d.buy_orders)
            for o in orders:
                q = o.quantity
                if q > 0:
                    for px in sorted(asks):
                        if px > o.price or q <= 0: break
                        f = min(q, -asks[px]); asks[px] += f; q -= f
                        if f: own.setdefault(sym, []).append(dm.Trade(sym, px, f, "SUBMISSION", "BOOK", t * 100)); self.pos[sym] += f; self.cash -= f * px
                    for (ta, sa, name, side) in self.arr:
                        if ta == t and sa == sym and side < 0 and q > 0 and o.price < min(d.sell_orders):
                            own.setdefault(sym, []).append(dm.Trade(sym, o.price, 1, "SUBMISSION", name, t * 100)); self.pos[sym] += 1; q -= 1; self.cash -= o.price
                else:
                    q = -q
                    for px in sorted(bids, reverse=True):
                        if px < o.price or q <= 0: break
                        f = min(q, bids[px]); bids[px] -= f; q -= f
                        if f: own.setdefault(sym, []).append(dm.Trade(sym, px, f, "BOOK", "SUBMISSION", t * 100)); self.pos[sym] -= f; self.cash += f * px
                    for (ta, sa, name, side) in self.arr:
                        if ta == t and sa == sym and side > 0 and q > 0 and o.price > max(d.buy_orders):
                            own.setdefault(sym, []).append(dm.Trade(sym, o.price, 1, name, "SUBMISSION", t * 100)); self.pos[sym] -= 1; q -= 1; self.cash += o.price
        tr = self.tr
        self.log.append(dict(t=t, side=list(tr.side), led=set(tr.led), pos=dict(self.pos), home={tr.syms[k]: tr.home[k] for k in tr.idx}, bad=bad, res=res,
                             band={tr.syms[k]: (tr.lo[k], tr.hi[k]) for k in tr.idx},
                             names={x.buyer if x.seller == "SUBMISSION" else x.seller for v in own.values() for x in v}))
        self.value = self.cash + sum(q * (max(b[s_].buy_orders) + min(b[s_].sell_orders)) / 2 for s_, q in self.pos.items() if q and s_ in b)
        self.own, self.t = own, t + 1
        return bad
    def run(self, n):
        bad = []
        for _ in range(n): bad += self.step()
        return bad


def gname(tr):
    return {g: [tr.syms[k] for k in tr.members[g]] for g in tr.jgroups}


def test_b():
    bad = []
    # B1: no side anywhere; fire at tick 6 (fill at 5), jump shows at 7. Position back within SLACK of home, group released, band wide.
    for w in (1, -1):
        for frac in (0.0, 0.5, -0.5, 0.95, -0.95, 1.0, -1.0):
            p0 = {s: int(round(frac * (LIM[s] - 1))) if abs(frac) < 1 else int(frac) * LIM[s] for s in JP}
            S = Sim(J, pos0=p0, jump_at=7, jump=25 * w, arrivals=[(5, "BROCCOLI", "B33", w)])
            v = S.run(40); bad += [("B1", w, frac, x) for x in v]
            f = S.log[6]; home = {s: S.log[5]["pos"][s] for s in JP}       # the position seen on the firing tick
            took = {s: S.log[6]["pos"][s] - home[s] for s in JP}
            if not all(f["side"][g] == 2 and g in f["led"] for g in S.tr.jgroups): bad.append(("B1 not side 2 on firing", w, frac, f["side"], f["led"]))
            rel = next((x["t"] for x in S.log[7:] if not x["led"]), None)
            end = S.log[-1]
            drift = {s: end["pos"][s] - home[s] for s in JP}
            if rel is None or any(end["side"][g] for g in S.tr.jgroups) or S.refused: bad.append(("B1 stuck or refused", w, frac, end["side"], end["led"], S.refused))
            if any(abs(x) > 2 for s, x in drift.items() if abs(home[s]) < LIM[s]): bad.append(("B1 not home", w, frac, drift))
            early = [x["t"] for x in S.log[7:] if not x["led"] and any(abs(x["pos"][s] - home[s]) > 2 for s in JP if abs(home[s]) < LIM[s])]
            if early: bad.append(("B1 released before the position was back", w, frac, early[:3]))
            if any(end["band"][s] != (1 - LIM[s], LIM[s] - 1) for s in JP): bad.append(("B1 band not wide after release", w, frac))
            print(f"B1 w={w:+d} start {frac:+.2f}: took spot {took['BROCCOLI']:+d} basket {took['VEGGIE_BASKET']:+d} fut {took[JP[2]]:+d}; released at tick {rel}; left over spot {drift['BROCCOLI']:+d} basket {drift['VEGGIE_BASKET']:+d} fut {drift[JP[2]]:+d}; cash {S.cash:+.0f}")
    # B2: a trusted bot's fill during or after the return must set the side exactly as listen v1 would, and clear led.
    unheard = []
    for w in (1, -1):
        for tb in (6, 7, 8, 9, 12, 20):
            for bs in (1, -1):
                arr = [(5, "BROCCOLI", "B33", w), (tb, "BROCCOLI", "B45", bs), (tb, JP[2], "B47", bs)]
                S = Sim(J, jump_at=7, jump=25 * w, arrivals=arr); v = S.run(60); bad += [("B2", x) for x in v]
                R = Sim(B0, jump_at=7, jump=25 * w, arrivals=arr); R.run(60)
                hj, hr = S.log[tb]["names"] & {"B45", "B47"}, R.log[tb]["names"] & {"B45", "B47"}
                if hj != hr:
                    unheard.append((w, tb, bs, sorted(hr - hj)))
                x, y = S.log[tb + 1], R.log[tb + 1]
                want = [0, 0, bs if "B45" in hj else None, bs if "B45" in hj else None, 0, 0, bs if "B47" in hj else None]
                if any(v is not None and v != a for v, a in zip(want, x["side"])) or any(g in x["led"] for g, v in zip(range(7), want) if v):
                    bad.append(("B2 a heard bot fill did not set the side or clear led", w, tb, bs, x["side"], x["led"], y["side"]))
                end = S.log[-1]
                if end["led"] and any(end["side"][g] in (1, -1) and g in end["led"] for g in S.tr.jgroups): bad.append(("B2 led kept under a bot side", w, tb, bs, end["side"], end["led"]))
                if S.refused: bad.append(("B2 refused", w, tb, bs))
    print("B2 done: bot fills at 6 offsets x 2 directions x 2 jump directions; fills listen v1 hears and the jump arm does not (jump dir, tick, bot side, names):", unheard)
    # B3: live. (a) a followed player's tally takes over a jump-led group: home must stay the pre-jump position, and it must come back there.
    for w in (1, -1):
        for pw in (1, -1):
            S = Sim(J, pos0={s: 3 for s in JP}, jump_at=7, jump=25 * w, arrivals=[(5, "BROCCOLI", "B33", w)])
            def on(tr, pw=pw):
                tr.live = True
                for g in tr.jgroups: tr.X[tr.pbase + g] = 1.5 * pw
            def off(tr):
                for g in tr.jgroups: tr.X[tr.pbase + g] = 0.0
            S.hooks = {7: on, 60: off}
            v = S.run(140); bad += [("B3a", x) for x in v]
            mid, end = S.log[55], S.log[-1]
            if any(mid["side"][g] != pw or g not in mid["led"] for g in S.tr.jgroups): bad.append(("B3a player side not taken", w, pw, mid["side"], mid["led"]))
            h = S.log[5]["pos"]
            if any(mid["home"][s] != h[s] for s in JP): bad.append(("B3a home overwritten", w, pw, {s: mid["home"][s] for s in JP}))
            if any(abs(end["pos"][s] - h[s]) > 2 for s in JP) or end["led"] or any(end["side"][g] for g in S.tr.jgroups): bad.append(("B3a not back home", w, pw, {s: end["pos"][s] for s in JP}, end["side"], end["led"]))
            # (b) player-led first, then the jump: home stays the pre-player position
            S = Sim(J, pos0={s: 3 for s in JP}, jump_at=37, jump=25 * w, arrivals=[(35, "BROCCOLI", "B33", w)])
            def on2(tr, pw=pw):
                tr.live = True
                for g in tr.jgroups: tr.X[tr.pbase + g] = 1.5 * pw
            S.hooks = {2: on2, 80: off}
            v = S.run(170); bad += [("B3b", x) for x in v]
            mid, end = S.log[45], S.log[-1]
            if any(g not in S.log[34]["led"] or S.log[34]["side"][g] != pw for g in S.tr.jgroups): bad.append(("B3b player side not set up", S.log[34]["side"]))
            if any(mid["home"][s] != 3 for s in JP): bad.append(("B3b home overwritten", w, pw, {s: mid["home"][s] for s in JP}))
            if any(abs(end["pos"][s] - 3) > 2 for s in JP) or end["led"] or any(end["side"][g] for g in S.tr.jgroups): bad.append(("B3b not back home", w, pw, {s: end["pos"][s] for s in JP}, end["side"], end["led"]))
            # (c) live with no tally: same as B1
            S = Sim(J, pos0={s: 3 for s in JP}, jump_at=7, jump=25 * w, arrivals=[(5, "BROCCOLI", "B33", w)])
            S.hooks = {0: lambda tr: None, 1: lambda tr: setattr(tr, "live", True)}
            v = S.run(40); bad += [("B3c", x) for x in v]; end = S.log[-1]
            if any(abs(end["pos"][s] - S.log[5]["pos"][s]) > 2 for s in JP) or end["led"] or any(end["side"][g] for g in S.tr.jgroups): bad.append(("B3c not back home", w, pw, end["side"], end["led"]))
    print("B3 done: live, player tally before and after a firing")
    # B4: a future's book goes missing for the return: stuck in side 2 until it is back, and a bot's fill still takes charge.
    miss = [(JP[2], t) for t in range(7, 30)]
    S = Sim(J, jump_at=7, jump=25, arrivals=[(5, "BROCCOLI", "B33", 1)], missing=miss); v = S.run(45); bad += [("B4", x) for x in v]
    print("B4 missing future book 7-29: futures group side at 20:", S.log[20]["side"][6], "led", S.log[20]["led"], "-> at 44:", S.log[44]["side"][6], S.log[44]["led"], "pos", S.log[44]["pos"][JP[2]])
    if S.log[44]["led"] or S.log[44]["side"][6]: bad.append(("B4 stuck after the book returned",))
    S = Sim(J, jump_at=7, jump=25, arrivals=[(5, "BROCCOLI", "B33", 1), (12, JP[3], "B47", -1)], missing=[(JP[2], t) for t in range(7, 60)]); v = S.run(40); bad += [("B4b", x) for x in v]
    if S.log[20]["side"][6] != -1 or 6 in S.log[20]["led"]: bad.append(("B4b bot fill ignored while stuck", S.log[20]["side"], S.log[20]["led"]))
    # B5: the jump never comes: bought at the ask, handed back at the bid; and a second firing while the first is still returning.
    S = Sim(J, jump_at=None, arrivals=[(5, "BROCCOLI", "B33", 1)]); v = S.run(40); bad += [("B5", x) for x in v]
    R = Sim(B0, jump_at=None, arrivals=[(5, "BROCCOLI", "B33", 1)]); R.run(40)
    print(f"B5 no jump after a firing: value {S.value:+.0f} against listen v1 {R.value:+.0f}, led at end {S.log[-1]['led']}, spot left over {S.log[-1]['pos']['BROCCOLI'] - S.log[5]['pos']['BROCCOLI']:+d}")
    for w in (1, -1):
        S = Sim(J, jump_at=7, jump=25 * w, arrivals=[(5, "BROCCOLI", "B33", w)]); S.run(40); R = Sim(B0, jump_at=7, jump=25 * w, arrivals=[(5, "BROCCOLI", "B33", w)]); R.run(40)
        print(f"   a 25-point jump {w:+d} from flat: value {S.value:+.0f} against listen v1 {R.value:+.0f}")
    S = Sim(J, pos0={s: 5 for s in JP}, jump_at=7, jump=25, arrivals=[(5, "BROCCOLI", "B33", 1), (7, "BROCCOLI", "B33", 1)]); v = S.run(40); bad += [("B5b", x) for x in v]
    h = S.log[5]["pos"]; print("B5b second firing (up again) at tick 8 while returning: B33 heard at 7:", "B33" in S.log[7]["names"], "took at 8:", S.log[8]["pos"]["BROCCOLI"] - S.log[7]["pos"]["BROCCOLI"], "home", S.log[9]["home"]["BROCCOLI"], "seen at firing", h["BROCCOLI"])
    if any(S.log[9]["home"][s] != h[s] for s in JP): bad.append(("B5b home overwritten by a second firing during the return", {s: S.log[9]["home"][s] for s in JP}))
    if S.log[-1]["led"] or any(abs(S.log[-1]["pos"][s] - h[s]) > 2 for s in JP): bad.append(("B5b not home after two firings", {s: S.log[-1]["pos"][s] for s in JP}))
    print("B: violations", len(bad))
    for b in bad[:20]: print("   ", b)
    return bad


def test_c(seeds=6, ticks=3000):
    """Closed loop with random jumps and arrivals (B33 two ticks before each jump and at random, trusted bots, a player):
    side 2 only inside led, no refusal, CARROT and POTATO sides identical to listen v1's, everything released once it is quiet."""
    easy = {"EP_MIN": 1, "EP_TODAY": 1, "Z_ON": 0.1, "X_ON": 0.01, "Z_OFF": 0.0, "X_OFF": -9.0}
    for label, ov in (("bot day", {}), ("a player followed easily", easy)):
        bad, fires, lives = [], 0, 0
        for seed in range(seeds):
            rnd = random.Random(500 + seed)
            jumps = {t: rnd.choice((-1, 1)) * rnd.randint(13, 40) for t in sorted(rnd.sample(range(20, ticks - 400), 40))}
            arr = []
            for t, v in jumps.items():
                w = 1 if v > 0 else -1
                for dt in (2, 1):
                    if rnd.random() < 0.7: arr.append((t - dt, "BROCCOLI", "B33", w))
                    if rnd.random() < 0.5: arr.append((t - dt, "VEGGIE_BASKET", "B33", w))
            for t in range(ticks - 400):
                if rnd.random() < 0.04: arr.append((t, rnd.choice(["CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET"]), rnd.choice(["B45", "B16", "B04", "B29"]), rnd.choice((-1, 1))))
                if rnd.random() < 0.01: arr.append((t, rnd.choice([x for x in L if "_F" in x]), "B47", rnd.choice((-1, 1))))
                if rnd.random() < 0.03: arr.append((t, rnd.choice(list(L)), rnd.choice(["Zed", "Susie"]), rnd.choice((-1, 1))))
                if rnd.random() < 0.002: arr.append((t, "BROCCOLI", "B33", rnd.choice((-1, 1))))          # a B33 fill with no jump behind it
            keep = {k: (getattr(J, k), getattr(B0, k)) for k in ov}
            S = Sim(J, jump_at=jumps, arrivals=arr, overrides=ov); R = Sim(B0, jump_at=jumps, arrivals=arr, overrides=ov)
            for t in range(ticks):
                v = S.step(); R.step(); x, y = S.log[-1], R.log[-1]
                bad += [("C order", seed, z) for z in v]
                if any(x["side"][g] == 2 and g not in x["led"] for g in range(7)): bad.append(("C side 2 outside led", seed, t, x["side"], x["led"]))
                if not S.tr.live and any(x["side"][g] != 2 for g in x["led"]): bad.append(("C led without side 2 on a bot day", seed, t, x["side"], x["led"]))
                if [x["side"][g] for g in (0, 1, 4, 5)] != [y["side"][g] for g in (0, 1, 4, 5)]: bad.append(("C CARROT/POTATO side differs from listen v1", seed, t, x["side"], y["side"]))
                fires += any(abs(o.quantity) > 1 and (o.price >= min(S.books(t)["BROCCOLI"].sell_orders) + 2 or o.price <= max(S.books(t)["BROCCOLI"].buy_orders) - 2) for o in x["res"].get("BROCCOLI", []))
            end = S.log[-1]; lives += S.tr.live
            if end["led"] and not S.tr.live: bad.append(("C still led 400 quiet ticks after the last arrival", seed, end["side"], end["led"]))
            if S.refused: bad.append(("C refused", seed, S.refused))
            for k, (a_, b_) in keep.items(): setattr(J, k, a_); setattr(B0, k, b_)
        print(f"C {label}: {seeds} x {ticks} ticks, two-level spot takes {fires}, runs that went live {lives}, violations {len(bad)}")
        for b in bad[:6]: print("   ", b)


def test_d(seeds=4, ticks=2500):
    """JUMP_BOT = None against listen v1 on the same random open-loop states (B33 among the names); and with the rule on but no B33."""
    out = []
    for label, jb, names in (("JUMP_BOT=None, B33 present", None, ["B33", "B33", "B45", "B16", "B04", "B29", "B47", "Susie", "Thomas", "Attis", "Zed", "B07"]),
                             ("rule on, no B33 fill", "B33", ["B45", "B16", "B04", "B29", "B47", "Susie", "Thomas", "Attis", "Zed", "B07"])):
        diff = n = 0
        for seed in range(seeds):
            rnd = random.Random(1000 + seed); J.JUMP_BOT = jb
            for ov in ({}, {"SCORE_BOTS": True, "EP_MIN": 1, "EP_TODAY": 1, "Z_ON": 0.1, "X_ON": 0.01, "Z_OFF": 0.0, "X_OFF": -9.0}):
                keep = {k: (getattr(J, k), getattr(B0, k)) for k in ov}
                for k, v in ov.items(): setattr(J, k, v); setattr(B0, k, v)
                a, b = J.Trader(), B0.Trader(); pos = {s: 0 for s in L}; mids = dict(MID0); prev = {}
                for t in range(ticks):
                    depths = {}
                    for sym in L:
                        mids[sym] += rnd.choice((-2, -1, 0, 0, 1, 2)) + (rnd.choice((-25, 25)) if rnd.random() < 0.002 else 0)
                        if rnd.random() < 0.01: continue
                        half = rnd.choice((1, 2, 3, 3, 4, 6))
                        d = depth(mids[sym] - half, mids[sym] + half, [rnd.randint(1, 30) for _ in range(rnd.randint(1, 3))], [rnd.randint(1, 30) for _ in range(rnd.randint(1, 3))])
                        if rnd.random() < 0.01: d.buy_orders = {}
                        depths[sym] = d
                    own = {}
                    for sym, orders in prev.items():
                        for o in orders:
                            if rnd.random() < 0.2:
                                nm = rnd.choice(names)
                                own.setdefault(sym, []).append(dm.Trade(sym, o.price, 1, "SUBMISSION" if o.quantity > 0 else nm, nm if o.quantity > 0 else "SUBMISSION", (t - 1) * 100))
                    for sym in L:
                        r = rnd.random()
                        pos[sym] = rnd.randint(-LIM[sym], LIM[sym]) if r < 0.03 else max(-LIM[sym], min(LIM[sym], pos[sym] + rnd.choice((-1, 0, 0, 1))))
                    st = state(t, depths, own, pos)
                    ra, rb = a.run(st)[0], b.run(st)[0]
                    ka = {s_: [(o.price, o.quantity) for o in v] for s_, v in ra.items() if v}; kb = {s_: [(o.price, o.quantity) for o in v] for s_, v in rb.items() if v}
                    n += 1
                    if ka != kb: diff += 1
                    prev = rb
                for k, (x, y) in keep.items(): setattr(J, k, x); setattr(B0, k, y)
        print(f"D: {label}: {n} ticks, ticks with different orders {diff}"); out.append(diff)
    J.JUMP_BOT = "B33"
    return out


def test_e():
    """Odd input on and around a firing tick."""
    errs = []
    def go(label, f):
        try: f()
        except Exception: errs.append((label, traceback.format_exc().strip().splitlines()[-1]))
    def first_tick():
        J.Trader().run(state(0, std_books(), {"BROCCOLI": [b33(1, std_books())]}, {}))
    def missing(which):
        def f():
            for w in (1, -1):
                tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {})); b1 = std_books()
                for sym in which: b1.pop(sym, None)
                tr.run(state(1, b1, {"BROCCOLI": [b33(w, b0)]}, {})); tr.run(state(2, std_books(), {}, {}))
        return f
    def onesided(which, side):
        def f():
            for w in (1, -1):
                tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {})); b1 = std_books()
                for sym in which: setattr(b1[sym], side, {})
                res = tr.run(state(1, b1, {"BROCCOLI": [b33(w, b0)]}, {}))[0]
                for sym in which: assert not res.get(sym), (sym, res.get(sym))
        return f
    def prev_missing():
        tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {})); b1 = std_books(); b1.pop("BROCCOLI"); tr.run(state(1, b1, {}, {}))
        tr.run(state(2, std_books(), {"BROCCOLI": [b33(1, b0, t=1)]}, {}))
    def delisted(sym):
        def f():
            tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {}))
            L2 = {k: v for k, v in L.items() if k != sym}; b1 = {k: v for k, v in std_books().items() if k != sym}
            res = tr.run(state(1, b1, {"BROCCOLI": [b33(1, b0)]}, {}, listings=L2))[0]
            assert all(len(v) <= 2 and all(abs(o.quantity) == 1 for o in v) for v in res.values()), "fired across a re-plan"
            tr.run(state(2, b1, {"BROCCOLI": [b33(1, b0, t=1)]} if sym != "BROCCOLI" else {}, {}, listings=L2))
            tr.run(state(3, std_books(), {"BROCCOLI": [b33(1, b0, t=2)]}, {}))
        return f
    def both_ways():
        tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {}))
        res = tr.run(state(1, std_books(), {"BROCCOLI": [b33(1, b0), b33(-1, b0)]}, {}))[0]
        assert all(len(v) == 2 for v in res.values()), "fired on a net of zero"
    def elsewhere():
        tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {}))
        res = tr.run(state(1, std_books(), {"VEGGIE_BASKET": [b33(1, b0, sym="VEGGIE_BASKET")], JP[2]: [b33(1, b0, sym=JP[2])], EXP: [b33(1, b0, sym=EXP)]}, {}))[0]
        assert all(len(v) == 2 for v in res.values()), "fired on a B33 fill outside BROCCOLI spot"
    def a_take():
        tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {})); d = b0["BROCCOLI"]
        res = tr.run(state(1, std_books(), {"BROCCOLI": [dm.Trade("BROCCOLI", min(d.sell_orders), 3, "SUBMISSION", "B33", 0), dm.Trade("BROCCOLI", max(d.buy_orders), 3, "B33", "SUBMISSION", 0)]}, {}))[0]
        assert all(len(v) == 2 for v in res.values()), "fired on a fill at the bots' quote (a take of ours)"
    def shown():
        for w in (1, -1):
            tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {}))
            res = tr.run(state(1, std_books(8 * w), {"BROCCOLI": [b33(w, b0)]}, {}))[0]
            assert all(len(v) == 2 for v in res.values()), "fired though the mid had moved 8 its way"
            tr = J.Trader(); tr.run(state(0, b0, {}, {}))
            res = tr.run(state(1, std_books(7 * w), {"BROCCOLI": [b33(w, b0)]}, {}))[0]
            assert any(abs(o.quantity) > 1 for o in res["BROCCOLI"]), "did not fire at a move of 7"
            tr = J.Trader(); tr.run(state(0, b0, {}, {}))
            res = tr.run(state(1, std_books(-25 * w), {"BROCCOLI": [b33(w, b0)]}, {}))[0]
            assert any(abs(o.quantity) > 1 for o in res["BROCCOLI"]), "an 8+ move the other way should not block"
    def sign():
        tr = J.Trader(); b0 = std_books(); tr.run(state(0, b0, {}, {}))
        res = tr.run(state(1, std_books(), {"BROCCOLI": [b33(1, b0)]}, {}))[0]
        assert all(o.quantity > 0 for sym in JP for o in res[sym]) and sum(o.quantity for o in res["BROCCOLI"]) == 27, res["BROCCOLI"]
        tr = J.Trader(); tr.run(state(0, b0, {}, {}))
        res = tr.run(state(1, std_books(), {"BROCCOLI": [b33(-1, b0)]}, {}))[0]
        assert all(o.quantity < 0 for sym in JP for o in res[sym]), res["BROCCOLI"]
        assert len(res[EXP]) == 2 and len(res["CARROT"]) == 2
    go("B33 fill in own_trades on the first tick", first_tick)
    go("trigger book missing on the firing tick", missing(["BROCCOLI"]))
    go("future and basket books missing on the firing tick", missing([JP[2], "VEGGIE_BASKET"]))
    go("every book missing on the firing tick", missing(list(L)))
    go("one-sided (no bids) future, basket and spot", onesided([JP[2], "VEGGIE_BASKET"], "buy_orders"))
    go("one-sided (no asks) future, basket", onesided([JP[3], "VEGGIE_BASKET"], "sell_orders"))
    go("one-sided trigger book", onesided(["BROCCOLI"], "sell_orders"))
    go("trigger book missing on the fill's tick", prev_missing)
    for sym in ("BROCCOLI", "VEGGIE_BASKET", JP[2], "CARROT"):
        go(f"{sym} delisted on the firing tick", delisted(sym))
    go("B33 both ways in one tick", both_ways); go("B33 on the basket, a future, the expiring future", elsewhere)
    go("B33 as the other side of a take of ours", a_take); go("the guard at 7, 8 and against", shown); go("direction and products", sign)
    print("E: failures", len(errs))
    for e in errs: print("   ", e)
    return errs


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "ABCDE"
    if "A" in which: test_a()
    if "B" in which: test_b()
    if "C" in which: test_c()
    if "D" in which: test_d()
    if "E" in which: test_e()
