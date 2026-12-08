"""Open-loop fuzz of harvest_listen_v1.Trader: random positions, books, fills and names; check the exchange's rules on every tick.

HARVEST_TRADER names another trader file (section 20: the jump variant). FUZZ_NAMES adds counterparty names, comma
separated. FUZZ_SWEEP=1 allows an order to go past the best price, and still requires it to fit the size shown up to its price.
"""
import importlib.util, random, sys, traceback
import os
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
s = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py"); dm = importlib.util.module_from_spec(s); s.loader.exec_module(dm); sys.modules["datamodel"] = dm
s = importlib.util.spec_from_file_location("tut", os.environ.get("HARVEST_TRADER") or os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."), "strategies", "forward-test", "harvest_listen_v1.py")); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)

CROPS = {"CARROT": (80, 30, 900), "POTATO": (100, 40, 550), "BROCCOLI": (40, 15, 2500)}
def listings_for(day, drop=()):
    L, lim = {}, {}
    for c, (sl, fl, px) in CROPS.items():
        L[c] = dm.Listing(c, c, "SEASHELLS"); lim[c] = sl
        for e in range(day, day + 15, 3):
            sym = f"{c}_F{e}"
            L[sym] = dm.Listing(sym, sym, "SEASHELLS", c, "future", None, e); lim[sym] = fl
        for k in (700, 800):
            sym = f"{c}_C_{k}"; L[sym] = dm.Listing(sym, sym, "SEASHELLS", c, "call", float(k), day + 5); lim[sym] = 50
    L["VEGGIE_BASKET"] = dm.Listing("VEGGIE_BASKET", "VEGGIE_BASKET", "SEASHELLS"); lim["VEGGIE_BASKET"] = 30
    for d in drop: L.pop(d, None)
    return L, lim

NAMES = ["B45", "B16", "B04", "B29", "B47", "B07", "B66", None, "", "Susie", "Thomas", "Attis", "Zed", "SUBMISSION", "B", "Bx1", "b45"]
NAMES += [x for x in os.environ.get("FUZZ_NAMES", "").split(",") if x]
SWEEP = os.environ.get("FUZZ_SWEEP") == "1"

def fuzz(seed, ticks=6000, overrides=None, p_weird=0.08):
    rnd = random.Random(seed)
    for k, v in (overrides or {}).items(): setattr(T, k, v)
    tr = T.Trader()
    day = 30; L, lim = listings_for(day)
    mids = {s: (CROPS[s.split("_")[0]][2] if s != "VEGGIE_BASKET" else 6500) for s in L}
    pos = {s: 0 for s in L}
    stats = dict(ticks=0, errors=0, limit=0, selfcross=0, zero=0, through=0, oversize=0, orders=0, takes=0, replans=0, wrongside=0)
    prev_orders, prev_book, ts = {}, {}, 0
    first_err = None
    for i in range(ticks):
        if rnd.random() < 0.0005:                       # new day, same instance
            ts = 0; day += 1; L, lim = listings_for(day); pos = {s: 0 for s in L}; stats["replans"] += 1
        elif rnd.random() < 0.0005:                     # a symbol disappears / reappears mid-day
            L, lim = listings_for(day, drop=(rnd.choice(list(L)),)) if rnd.random() < 0.5 else listings_for(day); stats["replans"] += 1
        depths, book = {}, {}
        for sym in L:
            mids[sym] = mids.get(sym, CROPS[sym.split('_')[0]][2] if sym != 'VEGGIE_BASKET' else 6500) + rnd.choice((-2, -1, 0, 0, 0, 1, 2))
            r = rnd.random()
            if r < p_weird * 0.2: continue               # missing book
            d = dm.OrderDepth()
            sp = rnd.choice((1, 2, 3, 4, 5, 6, 8, 12)) if rnd.random() < 0.5 else rnd.choice((5, 6, 7))
            bb = mids[sym] - sp // 2; ba = bb + sp
            if r < p_weird * 0.3: ba = bb                # locked
            elif r < p_weird * 0.4: ba = bb - 1          # crossed
            lv = [(bb - j * rnd.randint(1, 3), rnd.randint(1, 40)) for j in range(rnd.randint(1, 3))]
            la = [(ba + j * rnd.randint(1, 3), rnd.randint(1, 40)) for j in range(rnd.randint(1, 3))]
            rnd.shuffle(lv); rnd.shuffle(la)
            d.buy_orders = {p: v for p, v in lv}; d.sell_orders = {p: -v for p, v in la}
            if r < p_weird * 0.6: d.buy_orders = {}
            elif r < p_weird * 0.8: d.sell_orders = {}
            depths[sym] = d
            if d.buy_orders and d.sell_orders: book[sym] = (max(d.buy_orders), min(d.sell_orders))
        # fills of the previous tick: on our previous quotes mostly, sometimes anything
        own = {sym: [] for sym in L}
        for sym, orders in prev_orders.items():
            if sym not in L: continue
            for o in orders:
                if rnd.random() < 0.25:
                    name = rnd.choice(NAMES)
                    q = rnd.randint(1, abs(o.quantity)) if o.quantity else 1
                    own[sym].append(dm.Trade(sym, o.price, q, "SUBMISSION" if o.quantity > 0 else name, name if o.quantity > 0 else "SUBMISSION", ts - 100))
        # positions: adversarial, anywhere within the limit, biased to the edges and to small moves
        for sym in L:
            r = rnd.random(); l = lim[sym]; pos.setdefault(sym, 0)
            if r < 0.02: pos[sym] = rnd.choice((-l, l, 1 - l, l - 1, l - 2, 2 - l, l - 4, 4 - l, l - 5, 5 - l, 0, 3, -3))
            elif r < 0.04: pos[sym] = rnd.randint(-l, l)
            else: pos[sym] = max(-l, min(l, pos[sym] + rnd.choice((-1, 0, 0, 0, 1))))
        position = {s_: p for s_, p in pos.items() if p}
        state = dm.TradingState("", ts, L, depths, own, {}, position, dm.Observation({"day": day}, {}))
        try:
            res = tr.run(state)[0]
        except Exception:
            stats["errors"] += 1
            if first_err is None: first_err = (ts, traceback.format_exc())
            res = {}
        stats["ticks"] += 1
        for sym, orders in res.items():
            if not orders: continue
            stats["orders"] += len(orders)
            p, l = pos.get(sym, 0), lim[sym]
            buys = sum(o.quantity for o in orders if o.quantity > 0); sells = -sum(o.quantity for o in orders if o.quantity < 0)
            bp = [o.price for o in orders if o.quantity > 0]; sp_ = [o.price for o in orders if o.quantity < 0]
            bad = []
            if p + buys > l or p - sells < -l: stats["limit"] += 1; bad.append("limit")
            if bp and sp_ and max(bp) >= min(sp_): stats["selfcross"] += 1; bad.append("selfcross")
            if any(o.quantity == 0 or o.symbol != sym or not isinstance(o.price, int) or not isinstance(o.quantity, int) for o in orders): stats["zero"] += 1; bad.append("zero/symbol/type")
            if sym in book:
                bb, ba = book[sym]; d = depths[sym]
                for o in orders:
                    if o.quantity > 0 and o.price >= ba:
                        stats["takes"] += 1
                        if o.price > ba and not SWEEP: stats["through"] += 1; bad.append("through")
                        elif o.quantity > -sum(v for q_, v in d.sell_orders.items() if q_ <= o.price): stats["oversize"] += 1; bad.append("oversize")
                        elif o.price > ba: stats["sweeps"] = stats.get("sweeps", 0) + 1
                    if o.quantity < 0 and o.price <= bb:
                        stats["takes"] += 1
                        if o.price < bb and not SWEEP: stats["through"] += 1; bad.append("through")
                        elif -o.quantity > sum(v for q_, v in d.buy_orders.items() if q_ >= o.price): stats["oversize"] += 1; bad.append("oversize")
                        elif o.price < bb: stats["sweeps"] = stats.get("sweeps", 0) + 1
            else:
                stats["wrongside"] += 1; bad.append("orders with no two-sided book")
            if bad and stats.get("shown", 0) < 5:
                stats["shown"] = stats.get("shown", 0) + 1
                print("  VIOLATION", seed, ts, sym, "pos", p, "lim", l, bad, orders, book.get(sym))
        prev_orders, prev_book = res, book
        ts += 100
    return stats, first_err

if __name__ == "__main__":
    tot = {}
    cfgs = [("default", {}), ("score bots", {"SCORE_BOTS": True}), ("cold", {"SCORE_BOTS": True, "VOICES": {}, "FUT_VOICES": {}, "SEEDS": {}}),
            ("easy follow", {"SCORE_BOTS": True, "EP_MIN": 1, "EP_TODAY": 1, "Z_ON": 0.1, "X_ON": 0.01, "Z_OFF": 0.0, "X_OFF": -9.0}),
            ("front", {"FRONT": 0.5}), ("flip", {"FLIP": -1}), ("every1", {"EVERY": 1})]
    base = {k: getattr(T, k) for k in ("SCORE_BOTS", "VOICES", "FUT_VOICES", "SEEDS", "EP_MIN", "EP_TODAY", "Z_ON", "X_ON", "Z_OFF", "X_OFF", "FRONT", "FLIP", "EVERY")}
    for name, ov in cfgs:
        agg = {}
        for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 6):
            for k, v in base.items(): setattr(T, k, v)
            st, err = fuzz(seed, overrides=ov)
            for k, v in st.items(): agg[k] = agg.get(k, 0) + v
            if err: print("  first error", name, seed, err[0], err[1].strip().splitlines()[-3:])
        print(name, agg, flush=True)
