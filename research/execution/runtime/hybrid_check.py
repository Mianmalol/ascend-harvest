"""Order parity and CPU benchmark for hybrid v2 against speed.py on archived Round 3 books.

    # unzip the private archive first, then:
    python3 research/execution/runtime/hybrid_check.py parity data/raw/round_3 \
        strategies/validated/speed.py strategies/forward-test/harvest_hybrid_v2.py --days 31,36 --curve-off
    python3 research/execution/runtime/hybrid_check.py bench data/raw/round_3 \
        strategies/validated/speed.py strategies/forward-test/harvest_hybrid_v2.py --days 31,36

parity: every tick of each day, each trader gets the same book and the same random inventory (often at a
limit) and carries its own memory. --curve-off loads the second trader with CURVE = False, which must emit
exactly speed.py's orders. bench: every 4th tick of each day, flat inventory, per-call thread CPU, several passes.
"""
import argparse
import csv
import importlib.util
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
    parts = product.split("_")
    if product in SPOT:
        return dm.Listing(product, product, "SEASHELLS")
    crop, contract, *strike = parts
    kind = {"F": "future", "C": "call", "P": "put"}[contract[0]]
    expiry = int(contract[1:]) if contract[1:] else 33
    return dm.Listing(product, product, "SEASHELLS", crop, kind, int(strike[0]) if strike else None, expiry)


def load_states(dm, data, day, every=1):
    rows = defaultdict(list)
    with open(data / f"prices_round_3_day_{day}.csv") as f:
        reader = csv.reader(f, delimiter=";")
        next(reader)
        for r in reader:
            rows[int(r[1])].append(r)
    obs = {}
    with open(data / f"observations_round_3_day_{day}.csv") as f:
        reader = csv.reader(f, delimiter=";")
        header = next(reader)
        for r in reader:
            values = {}
            for k, v in zip(header, r):
                try:
                    values[k] = float(v)
                except ValueError:
                    values[k] = v
            obs[int(r[1])] = values
    listings = {}
    states = []
    for ts in sorted(rows)[::every]:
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
        states.append((ts, depths, obs.get(ts, {})))
    return listings, states


def load_trader(path, curve_off=False):
    source = Path(path).read_text()
    if curve_off:
        source = source.replace("\nCURVE = True", "\nCURVE = False", 1)
    module = types.ModuleType(Path(path).stem)
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module.Trader()


def orders(result):
    return {k: [(o.symbol, o.price, o.quantity) for o in v] for k, v in result.items() if v}


def parity(dm, args):
    total = bad = 0
    for day in args.days:
        listings, states = load_states(dm, args.data, day)
        a, b = load_trader(args.a), load_trader(args.b, args.curve_off)
        da = db = ""
        rnd = random.Random(day)
        for ts, depths, ob in states:
            pos = {}
            for s in depths:
                if "_C" in s or "_P" in s:
                    continue
                lim = FUT[s.split("_")[0]] if "_F" in s else SPOT[s]
                pos[s] = rnd.choice([lim, -lim, 0, rnd.randint(-lim, lim), rnd.randint(-lim, lim)])
            ra, ca, da = a.run(dm.TradingState(da, ts, listings, depths, {}, {}, dict(pos), dm.Observation(ob, {})))
            rb, cb, db = b.run(dm.TradingState(db, ts, listings, depths, {}, {}, dict(pos), dm.Observation(ob, {})))
            total += 1
            if orders(ra) != orders(rb) or ca != cb:
                bad += 1
    print(f"ticks {total}  mismatched {bad}")
    return bad


def bench(dm, args):
    data = {d: load_states(dm, args.data, d, every=4) for d in args.days}
    for path in (args.a, args.b):
        means = []
        for _ in range(args.passes):
            times = []
            for listings, states in data.values():
                trader = load_trader(path)
                td = ""
                for ts, depths, ob in states:
                    st = dm.TradingState(td, ts, listings, depths, {}, {}, {}, dm.Observation(ob, {}))
                    t0 = time.thread_time_ns()
                    _, _, td = trader.run(st)
                    times.append(time.thread_time_ns() - t0)
            means.append(statistics.mean(times) / 1000)
        print(f"{Path(path).name:28s} mean CPU per call {statistics.median(means):6.1f} us  passes {[round(m, 1) for m in means]}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["parity", "bench"])
    p.add_argument("data", type=Path, help="directory with the round_3 CSVs and datamodel.py")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--days", type=lambda s: [int(x) for x in s.split(",")], default=[31, 36])
    p.add_argument("--passes", type=int, default=3)
    p.add_argument("--curve-off", action="store_true")
    args = p.parse_args()
    sys.path.insert(0, str(args.data))
    import datamodel as dm
    if args.mode == "parity":
        sys.exit(1 if parity(dm, args) else 0)
    bench(dm, args)


if __name__ == "__main__":
    main()
