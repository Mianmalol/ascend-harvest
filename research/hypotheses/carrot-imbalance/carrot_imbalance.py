"""Test CARROT top-of-book imbalance on Round 3 exploration days."""

import argparse
import csv
import io
import sys
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile


DAYS = range(22, 30)
TICKS_PER_DAY = 10_000
TICK_STEP = 100
HORIZON = 5
GROUPS = ("strong_buy", "strong_sell", "balanced_buy", "balanced_sell")


@dataclass
class Totals:
    count: int = 0
    spread: int = 0
    signed_mid_change: float = 0
    proceeds: int = 0

    def add(self, entry, exit_book, buy):
        bid, ask, _, _ = entry
        exit_bid, exit_ask, _, _ = exit_book
        mid_change = (exit_bid + exit_ask - bid - ask) / 2
        self.count += 1
        self.spread += ask - bid
        self.signed_mid_change += mid_change if buy else -mid_change
        self.proceeds += exit_bid - ask if buy else bid - exit_ask

    def means(self):
        if not self.count:
            return [""] * 3
        return [f"{value / self.count:.4f}" for value in
                (self.spread, self.signed_mid_change, self.proceeds)]


def read_books(archive, day):
    name = f"round_3/prices_round_3_day_{day}.csv"
    books = {}
    with archive.open(name) as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream), delimiter=";"):
            if row["product"] != "CARROT":
                continue
            tick, remainder = divmod(int(row["timestamp"]), TICK_STEP)
            if int(row["day"]) != day or remainder or not 0 <= tick < TICKS_PER_DAY:
                raise ValueError(f"Unexpected day/timestamp in {name}: {row['timestamp']}")
            if tick in books:
                raise ValueError(f"Duplicate CARROT tick {tick} on day {day}")
            fields = [row[k] for k in ("bid_price_1", "ask_price_1", "bid_volume_1", "ask_volume_1")]
            books[tick] = None
            if all(fields):
                bid, ask, bid_size, ask_size = map(int, fields)
                if bid <= ask and min(bid_size, ask_size) >= 1:
                    books[tick] = (bid, ask, bid_size, ask_size)
    return books


def entry_groups(bid_size, ask_size):
    if bid_size >= 3 * ask_size:
        return ("strong_buy",)
    if ask_size >= 3 * bid_size:
        return ("strong_sell",)
    if 4 * ask_size <= 5 * bid_size and 4 * bid_size <= 5 * ask_size:
        return ("balanced_buy", "balanced_sell")
    return ()


def run(archive_path, non_overlapping):
    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow(("day", "group", "n", "mean_entry_spread", "mean_signed_mid_change", "mean_proceeds"))
    pooled = {g: Totals() for g in GROUPS}
    with ZipFile(archive_path) as archive:
        for day in DAYS:
            books = read_books(archive, day)
            totals = {g: Totals() for g in GROUPS}
            next_entry = {g: 0 for g in GROUPS}
            eligible = 0
            for tick in range(TICKS_PER_DAY - HORIZON):
                entry = books.get(tick)
                exit_book = books.get(tick + HORIZON)
                if entry is None or exit_book is None:
                    continue
                eligible += 1
                for group in entry_groups(entry[2], entry[3]):
                    if non_overlapping and tick < next_entry[group]:
                        continue
                    next_entry[group] = tick + HORIZON
                    buy = group in ("strong_buy", "balanced_buy")
                    totals[group].add(entry, exit_book, buy)
                    pooled[group].add(entry, exit_book, buy)
            print(f"day {day}: {len(books)} snapshots, {sum(b is not None for b in books.values())} "
                  f"complete, {eligible} eligible pairs", file=sys.stderr)
            for group, summary in totals.items():
                table.writerow((day, group, summary.count, *summary.means()))
    for group, summary in pooled.items():
        table.writerow(("pooled", group, summary.count, *summary.means()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Round 3 market data zip")
    parser.add_argument("--non-overlapping", action="store_true",
                        help="take the first eligible entry at or after the preceding exit, per day and group")
    args = parser.parse_args()
    run(args.archive.expanduser(), args.non_overlapping)
