"""Compare the quote pair from center A and the starter at identical official starter inventories."""
import argparse
from collections import Counter
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "execution/fill-quality"))
from execution import DAYS, SPOT, read_day, starter_quotes, write_csv


CROPS = ('CARROT', 'POTATO', 'BROCCOLI')


def geometry(day, crop, books, fills):
    limit, size = SPOT[crop]
    position = 0
    ema = None
    totals = Counter()
    for tick in range(10_000):
        book = books.get(tick)
        if book:
            bid, ask, mid = book
            ema = mid if ema is None else ema + (mid - ema) / 20
            original = starter_quotes(bid, ask, ema, position, limit, size)
            adjusted = starter_quotes(bid, ask, (ema + mid) / 2, position, limit, size)
            if original.keys() != adjusted.keys():
                raise ValueError(f'Sides differ at {day}, {crop}, {tick}')
            if len(original) == 2:
                b0, a0 = original[1][0], original[-1][0]
                b1, a1 = adjusted[1][0], adjusted[-1][0]
                w0, w1 = a0 - b0, a1 - b1
                c0, c1 = (a0 + b0) / 2, (a1 + b1) / 2
                toward_mid = abs(c0 - mid) - abs(c1 - mid)
                totals.update(eligible=1, narrower=int(w1 < w0), wider=int(w1 > w0),
                              closer=int(toward_mid > 0), farther=int(toward_mid < 0),
                              original_width=w0, adjusted_width=w1,
                              center_distance_reduction=toward_mid)
        position += sum(qty for qty, _ in fills.get(tick, ()))
        if abs(position) > limit:
            raise ValueError(f'Position exceeds limit at {day}, {crop}, {tick}')
    n = totals['eligible']
    return dict(day=day, crop=crop, two_sided=n, excluded_ticks=10_000-n,
                narrower=totals['narrower'], wider=totals['wider'], same_width=n-totals['narrower']-totals['wider'],
                pct_narrower=100*totals['narrower']/n, pct_wider=100*totals['wider']/n,
                starter_width=totals['original_width']/n, A_width=totals['adjusted_width']/n,
                width_change=(totals['adjusted_width']-totals['original_width'])/n,
                center_closer=totals['closer'], center_farther=totals['farther'],
                center_distance_reduction=totals['center_distance_reduction']/n, end_position=position)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('history', type=Path)
    parser.add_argument('official_fills', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    records = []
    with ZipFile(args.history) as history, ZipFile(args.official_fills) as archive:
        for day in DAYS:
            books, _, fills, _ = read_day(history, archive, day)
            records.extend(geometry(day, crop, books[crop], fills[crop]) for crop in CROPS)
    write_csv(args.output, records)


if __name__ == '__main__':
    main()
