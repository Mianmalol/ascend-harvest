"""Compare the frozen variants against the incumbent and an independent spot quote oracle."""
import argparse
import contextlib
import csv
import importlib.util
import json
import os
import random
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from io import TextIOWrapper
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

STRATEGIES = Path(__file__).resolve().parents[3] / "strategies"
CROPS = {"CARROT": (80, 10), "POTATO": (100, 12), "BROCCOLI": (40, 5)}
FUTURES = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}


def load_trader(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Trader()


def rows(archive, path):
    with archive.open(path) as binary, TextIOWrapper(binary, encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source, delimiter=";")


def listing(model, name):
    if name in CROPS or name == "VEGGIE_BASKET":
        return model.Listing(name, name, "SEASHELLS")
    crop, contract, *strike = name.split("_")
    kind = {"F": "future", "C": "call", "P": "put"}[contract[0]]
    return model.Listing(name, name, "SEASHELLS", crop, kind, int(strike[0]) if strike else None,
                         int(contract[1:]) if contract[1:] else None)


def midpoint_orders(name, book, position):
    """Express quote bounds with exact rational arithmetic, independently of trader state."""
    bid, ask = max(book.buy_orders), min(book.sell_orders)
    if ask <= bid + 2:
        return []
    limit, size = CROPS[name]
    adjusted = Fraction(bid + ask, 2) - Fraction(2 * position, limit)
    buy = min(int(adjusted - Fraction(1, 2)), bid + 1)
    sell = max(1 + int(adjusted + Fraction(1, 2)), ask - 1)
    orders = []
    if position < limit and buy < ask:
        orders.append((name, buy, min(limit - position, size)))
    if position > -limit and sell > bid:
        orders.append((name, sell, -min(limit + position, size)))
    return orders


def convert_orders(result):
    ordered = {}
    for name, orders in result.items():
        ordered[name] = []
        for order in orders:
            assert type(order.price) is int and type(order.quantity) is int
            ordered[name].append((order.symbol, order.price, order.quantity))
    return ordered


def compare_path(model, traders, states, label, initial=""):
    memory = [initial] * len(traders)
    counts = Counter()
    for timestamp, listings, books, position, own_trades, day in states:
        observed = []
        for i, trader in enumerate(traders):
            state = model.TradingState(memory[i], timestamp, listings, books, own_trades, {}, position,
                                       model.Observation({"day": day}, {}))
            orders, conversions, memory[i] = trader.run(state)
            assert type(conversions) is int and conversions == 0
            assert isinstance(memory[i], str) and len(memory[i]) <= 50_000
            json.loads(memory[i])
            observed.append(convert_orders(orders))
        incumbent, speed, challenger = observed
        where = (label, timestamp)
        assert list(incumbent.items()) == list(speed.items()), ("speed", where)
        assert list(incumbent) == list(challenger), ("product order", where)
        for name in books:
            if name in CROPS:
                if not books[name].buy_orders or not books[name].sell_orders:
                    assert name not in challenger
                    continue
                expected = midpoint_orders(name, books[name], position.get(name, 0))
                counts["crop_comparisons"] += 1
                counts["changed_crop_pairs"] += expected != incumbent[name]
            elif name in incumbent:
                expected = incumbent[name]
                counts["noncrop_comparisons"] += 1
            else:
                continue
            assert expected == challenger[name], (where, name, expected, challenger[name])
        counts["ticks"] += 1
        counts["book_entries"] += len(books)
    return dict(sorted(counts.items()))


def drawn_states(model, seed):
    rng = random.Random(seed)
    names = [*CROPS, "VEGGIE_BASKET", *(f"{crop}_F42" for crop in CROPS), "CARROT_C45_900", "POTATO_P49_500"]
    listings = {name: listing(model, name) for name in names}
    for tick in range(750):
        books, positions, own = {}, {}, {}
        rng.shuffle(names)
        for i, name in enumerate(names):
            if (tick + i) % 37 == 0:
                continue
            book = model.OrderDepth()
            # Include near-zero and negative synthetic prices to exercise int() truncation.
            bid = rng.choice([-3, -1, 0, 95, 98, 100, 103, 107])
            ask = bid + rng.choice([-1, 0, 1, 2, 3, 4, 5, 10])
            offsets = rng.sample(range(5), 5)
            if (tick + i) % 13 != 0:
                book.buy_orders = {bid - j: 2 + j for j in offsets}
            if (tick + i) % 11 != 0:
                book.sell_orders = {ask + j: -3 - j for j in offsets}
            books[name] = book
            if name in CROPS:
                limit = CROPS[name][0]
            elif name == "VEGGIE_BASKET":
                limit = 30
            else:
                node = listings[name]
                limit = FUTURES[node.underlying] if node.kind == "future" else 50
            if (tick + i) % 17:
                positions[name] = rng.choice([-limit, 1 - limit, -limit // 2, 0, limit // 2, limit - 1, limit])
            own[name] = [model.Trade(name, bid, 2, "SUBMISSION", "B01"), model.Trade(name, ask, 4, "B02", "SUBMISSION")]
        yield tick * 100, listings, books, positions, own, seed


def historical_states(model, market, archive, day):
    fills = defaultdict(lambda: defaultdict(list))
    if day == 36:
        for row in rows(archive, "center/day_36.csv"):
            qty = int(row["quantity"])
            name, other, ts = row["product"], row["counterparty"], int(row["timestamp"])
            buyer, seller = ("SUBMISSION", other) if qty > 0 else (other, "SUBMISSION")
            fills[ts][name].append(model.Trade(name, int(row["price"]), abs(qty), buyer, seller, ts))
    positions, listings = Counter(), {}
    source = rows(market, f"round_3/prices_round_3_day_{day}.csv")
    for index, (label, group) in enumerate(groupby(source, key=lambda row: row["timestamp"])):
        ts = int(label)
        assert ts == index * 100
        books = {}
        for row in group:
            name = row["product"]
            assert name not in books
            if name not in listings:
                listings[name] = listing(model, name)
            book = model.OrderDepth()
            for side, orders, sign in (("bid", book.buy_orders, 1), ("ask", book.sell_orders, -1)):
                for level in (3, 2, 1):
                    price = row[f"{side}_price_{level}"]
                    if price:
                        orders[int(price)] = sign * abs(int(row[f"{side}_volume_{level}"]))
            books[name] = book
        yield ts, listings, books, positions, fills.get(ts - 100, {}), day
        for name, trades in fills.get(ts, {}).items():
            positions[name] += sum(t.quantity if t.buyer == "SUBMISSION" else -t.quantity for t in trades)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("market_zip", type=Path)
    parser.add_argument("fills_zip", type=Path)
    parser.add_argument("--incumbent", type=Path, default=STRATEGIES / "validated/center.py")
    parser.add_argument("--speed", type=Path, default=STRATEGIES / "validated/speed.py")
    parser.add_argument("--midpoint", type=Path, default=STRATEGIES / "forward-test/midpoint.py")
    args = parser.parse_args()
    sys.path.insert(0, str(args.market_zip.resolve()) + "/round_3")
    import datamodel as model
    paths = [args.incumbent, args.speed, args.midpoint]
    hashes = [sha256(path.read_bytes()).hexdigest() for path in paths]
    assert hashes[0] == "6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25"
    print("SHA-256 (incumbent, speed, midpoint)", hashes)
    traders = [load_trader(path) for path in paths]
    reports = {}
    legacy = json.dumps({"fair": {"CARROT": 99.5, "POTATO_F42": 100.0}, "counterparties": {}})
    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):
        for seed, initial in ((1, ""), (2, legacy)):
            reports[f"synthetic-{seed}"] = compare_path(model, traders, drawn_states(model, seed), str(seed), initial)
        with ZipFile(args.market_zip) as market, ZipFile(args.fills_zip) as fills:
            for day in (29, 36):
                report = compare_path(model, traders, historical_states(model, market, fills, day), f"day {day}")
                assert report["ticks"] == 10_000
                reports[f"archive-{day}"] = report
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
