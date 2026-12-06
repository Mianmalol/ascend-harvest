"""Measure A-prime's displayed center against A at identical historical starter inventories."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import math
from pathlib import Path
import sys
from zipfile import ZipFile

RESEARCH = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RESEARCH / "execution/fill-quality"))
from execution import DAYS, read_day, write_csv
from quote_geometry import CROPS

ARCHIVE_SHA = 'dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04'


def trader(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Trader()


def measure(day, books, fills, dm, traders):
    memory = ['', '', '']
    position = {crop: 0 for crop in CROPS}
    counters = {crop: Counter() for crop in CROPS}
    listings = {c: dm.Listing(c, c, 'SEASHELLS', kind='spot') for c in CROPS}
    observation = dm.Observation({'day': day}, {})
    for tick in range(10_000):
        depths = {}
        for crop in CROPS:
            if tick in books[crop]:
                bid, ask, _ = books[crop][tick]
                depth = dm.OrderDepth()
                depth.buy_orders, depth.sell_orders = {bid: 1}, {ask: -1}
                depths[crop] = depth
        snapshots = []
        for i, policy in enumerate(traders):
            state = dm.TradingState(memory[i], tick * 100, listings, depths, {}, {}, position, observation)
            orders, _, memory[i] = policy.run(state)
            snapshots.append(orders)
        for crop in CROPS:
            orders = [snapshot.get(crop, []) for snapshot in snapshots]
            base, blended, fixed = orders
            if [o.quantity for o in base] != [o.quantity for o in fixed]:
                raise ValueError(f'Unexpected fixed-width sizing at {day}, {crop}, {tick}')
            if len(base) == 2:
                bid, ask, _ = books[crop][tick]
                b0, a0 = [o.price for o in base]
                b1, a1 = [o.price for o in blended]
                bp, ap = [o.price for o in fixed]
                target_shift = ((b1 + a1) - (b0 + a0)) / 2
                intended = math.ceil(target_shift) if tick % 2 else math.floor(target_shift)
                shift = max(bid + 1 - a0, min(intended, ask - 1 - b0))
                if (bp, ap) != (b0 + shift, a0 + shift):
                    raise ValueError(f'Unexpected translation at {day}, {crop}, {tick}')
                error = ((bp + ap) - (b1 + a1)) / 2
                count = counters[crop]
                count.update(eligible=1, width_equal=int(ap-bp == a0-b0),
                             quotes_unchanged=int((bp, ap) == (b0, a0)),
                             half_ties=int(target_shift % 1 == 0.5), clamped=int(shift != intended),
                             center_equal=int(error == 0), rounded_high=int(error > 0),
                             rounded_low=int(error < 0), sum_abs_error=abs(error),
                             sum_signed_error=error)
                count['max_abs_error'] = max(count['max_abs_error'], abs(error))
            position[crop] += sum(qty for qty, _ in fills[crop].get(tick, ()))
    results = []
    for crop in CROPS:
        c = counters[crop]
        n = c['eligible']
        results.append(dict(day=day, crop=crop, two_sided=n, width_equal=c['width_equal'],
                            half_ties=c['half_ties'], clamped=c['clamped'], center_equal=c['center_equal'],
                            center_above_A=c['rounded_high'], center_below_A=c['rounded_low'],
                            abs_center_error=c['sum_abs_error']/n, signed_center_error=c['sum_signed_error']/n,
                            max_abs_center_error=c['max_abs_error'], quotes_unchanged=c['quotes_unchanged'],
                            pct_quotes_unchanged=100*c['quotes_unchanged']/n))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('history', 'official_fills', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.history.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != ARCHIVE_SHA:
            raise ValueError('Expected the frozen Harvest III archive containing datamodel.py')
    sys.path.insert(0, str(args.history.resolve()) + '/round_3')
    import datamodel as dm
    strategies = RESEARCH.parent / 'strategies'
    paths = [
        strategies / 'baseline/round3_starter.py',
        strategies / 'validated/center.py',
        strategies / 'mixed/center_fixed_width.py',
    ]
    traders = [trader(path) for path in paths]
    rows = []
    with ZipFile(args.history) as history, ZipFile(args.official_fills) as archive:
        for day in DAYS:
            books, _, fills, _ = read_day(history, archive, day)
            with redirect_stdout(io.StringIO()):
                rows.extend(measure(day, books, fills, dm, traders))
    write_csv(args.output, rows)


if __name__ == '__main__':
    main()
