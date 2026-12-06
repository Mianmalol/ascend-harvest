"""Compare four trader modes to an independently signed tape and the original faster-center orders."""

import argparse
from collections import Counter
from pathlib import Path
import contextlib
import io
import importlib.util
import json
import random
import sys
from types import SimpleNamespace as NS


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, filename)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check(archive, policy_file, baseline_file):
    # The official datamodel is bundled inside round_3/ in the market archive.
    sys.path.insert(0, str(archive.resolve()) + "/round_3")
    baseline = module("base", baseline_file)
    modes = ["control", "translate", "retreat", "confirmed"]
    policies = {m: module("candidate_" + m, policy_file) for m in modes}
    for mode, mod in policies.items():
        mod.MODE = mode
    memory = {k: "" for k in ["baseline", *modes]}

    def order_tuple(order):
        return (order.symbol, order.price, order.quantity)

    def quotes(result):
        return {
            sym: [order_tuple(order) for order in seq] for sym, seq in result.items()
        }

    rng = random.Random(12006)
    BASKET = "VEGGIE_BASKET"
    listings = {
        k: NS(symbol=k, kind="spot", underlying=None)
        for k in ["POTATO", "CARROT", "BROCCOLI", BASKET]
    }
    listings.update(
        CARROT_F40=NS(symbol="CARROT_F40", kind="future", underlying="CARROT"),
        OPT=NS(symbol="OPT", kind="call", underlying="CARROT"),
    )

    def make_depth(bid, ask):
        return NS(buy_orders={bid: 5}, sell_orders={ask: -3})

    def make_trade(source, price, qty, buyer=None, seller=None):
        return NS(
            timestamp=100 * source,
            price=price,
            quantity=qty,
            buyer=buyer,
            seller=seller,
        )

    tick_count = 700
    ticks = {}
    for t in range(tick_count):
        books = {}
        for symbol in listings:
            bid = rng.randint(100, 120)
            books[symbol] = make_depth(bid, bid + rng.choice([2, 3, 4, 7]))
        if t % 17 == 8:
            books[BASKET].buy_orders = {}
        mid_t = (
            (max(books[BASKET].buy_orders) + min(books[BASKET].sell_orders)) / 2
            if books[BASKET].buy_orders
            else None
        )
        ticks[t] = [mid_t, books]
    first_seen = {}
    changed_ticks = Counter()
    reference = Counter()
    for t, (mid, books) in ticks.items():
        # Delays, repeated source batches, duplicate rows within batches and explicit own/dealer prints.
        tape = []
        for lag in [0, 1, 4, 5, 6, -1]:
            if rng.random() < 0.38:
                source = t - lag
                price = rng.randint(100, 125)
                if source > 0 and ticks.get(source - 1, [None])[0]:
                    price = ticks[source - 1][0] + rng.choice([-2, 0, 4])
                trade = make_trade(
                    source,
                    price,
                    rng.randint(1, 9),
                    *rng.choice([(None, None), ("B10", None), ("SUBMISSION", "bot")]),
                )
                tape += [trade] * (1 + int(rng.random() < 0.3))
        # Independent reference keeps immutable history of first eligible source receipt.
        for source in {trade.timestamp // 100 for trade in tape}:
            if source in first_seen or not (max(0, t - 5) <= source <= t):
                continue
            prior_mid = ticks.get(source - 1, [None])[0]
            first_seen[source] = sum(
                k.quantity * ((k.price > prior_mid) - (k.price < prior_mid))
                for k in tape
                if prior_mid is not None
                and k.timestamp == 100 * source
                and "SUBMISSION" not in [k.buyer, k.seller]
            )
        history = [first_seen.get(i, 0) for i in range(t - 5, t)]
        valid_window = all(i >= 0 and ticks[i][0] is not None for i in range(t - 5, t))
        direction = ((sum(history) > 0) - (sum(history) < 0)) if valid_window else 0
        confirmed = bool(
            direction
            and sum(direction * q > 0 for q in history) >= 2
            and min(direction * q for q in history) >= 0
        )
        if direction:
            reference["active"] += 1
        if confirmed:
            reference["confirmed"] += 1
        position = {
            sym: rng.randint(-lim, lim)
            for sym, lim in [
                ("POTATO", 100),
                ("CARROT", 80),
                ("BROCCOLI", 40),
                (BASKET, 30),
                ("CARROT_F40", 30),
            ]
        }
        if t % 9 == 0:
            position[BASKET] = rng.choice([-30, 30])
        state = NS(
            timestamp=100 * t,
            listings=listings,
            order_depths=books,
            position=position,
            observations=NS(plainValueObservations={"day": 30}),
            own_trades={},
            market_trades={BASKET: tape},
            traderData=memory["baseline"],
        )
        with contextlib.redirect_stdout(io.StringIO()):
            orders, conversion, memory["baseline"] = baseline.Trader().run(state)
        expected = quotes(orders)
        for name, mod in policies.items():
            state.traderData = memory[name]
            orders, conv, memory[name] = mod.Trader().run(state)
            actual = quotes(orders)
            assert conv == conversion and set(actual) == set(expected)
            reference_quotes = dict(expected)
            if BASKET in expected:
                reference_quotes[BASKET] = []
                for sym, price, q in expected[BASKET]:
                    change = direction
                    if (
                        name == "control"
                        or (name == "confirmed" and not confirmed)
                        or (name == "retreat" and q * direction > 0)
                    ):
                        change = 0
                    moved = price + change
                    if q > 0:
                        moved = min(moved, min(books[BASKET].sell_orders) - 1)
                    if q < 0:
                        moved = max(moved, max(books[BASKET].buy_orders) + 1)
                    reference_quotes[BASKET].append((sym, moved, q))
            assert reference_quotes == actual, (
                t,
                name,
                direction,
                confirmed,
                reference_quotes,
                actual,
            )
            if reference_quotes.get(BASKET) != expected.get(BASKET):
                changed_ticks[name] += 1
            if name == "control":
                continue
            stats = json.loads(memory[name])["basket_flow"]["stats"]
            assert stats["changed"] == changed_ticks[name]
            assert (
                stats["nonzero"] == reference["active"]
                and stats["confirmed"] == reference["confirmed"]
            )
    print(
        tick_count,
        "matched synthetic multibook ticks x four arms;",
        dict(changed_ticks),
        dict(reference),
    )


if __name__ == "__main__":
    strategies = Path(__file__).resolve().parents[3] / "strategies"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--policy", type=Path, default=strategies / "mixed/basket_policy.py")
    parser.add_argument(
        "--baseline", type=Path, default=strategies / "validated/center.py"
    )
    args = parser.parse_args()
    check(args.archive, args.policy, args.baseline)
