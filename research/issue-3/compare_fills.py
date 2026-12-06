"""Compare CARROT spot in two official fill exports for the same day.

Each fill row counts once. Within a timestamp and side, the smaller total
quantity is common to both runs. Value that quantity at each run's VWAP
(pro rata if only part of the bucket is common). A positive price gain means
the variant bought cheaper or sold dearer, in price units times quantity.
Lost/gained units are unmatched starter/variant volume in the same bucket.
These are execution comparisons across runs, not identified counterparties
or a decomposition of scored P&L. The exposed subset uses the archive book.
"""

import argparse
import csv
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from carrot_imbalance import TICK_STEP, read_books


def read_fills(path):
    buckets = defaultdict(lambda: [0, Decimal(0)])
    count = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, delimiter=";")
        required = {"timestamp", "product", "quantity", "price"}
        if not required.issubset(rows.fieldnames or ()):
            raise ValueError(f"Missing fill columns in {path}")
        for row in rows:
            if row["product"] != "CARROT":
                continue
            quantity = int(row["quantity"])
            if not quantity:
                raise ValueError(f"Zero-quantity CARROT fill in {path} on line {rows.line_num}")
            side = "buy" if quantity > 0 else "sell"
            bucket = buckets[int(row["timestamp"]), side]
            bucket[0] += abs(quantity)
            bucket[1] += abs(quantity) * Decimal(row["price"])
            count += 1
    return count, buckets


def exposed(book, side):
    if book is None:
        return False
    bid, ask, bid_size, ask_size = book
    return ask - bid > 2 and (
        (side == "sell" and bid_size >= 3 * ask_size)
        or (side == "buy" and ask_size >= 3 * bid_size)
    )


def compare(archive_path, day, starter_path, variant_path):
    with ZipFile(archive_path) as archive:
        books = read_books(archive, day)
    starter_count, starter = read_fills(starter_path)
    variant_count, variant = read_fills(variant_path)
    row = {"day": day, "starter_fills": starter_count, "variant_fills": variant_count}
    by_side = {"buy": Counter(), "sell": Counter()}
    exposed_totals = Counter()
    for timestamp, side in sorted(starter.keys() | variant.keys()):
        tick, remainder = divmod(timestamp, TICK_STEP)
        if remainder or tick not in books:
            raise ValueError(f"CARROT fill timestamp {timestamp} absent from day {day} books")
        key = timestamp, side
        starter_units, starter_value = starter.get(key, (0, 0))
        variant_units, variant_value = variant.get(key, (0, 0))
        common = min(starter_units, variant_units)
        price_gain = Decimal(0)
        if common:
            difference = variant_value / variant_units - starter_value / starter_units
            price_gain = common * (difference if side == "sell" else -difference)
        amounts = dict(common_units=common, lost_units=starter_units - common,
                       gained_units=variant_units - common, price_gain=price_gain)
        by_side[side].update(amounts, starter_units=starter_units, variant_units=variant_units)
        if exposed(books[tick], side):
            exposed_totals.update(amounts)

    for side, totals in by_side.items():
        for field in ("starter_units", "variant_units", "common_units", "lost_units", "gained_units"):
            row[f"{side}_{field}"] = totals[field]
        row[f"{side}_price_gain"] = f"{totals['price_gain']:.6f}"
    all_totals = by_side["buy"].copy()
    all_totals.update(by_side["sell"])
    for prefix, totals in (("", all_totals), ("exposed_", exposed_totals)):
        for field in ("common_units", "lost_units", "gained_units"):
            row[prefix + field] = totals[field]
        row[prefix + "price_gain"] = f"{totals['price_gain']:.6f}"
        row[prefix + "gain_per_common_unit"] = (
            f"{totals['price_gain'] / totals['common_units']:.6f}" if totals["common_units"] else ""
        )
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("day", type=int)
    parser.add_argument("starter_fills", type=Path)
    parser.add_argument("variant_fills", type=Path)
    args = parser.parse_args()
    result = compare(args.archive, args.day, args.starter_fills, args.variant_fills)
    writer = csv.DictWriter(sys.stdout, fieldnames=result, lineterminator="\n")
    writer.writeheader()
    writer.writerow(result)
