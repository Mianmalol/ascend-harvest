"""Synthetic checks using only the released datamodel and the reference center.py."""

import argparse
import contextlib
import importlib.util
import io
import json
import sys
import types
import zipfile
from pathlib import Path


STRATEGIES = Path(__file__).resolve().parents[3] / "strategies"
BASKET = "VEGGIE_BASKET"


def load_python(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_datamodel(path):
    model = types.ModuleType("datamodel")
    with zipfile.ZipFile(path) as release:
        code = release.read("round_3/datamodel.py")
    exec(compile(code, "round_3/datamodel.py", "exec"), model.__dict__)
    sys.modules["datamodel"] = model
    return model


def fixture(model, tick, memory, position, day=30):
    def trade(source, price, size, buyer=None, seller=None):
        return model.Trade(BASKET, price, size, buyer, seller, source * 100)

    tape = {
        1: [trade(0, 200, 1), trade(1, 105, 2), trade(1, 105, 2),
            trade(1, 100, 50), trade(1, 90, 30, buyer="SUBMISSION"),
            trade(1, 90, 30, seller="SUBMISSION")],
        2: [trade(1, 30, 100), trade(2, 121, 1)],
        5: [trade(3, 121, 1), trade(5, 80, 30), trade(8, 140, 5),
            model.Trade(BASKET, 140, 5, timestamp=123)],
        7: [trade(0, 10, 100)],
        9: [trade(9, 130, 1)],
    }
    books, listings = {}, {}
    for symbol, kind, underlying in (
        (BASKET, "spot", None), ("CARROT", "spot", None), ("POTATO", "spot", None),
        ("BROCCOLI", "spot", None), ("CF", "future", "CARROT"), ("CO", "call", "CARROT"),
    ):
        listings[symbol] = model.Listing(symbol, symbol, "cash", underlying, kind)
        depth = books[symbol] = model.OrderDepth()
        mid = (100 if tick == 0 else 120) if symbol == BASKET else 150 + tick % 9
        width = 1 if tick == 11 else 4
        depth.buy_orders = {mid - width - 3: 20, mid - width: 8}
        depth.sell_orders = {mid + width + 3: -20, mid + width: -8}
        if symbol == BASKET and tick == 8:
            depth.sell_orders = {}
    own = {BASKET: [trade(tick - 1, 100, 3, buyer="SUBMISSION", seller="maker")]} if tick else {}
    return model.TradingState(memory, tick * 100, listings, books, own,
                              {BASKET: tape.get(tick, [])}, {BASKET: position, "CF": 12},
                              model.Observation({"day": day}, {}))


def order_tuples(result):
    return {symbol: [(order.symbol, order.price, order.quantity) for order in orders]
            for symbol, orders in result.items()}


def read_flow(memory):
    return json.loads(memory)["basket_flow"]


def check(model, reference, candidate):
    ticks = [*range(17), 9999]
    positions = [0, 29, 30, -30, -29, 0, 0, -30, 30, 29, -29, 0, 0, 0, 0, 0, 0, 0]
    for mode in ("control", "translate", "retreat", "confirmed"):
        candidate.MODE = mode
        base_memory = memory = ""
        lengths = []
        for tick, position in zip(ticks, positions):
            original = fixture(model, tick, base_memory, position)
            modified = fixture(model, tick, memory, position)
            with contextlib.redirect_stdout(io.StringIO()):
                base_orders, base_conv, base_memory = reference.Trader().run(original)
            with contextlib.redirect_stdout(io.StringIO()) as log:
                orders, conv, memory = candidate.Trader().run(modified)
            base, out = order_tuples(base_orders), order_tuples(orders)
            # Fresh Trader objects above and serialized memory below are the only
            # state transfer between decisions, matching the runtime contract.
            base_data, data = json.loads(base_memory), json.loads(memory)
            flow = data.pop("basket_flow")
            assert data == base_data and base_conv == conv == 0
            assert out.keys() == base.keys()
            for symbol in base:
                if symbol != BASKET or mode == "control":
                    assert out[symbol] == base[symbol]
            basket_orders = out.get(BASKET, [])
            assert [o[2] for o in basket_orders] == [o[2] for o in base.get(BASKET, [])]
            assert position + sum(o[2] for o in basket_orders if o[2] > 0) <= 30
            assert position + sum(o[2] for o in basket_orders if o[2] < 0) >= -30
            for _, price, quantity in basket_orders:
                depth = modified.order_depths[BASKET]
                assert 0 < abs(quantity) <= 4
                assert price < min(depth.sell_orders) if quantity > 0 else price > max(depth.buy_orders)
            lengths.append(len(memory))
            stats = flow["stats"]
            if tick == 2:
                assert flow["nets"] == {"0": 0, "100": 4, "200": 1}
                assert (stats["repeat"], stats["own"], stats["ties"], stats["missing"]) == (1, 2, 1, 1)
            if tick < 5:
                assert stats["windows"] == stats["changed"] == 0
            if tick == 5:
                # Source 300 first arrives two ticks late and is usable. The large
                # negative source-500 print becomes actionable only at tick six.
                assert flow["nets"]["300"] == 1 and flow["nets"]["500"] == -30
                assert (stats["nonzero"], stats["confirmed"], stats["lag2_5"]) == (1, 1, 1)
                assert (stats["future"], stats["offgrid"]) == (1, 1)
                offsets = {"control": [0, 0], "translate": [1, 1], "retreat": [0, 1], "confirmed": [1, 1]}
                assert [o[1] - b[1] for o, b in zip(out[BASKET], base[BASKET])] == offsets[mode]
            if tick == 6:
                assert stats["nonzero"] == 2 and stats["confirmed"] == 1
                offsets = {"control": [0, 0], "translate": [-1, -1], "retreat": [-1, 0], "confirmed": [0, 0]}
                assert [o[1] - b[1] for o, b in zip(out[BASKET], base[BASKET])] == offsets[mode]
            if tick == 7:
                assert stats["stale"] == 1
                assert len(basket_orders) == 1 and basket_orders[0][2] == 4
            if tick == 9:
                assert stats["missing"] == 2 and stats["windows"] == 4
            if tick == 11:
                assert not basket_orders
            if tick == 9999:
                assert f"max_chars={max(lengths)}" in log.getvalue()
            else:
                assert log.getvalue() == ""
            assert len(memory) < 50000

        # Check day reset even when the caller retains the preceding day's memory.
        for day, tick in ((30, 0), (31, 5)):
            restart = fixture(model, tick, memory, 0, day=day)
            _, _, memory = candidate.Trader().run(restart)
            fresh = read_flow(memory)
            assert fresh["day"] == day and fresh["stats"]["windows"] == 0
            assert len(fresh["mids2"]) == 1

    # Challenge the passive clamps at the opposite touch as a unit check. A
    # valid center.py quote with spread > 2 has at least one tick of headroom.
    candidate.MODE = "translate"
    assert candidate.basket_prices(102, 104, 100, 103, 1, True) == (102, 105, True, True)
    assert candidate.basket_prices(100, 101, 100, 103, -1, True) == (99, 101, True, True)
    candidate.MODE = "confirmed"
    assert candidate.basket_prices(101, 103, 100, 104, 1, False) == (101, 103, False, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history_zip", type=Path)
    args = parser.parse_args()
    model = load_datamodel(args.history_zip)
    check(model, load_python("center", STRATEGIES / "validated/center.py"),
          load_python("basket_policy", STRATEGIES / "mixed/basket_policy.py"))
    print("PASS: four arms, each tested on 18 synthetic ticks and two resets")
