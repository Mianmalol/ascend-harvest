"""Count archive basket inputs under the frozen rule, assuming delivery by the next decision."""

import argparse
import csv
import io
import sys
import zipfile
from collections import Counter
from pathlib import Path


BASKET = "VEGGIE_BASKET"
TICKS = 10000


def tick(timestamp):
    index, remainder = divmod(int(timestamp), 100)
    if remainder or not 0 <= index < TICKS:
        raise ValueError(f"Unexpected exchange timestamp {timestamp}")
    return index


def basket_rows(archive, kind, day, symbol_column):
    filename = f"round_3/{kind}_round_3_day_{day}.csv"
    with archive.open(filename) as binary, io.TextIOWrapper(binary, newline="") as stream:
        reader = csv.reader(stream, delimiter=";")
        fields = next(reader)
        symbol_index = fields.index(symbol_column)
        for values in reader:
            if values[symbol_index] == BASKET:
                yield dict(zip(fields, values))


def inspect_day(archive, day):
    mid = {}
    for row in basket_rows(archive, "prices", day, "product"):
        if row["bid_price_1"] and row["ask_price_1"]:
            bid, ask = int(row["bid_price_1"]), int(row["ask_price_1"])
            if bid <= ask:
                t = tick(row["timestamp"])
                if t in mid:
                    raise ValueError(f"Duplicate basket book on day {day} at tick {t}")
                mid[t] = (bid + ask) / 2

    net = Counter()
    stamps = set()
    rows = own = anonymous = missing = ties = signed = 0
    for row in basket_rows(archive, "trades", day, "symbol"):
        t = tick(row["timestamp"])
        rows += 1
        stamps.add(t)
        if "SUBMISSION" in (row["buyer"], row["seller"]):
            own += 1
            continue
        anonymous += int(not row["buyer"] and not row["seller"])
        if t - 1 not in mid:
            missing += 1
            continue
        price = float(row["price"])
        side = (price > mid[t - 1]) - (price < mid[t - 1])
        if not side:
            ties += 1
            continue
        signed += 1
        net[t] += side * int(row["quantity"])

    windows = nonzero = confirmed = 0
    for t in range(5, TICKS):
        preceding = range(t - 5, t)
        if not all(source in mid for source in preceding):
            continue
        windows += 1
        flows = [net[source] for source in preceding if net[source] != 0]
        nonzero += int(sum(flows) != 0)
        confirmed += int(len(flows) >= 2 and (min(flows) > 0 or max(flows) < 0))
    assert rows == own + missing + ties + signed
    assert confirmed <= nonzero <= windows
    return dict(day=day, books=len(mid), rows=rows, source_stamps=len(stamps),
                own=own, anonymous=anonymous, missing=missing, ties=ties, signed=signed,
                windows=windows, nonzero=nonzero, confirmed=confirmed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history_zip", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.history_zip) as archive:
        reports = [inspect_day(archive, day) for day in range(30, 37)]
    writer = csv.DictWriter(sys.stdout, fieldnames=reports[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(reports)


if __name__ == "__main__":
    main()
