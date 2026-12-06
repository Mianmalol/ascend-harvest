"""Order parity and local CPU benchmark for options v1 against a faster rewrite, on archived Round 3 books.

    python3 research/execution/runtime/options_check.py parity data/raw/round_3 \
        strategies/forward-test/harvest_options_v1.py strategies/forward-test/harvest_options_v1_fast.py --days 27,33,36 --holes
    python3 research/execution/runtime/options_check.py bench data/raw/round_3 \
        strategies/forward-test/harvest_options_v1.py strategies/forward-test/harvest_options_v1_fast.py --days 36 --passes 3

Each tick both traders get the same books, the same 'day' observation and the same inventory. Inventory
follows a random process: in parity mode it changes often and sits at the limits; in bench mode it changes
at roughly the rate options v1 fills on the exchange (options ~0.5% of option-ticks, others ~5%).
Every tick is used, in order, because the traders keep memory between ticks. --holes sometimes drops a book or
empties one side, which sends the fast trader through its plain path. bench rebuilds each tick's books as new
objects, as the exchange does; NOGC=1 turns the garbage collector off and THRASH=N walks N objects between calls
to cool the CPU caches. Local timings are noisy; the exchange's own figure is the reference.
"""
import argparse
import csv
import random
import statistics
import sys
import time
import types
from collections import defaultdict
from pathlib import Path

SPOT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}


def listing(dm, product):
    if product in SPOT:
        return dm.Listing(product, product, "SEASHELLS")
    crop, contract, *strike = product.split("_")
    kind = {"F": "future", "C": "call", "P": "put"}[contract[0]]
    expiry = int(contract[1:]) if contract[1:] else 33
    return dm.Listing(product, product, "SEASHELLS", crop, kind, int(strike[0]) if strike else None, expiry)


def limit(product):
    if product in SPOT:
        return SPOT[product]
    if "_F" in product:
        return FUT[product.split("_")[0]]
    return 50


def load_states(dm, data, day):
    rows = defaultdict(list)
    with open(data / f"prices_round_3_day_{day}.csv") as f:
        reader = csv.reader(f, delimiter=";")
        next(reader)
        for r in reader:
            rows[int(r[1])].append(r)
    listings = {}
    states = []
    for ts in sorted(rows):
        depths = {}
        for r in rows[ts]:
            p = r[2]
            listings.setdefault(p, listing(dm, p))
            od = dm.OrderDepth()
            for i in range(3):
                bp, bv, ap, av = r[3 + 2 * i], r[4 + 2 * i], r[9 + 2 * i], r[10 + 2 * i]
                if bp:
                    od.buy_orders[int(float(bp))] = int(float(bv))
                if ap:
                    od.sell_orders[int(float(ap))] = -int(float(av))
            depths[p] = od
        states.append((ts, depths))
    return listings, states


def load_trader(path):
    module = types.ModuleType(Path(path).stem)
    exec(compile(Path(path).read_text(), str(path), "exec"), module.__dict__)
    return module.Trader()


def orders(result):
    return {k: [(o.symbol, o.price, o.quantity) for o in v] for k, v in result.items() if v}


def positions(rnd, syms, pos, opt_rate, other_rate, harsh):
    for s in syms:
        rate = opt_rate if ("_C" in s or "_P" in s) else other_rate
        if rnd.random() < rate:
            lim = limit(s)
            if harsh and rnd.random() < 0.4:
                pos[s] = rnd.choice([lim, -lim, lim - 1, -lim + 1, 0])
            else:
                pos[s] = max(-lim, min(lim, pos.get(s, 0) + rnd.choice([-1, 1]) * rnd.randint(1, 20)))
    return pos


def parity(dm, args):
    total = bad = 0
    for day in args.days:
        listings, states = load_states(dm, args.data, day)
        a, b = load_trader(args.a), load_trader(args.b)
        da = db = ""
        rnd = random.Random(day)
        pos = {}
        obs = dm.Observation({"day": day}, {})
        for ts, depths in states:
            positions(rnd, depths, pos, 0.05, 0.2, True)
            if args.holes and rnd.random() < 0.02:
                depths = fresh(dm, depths)
                victim = rnd.choice(list(depths))
                what = rnd.random()
                if what < 0.4:
                    del depths[victim]
                elif what < 0.7:
                    depths[victim].buy_orders = {}
                else:
                    depths[victim].sell_orders = {}
            ra, ca, da = a.run(dm.TradingState(da, ts, listings, depths, {}, {}, dict(pos), obs))
            rb, cb, db = b.run(dm.TradingState(db, ts, listings, depths, {}, {}, dict(pos), obs))
            total += 1
            oa, ob = orders(ra), orders(rb)
            if oa != ob or ca != cb:
                bad += 1
                if bad <= 3:
                    diff = {k: (oa.get(k), ob.get(k)) for k in set(oa) | set(ob) if oa.get(k) != ob.get(k)}
                    print("mismatch", day, ts, list(diff.items())[:3])
    print(f"ticks {total}  mismatched {bad}")
    return bad


def fresh(dm, depths):
    """Rebuild a tick's books as new objects, as the exchange does each tick (keeps memory effects realistic)."""
    out = {}
    for p, d in depths.items():
        od = dm.OrderDepth()
        od.buy_orders = dict(d.buy_orders)
        od.sell_orders = dict(d.sell_orders)
        out[p] = od
    return out


import os as _os
THRASH = [object() for _ in range(int(_os.environ.get("THRASH", "0")))]
THRASH_SUM = lambda xs: [id(x) for x in xs]


def bench(dm, args):
    import gc, os
    if os.environ.get("NOGC"):
        gc.disable()
    data = {d: load_states(dm, args.data, d) for d in args.days}
    for path in (args.a, args.b):
        means = []
        per_day = defaultdict(list)
        for _ in range(args.passes):
            times = []
            for day, (listings, states) in data.items():
                trader = load_trader(path)
                td = ""
                rnd = random.Random(day)
                pos = {}
                obs = dm.Observation({"day": day}, {})
                dt = []
                for ts, depths in states:
                    positions(rnd, depths, pos, 0.005, 0.05, False)
                    st = dm.TradingState(str(td), ts, dict(listings), fresh(dm, depths), {}, {}, dict(pos),
                                         dm.Observation({"day": day}, {}))
                    if THRASH:
                        THRASH_SUM(THRASH)
                    t0 = time.thread_time_ns()
                    _, _, td = trader.run(st)
                    dt.append(time.thread_time_ns() - t0)
                per_day[day].append(statistics.mean(dt) / 1000)
                times += dt
            means.append(statistics.mean(times) / 1000)
        days = "  ".join(f"d{d} {statistics.median(v):5.1f}" for d, v in per_day.items())
        print(f"{Path(path).name:28s} mean CPU per call {statistics.median(means):6.1f} us  min {min(means):6.1f}  ({days})  passes {[round(m, 1) for m in means]}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["parity", "bench"])
    p.add_argument("data", type=Path)
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--days", type=lambda s: [int(x) for x in s.split(",")], default=[33, 36])
    p.add_argument("--passes", type=int, default=3)
    p.add_argument("--holes", action="store_true", help="parity: sometimes drop a book or empty one side")
    args = p.parse_args()
    sys.path.insert(0, str(args.data))
    import datamodel as dm
    if args.mode == "parity":
        sys.exit(1 if parity(dm, args) else 0)
    bench(dm, args)


if __name__ == "__main__":
    main()
