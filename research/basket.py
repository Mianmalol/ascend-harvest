"""Replay the preregistered ten-tick basket comparison on exploration days."""

import argparse
import csv
from collections import Counter
from io import TextIOWrapper
from pathlib import Path
from statistics import fmean
from typing import NamedTuple
from zipfile import ZipFile


DAYS = range(22, 30)
LOOKBACK = 100
HORIZON = 10
TIMESTAMP_STEP = 100
BASKET = "VEGGIE_BASKET"
WEIGHTS = {"CARROT": 2, "POTATO": 3, "BROCCOLI": 1}


class Quote(NamedTuple):
    bid: int
    ask: int

    @property
    def mid(self):
        return (self.bid + self.ask) / 2


class Trade(NamedTuple):
    side: int
    basket_move: float
    gap_move: float | None
    proceeds: float
    baseline: float


def read_books(archive, day):
    books = {p: {} for p in (*WEIGHTS, BASKET)}
    path = f"round_3/prices_round_3_day_{day}.csv"
    with archive.open(path) as raw, TextIOWrapper(raw) as stream:
        rows = csv.reader(stream, delimiter=";")
        header = next(rows)
        product, time, date, bid, ask, bid_size, ask_size = map(header.index, (
            "product", "timestamp", "day", "bid_price_1", "ask_price_1",
            "bid_volume_1", "ask_volume_1",
        ))
        for row in rows:
            name = row[product]
            if name not in books:
                continue
            tick, remainder = divmod(int(row[time]), TIMESTAMP_STEP)
            if int(row[date]) != day or remainder or tick in books[name]:
                raise ValueError(f"Unexpected row for {name} on day {day}, tick {tick}")
            quote = None
            if all(row[i] for i in (bid, ask, bid_size, ask_size)):
                if int(row[bid_size]) > 0 and int(row[ask_size]) > 0 and int(row[ask]) > int(row[bid]):
                    quote = Quote(int(row[bid]), int(row[ask]))
            books[name][tick] = quote
    return books


def simulate(books, min_spreads):
    gaps = {}
    baskets = books[BASKET]
    for tick, basket in baskets.items():
        if basket and all(books[p].get(tick) for p in WEIGHTS):
            gaps[tick] = basket.mid - sum(w * books[p][tick].mid for p, w in WEIGHTS.items())

    trades = []
    counts = Counter()
    for tick in range(LOOKBACK, max(baskets) - HORIZON + 1, HORIZON):
        counts["grid"] += 1
        if any(t not in gaps for t in range(tick - LOOKBACK, tick + 1)):
            continue
        counts["eligible"] += 1
        entry = baskets[tick]
        center = fmean(gaps[t] for t in range(tick - LOOKBACK, tick))
        gap = gaps[tick] - center
        if gap == 0 or abs(gap) < min_spreads * (entry.ask - entry.bid):
            continue
        side = 1 if gap < 0 else -1
        exit_tick = tick + HORIZON
        close = baskets.get(exit_tick)
        if close is None:
            counts["missing_exit"] += 1
            continue
        long = close.bid - entry.ask
        short = entry.bid - close.ask
        gap_move = side * (gaps[exit_tick] - gaps[tick]) if exit_tick in gaps else None
        trades.append(Trade(side, side * (close.mid - entry.mid), gap_move,
                            long if side > 0 else short, (long + short) / 2))
    return trades, counts


def report(label, trades, counts):
    def avg(values):
        values = list(values)
        return f"{fmean(values):.2f}" if values else "n/a"

    print(label, counts["grid"], counts["eligible"], counts["missing_exit"],
          sum(t.side > 0 for t in trades), sum(t.side < 0 for t in trades),
          sum(t.gap_move is not None for t in trades),
          avg(t.gap_move for t in trades if t.gap_move is not None),
          avg(t.basket_move for t in trades), avg(t.proceeds for t in trades),
          avg(t.baseline for t in trades), sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--all-gaps", action="store_true",
                        help="run the follow-up diagnostic on every nonzero centered gap")
    args = parser.parse_args()
    print("day", "grid", "eligible", "missing_exit", "long", "short", "gap_n",
          "gap_move", "basket_move", "proceeds", "baseline", sep="\t")
    total_trades = []
    total_counts = Counter()
    with ZipFile(args.archive.expanduser()) as archive:
        for day in DAYS:
            trades, counts = simulate(read_books(archive, day), 0 if args.all_gaps else 2)
            report(day, trades, counts)
            total_trades.extend(trades)
            total_counts.update(counts)
    report("all", total_trades, total_counts)


if __name__ == "__main__":
    main()
