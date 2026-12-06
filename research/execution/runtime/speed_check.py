"""Compare the two frozen traders, then benchmark the same sampled input pairs."""
import argparse
import csv
import hashlib
import importlib.util
import io
import itertools
import json
import math
import os
from collections import defaultdict
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
import random
import statistics
import sys
import time
import types
from zipfile import ZipFile


VALIDATED = Path(__file__).resolve().parents[3] / "strategies/validated"
MODEL_HASH = "a28dcea80a293b053a15fa5cca936714c0e8bbe9ccb0fc92273908dcb194c5bb"
SOURCE_HASHES = {
    "center": "6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25",
    "speed": "24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d",
}
SPOT_LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
FUTURE_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}


def load_model(market):
    code = market.read("round_3/datamodel.py")
    if hashlib.sha256(code).hexdigest() != MODEL_HASH:
        raise ValueError("Unexpected datamodel.py in archive")
    model = types.ModuleType("datamodel")
    sys.modules["datamodel"] = model
    exec(compile(code, "round_3/datamodel.py", "exec"), model.__dict__)
    return model


def trader(name, path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_HASHES[name]:
        raise ValueError(f"Unexpected {name} trader source")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Trader()


def listing(model, product):
    if product in SPOT_LIMITS:
        return model.Listing(product, product, "SEASHELLS")
    crop, contract, *strike = product.split("_")
    kind = {"F": "future", "C": "call", "P": "put"}[contract[0]]
    expiry = int(contract[1:]) if contract[1:] else None
    return model.Listing(product, product, "SEASHELLS", crop, kind,
                         int(strike[0]) if strike else None, expiry)


def limit(product):
    return SPOT_LIMITS[product] if product in SPOT_LIMITS else FUTURE_LIMITS[product.split("_")[0]]


def load_fills(archive, model, day):
    path = f"center/day_{day}.csv"
    fills = defaultdict(lambda: defaultdict(list))
    if path not in archive.namelist():
        return fills, "flat"
    with archive.open(path) as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw), delimiter=";"):
            symbol = row["product"]
            ts, qty, price = (int(row[k]) for k in ("timestamp", "quantity", "price"))
            buyer, seller = "SUBMISSION", row["counterparty"]
            if qty < 0:
                buyer, seller = seller, buyer
            fills[ts][symbol].append(model.Trade(symbol, price, abs(qty), buyer, seller, ts))
    return fills, "center fills"


def depth_from_row(model, row):
    depth = model.OrderDepth()
    for i in (3, 5, 7):
        if row[i]:
            depth.buy_orders[int(row[i])] = int(row[i + 1])
    for i in (9, 11, 13):
        if row[i]:
            depth.sell_orders[int(row[i])] = -abs(int(row[i + 1]))
    return depth


def archive_states(market, model, day, fills):
    position = {}
    listings = {}
    path = f"round_3/prices_round_3_day_{day}.csv"
    obs_path = f"round_3/observations_round_3_day_{day}.csv"
    with market.open(path) as prices, market.open(obs_path) as obs:
        rows = csv.reader(io.TextIOWrapper(prices), delimiter=";")
        obs_rows = csv.reader(io.TextIOWrapper(obs), delimiter=";")
        next(rows)
        obs_header = next(obs_rows)
        temp_index = obs_header.index("temperature")
        for index, (ts, tick) in enumerate(itertools.groupby(rows, key=lambda row: row[1])):
            ts = int(ts)
            obs_row = next(obs_rows)
            assert int(obs_row[0]) == day and int(obs_row[1]) == ts == 100 * index
            depths = {}
            for row in tick:
                product = row[2]
                if product not in listings:
                    listings[product] = listing(model, product)
                depths[product] = depth_from_row(model, row)
            own = fills.get(ts - 100, {})
            for product, trades in own.items():
                for trade in trades:
                    qty = trade.quantity if trade.buyer == "SUBMISSION" else -trade.quantity
                    position[product] = position.get(product, 0) + qty
                assert abs(position[product]) <= limit(product)
            observations = model.Observation({"day": day, "temperature": float(obs_row[temp_index])}, {})
            yield model.TradingState("", ts, listings, depths, own, {}, position.copy(), observations)
        assert index == 9999 and next(obs_rows, None) is None


def ordered(result):
    return [(symbol, [(o.symbol, o.price, o.quantity) for o in orders])
            for symbol, orders in result.items()]


def compare(state, traders, memories):
    outputs = []
    for impl, memory in zip(traders, memories):
        state.traderData = memory
        outputs.append(impl.run(state))
    (first, conv1, mem1), (second, conv2, mem2) = outputs
    if (ordered(first) != ordered(second) or conv1 != conv2 or
            json.loads(mem1)["fair"] != json.loads(mem2)["fair"]):
        raise AssertionError(f"Mismatch at {state.observations.plainValueObservations}, {state.timestamp}")
    return (mem1, mem2), (len(first), sum(map(len, first.values())))


def synthetic(model, traders):
    symbols = list(SPOT_LIMITS) + ["CARROT_F36", "POTATO_F37", "BROCCOLI_F38",
                                   "CARROT_C_1100", "BROCCOLI_P53_2500"]
    listings = {s: listing(model, s) for s in symbols}
    cases = [
        ([], []), ([(99, 2)], []), ([], [(105, -1)]),
        ([(98, 3), (101, 2), (99, 7)], [(108, -7), (105, -2), (109, -2)]),
        ([(102, 2)], [(104, -1)]), ([(104, 2)], [(104, -1)]),
        ([(106, 2)], [(104, -1)]), ([(997, 1)], [(1002, -1)]),
        ([(8, 2)], [(12, -1)]), ([(-4, 2)], [(1, -1)]),
    ]
    ticks = 0
    # Reset to empty and also check a handoff from legacy counterparty-filled memory.
    for seed in ("", json.dumps({"fair": {"CARROT": 100.5}, "counterparties": {"B01": {"bought": 4, "sold": 2}}})):
        memories = (seed, seed)
        for idx, (bids, asks) in enumerate(cases):
            for pos_code in range(7):
                depths, pos = {}, {}
                for s in (symbols[::-1] if idx % 2 else symbols):
                    depths[s] = model.OrderDepth()
                    depths[s].buy_orders.update(bids)
                    depths[s].sell_orders.update(asks)
                    lim = 50 if listings[s].kind in ("put", "call") else limit(s)
                    pos[s] = (0, lim, -lim, lim - 1, 1 - lim, 1, -1)[pos_code]
                own = {"CARROT": [model.Trade("CARROT", 99, 1, "SUBMISSION", "B21"),
                                  model.Trade("CARROT", 99, 2, "B21", "SUBMISSION")]}
                state = model.TradingState("", ticks * 100, listings, depths, own, {},
                                           pos, model.Observation({"day": 29}, {}))
                memories, _ = compare(state, traders, memories)
                ticks += 1
    return ticks


def compare_day(market, fills_zip, model, day, traders, samples, audit_fills=False):
    fills, source = load_fills(fills_zip, model, day)
    memories = ("", "")
    counts = dict(ticks=0, book_rows=0, result_keys=0, orders=0, own_fill_rows=0,
                  ticks_with_inventory=0, ticks_at_any_limit=0, sampled_for_cpu=0)
    for state in archive_states(market, model, day, fills):
        counts["ticks"] += 1
        counts["book_rows"] += len(state.order_depths)
        counts["own_fill_rows"] += sum(map(len, state.own_trades.values()))
        counts["ticks_with_inventory"] += int(any(state.position.values()))
        counts["ticks_at_any_limit"] += int(any(abs(q) == limit(p) for p, q in state.position.items()))
        if samples is not None and source == "center fills" and (state.timestamp // 100 - day) % 40 == 0:
            samples.append((state, memories))
            counts["sampled_for_cpu"] += 1
        memories, (keys, orders) = compare(state, traders, memories)
        counts["result_keys"] += keys
        counts["orders"] += orders
    if audit_fills:
        counts["close_fill_rows"] = sum(map(len, fills.get(999900, {}).values()))
        counts["export_fill_rows"] = sum(sum(map(len, trades.values())) for trades in fills.values())
        if counts["own_fill_rows"] + counts["close_fill_rows"] != counts["export_fill_rows"]:
            raise ValueError(f"Unreconciled incumbent fills on day {day}")
    return dict(day=day, inventory_path=source, **counts)


def benchmark(traders, samples, repeats):
    # Construct state and select the arm's own pre-tick memory outside the CPU interval.
    # Drop each return value after the stop clock to avoid charging one arm for the other's objects.
    def run_pair(sample, first):
        state, memories = sample
        times = [None, None]
        for arm in (first, 1 - first):
            state.traderData = memories[arm]
            start = time.thread_time_ns()
            result = traders[arm].run(state)
            times[arm] = time.thread_time_ns() - start
            del result
        return times

    for i, sample in enumerate(samples[:100]):
        run_pair(sample, i % 2)
    rows = []
    for rep in range(repeats):
        sequence = list(samples)
        random.Random(206 + rep).shuffle(sequence)
        measures = [[], []]
        for i, sample in enumerate(sequence):
            pair = run_pair(sample, (i + rep) % 2)
            for arm, duration in enumerate(pair):
                measures[arm].append(duration)
        for name, times in zip(SOURCE_HASHES, measures):
            times.sort()
            p99 = times[math.ceil(len(times) * .99) - 1]
            rows.append(dict(repetition=rep + 1, trader=name, calls=len(times),
                             median_us=round(statistics.median(times) / 1000, 3),
                             p99_us=round(p99 / 1000, 3)))
    return rows


def write_rows(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("market_zip", type=Path)
    parser.add_argument("fills_zip", type=Path)
    parser.add_argument("output_directory", type=Path)
    parser.add_argument("--days", type=int, nargs="+", default=range(22, 37))
    parser.add_argument("--repeats", type=int, default=8)
    parser.add_argument("--additional-fills", type=Path,
                        help="Fall back to this archive for missing center fills; require coverage of every day.")
    parser.add_argument("--parity-only", action="store_true", help="Skip sampling and timing.")
    args = parser.parse_args()
    with ExitStack() as stack:
        market = stack.enter_context(ZipFile(args.market_zip))
        sources = [stack.enter_context(ZipFile(args.fills_zip))]
        if args.additional_fills:
            sources.append(stack.enter_context(ZipFile(args.additional_fills)))
        sink = stack.enter_context(open(os.devnull, "w"))
        model = load_model(market)
        traders = (trader("center", VALIDATED / "center.py"), trader("speed", VALIDATED / "speed.py"))
        samples, daily = (None if args.parity_only else []), []
        with redirect_stdout(sink):
            count = synthetic(model, traders)
            print(f"Passed {count} synthetic parity ticks", file=sys.stderr, flush=True)
            for day in args.days:
                archive = sources[0]
                if args.additional_fills:
                    name = f"center/day_{day}.csv"
                    archive = next((a for a in sources if name in a.namelist()), None)
                    if archive is None:
                        raise ValueError(f"No incumbent fills export for day {day}")
                row = compare_day(market, archive, model, day, traders, samples,
                                  audit_fills=bool(args.additional_fills))
                if args.additional_fills:
                    row["fills_asset"] = Path(archive.filename).name
                daily.append(row)
                print(f"Passed day {day}: {row['orders']} orders", file=sys.stderr, flush=True)
            timings = benchmark(traders, samples, args.repeats) if samples else []
        args.output_directory.mkdir(parents=True, exist_ok=True)
        parity_name = "speed-parity-filled.csv" if args.additional_fills else "speed-parity.csv"
        write_rows(args.output_directory / parity_name, daily)
        if timings:
            write_rows(args.output_directory / "speed-cpu.csv", timings)
