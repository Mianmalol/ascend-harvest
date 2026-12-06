"""Classify archived crop fills at their reconstructed quotes and stress fixed-path markouts."""
import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

RESEARCH = Path(__file__).resolve().parents[2]
FILL_QUALITY = RESEARCH / "execution/fill-quality"
sys.path.insert(0, str(FILL_QUALITY))
from execution import SPOT, rows, starter_quotes, ticks, write_csv

CROPS = ("CARROT", "POTATO", "BROCCOLI")
PLACEMENTS = ("inside", "at", "behind")


def day_books(market, day):
    result = {crop: {} for crop in CROPS}
    for row in rows(market, f"round_3/prices_round_3_day_{day}.csv"):
        crop = row["product"]
        if crop not in result or not row["bid_price_1"] or not row["ask_price_1"]:
            continue
        t = ticks(row)
        assert t not in result[crop]
        result[crop][t] = int(row["bid_price_1"]), int(row["ask_price_1"])
    return result


def read_fills(fills, arm, day, expected_count):
    result = {crop: defaultdict(list) for crop in CROPS}
    count = 0
    for row in rows(fills, f"{arm}/day_{day}.csv"):
        count += 1
        crop = row["product"]
        if crop in CROPS:
            qty = int(row["quantity"])
            assert qty
            result[crop][ticks(row)].append((qty, int(row["price"])))
    assert count == int(expected_count), (arm, day, count, expected_count)
    return result


def classify(arm, day, crop, books, fills, card, published):
    position = 0
    limit, size = SPOT[crop]
    ema = None
    by_placement = {p: Counter(fill_rows=0, volume=0, unlabeled_units=0, five_tick_contribution=0.0)
                    for p in PLACEMENTS}
    for tick in range(10_000):
        trades = fills.get(tick, [])
        if tick not in books:
            assert not trades, (day, arm, crop, tick)
            continue
        bid, ask = books[tick]
        mid = (bid + ask) / 2
        ema = mid if ema is None else ema + (mid - ema) / 20
        if not trades:
            continue
        fair = (ema + mid) / 2 if arm == "center" else ema
        posted = starter_quotes(bid, ask, fair, position, limit, size)
        quote_volume = Counter()
        for qty, price in trades:
            sign = 1 if qty > 0 else -1
            assert sign in posted and posted[sign][0] == price, (day, arm, crop, tick, qty, price, posted)
            quote_volume[sign] += abs(qty)
            assert quote_volume[sign] <= posted[sign][1], (day, arm, crop, tick, sign)
            distance = price - bid if sign > 0 else ask - price
            placement = "inside" if distance > 0 else ("behind" if distance < 0 else "at")
            group = by_placement[placement]
            group["fill_rows"] += 1
            group["volume"] += abs(qty)
            if tick + 5 in books:
                group["five_tick_contribution"] += qty * (sum(books[tick + 5]) / 2 - price)
            else:
                group["unlabeled_units"] += abs(qty)
            position += qty
        assert abs(position) <= limit
    totals = Counter()
    for group in by_placement.values():
        totals.update(group)
    volume = totals["volume"]
    labeled = volume - totals["unlabeled_units"]
    assert position == int(card[crop.lower() + "_end"])
    assert volume == int(card[crop.lower() + "_volume"])
    assert totals["fill_rows"] == int(published["fill_rows"])
    assert labeled == int(published["labeled_units"])
    assert math.isclose(totals["five_tick_contribution"] / labeled, float(published["five_tick_markout"]),
                        rel_tol=0, abs_tol=1e-10)
    return [dict(arm=arm, day=day, crop=crop, placement=p, **group) for p, group in by_placement.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("market_zip", type=Path)
    parser.add_argument("fills_zip", type=Path)
    parser.add_argument("output_csv", type=Path)
    args = parser.parse_args()
    with (RESEARCH / "hypotheses/crop-pricing/results/replays.csv").open() as f:
        cards = {(r["arm"], int(r["day"])): r for r in csv.DictReader(f)}
    with (FILL_QUALITY / "results/replay-fill-diagnostics.csv").open() as f:
        published = {(r["arm"], int(r["day"]), r["product"]): r for r in csv.DictReader(f)}
    out = []
    with ZipFile(args.market_zip) as market, ZipFile(args.fills_zip) as fills:
        for day in range(30, 37):
            books = day_books(market, day)
            for arm in ("starter", "center"):
                card = cards[arm, day]
                trades = read_fills(fills, arm, day, card["fills"])
                for crop in CROPS:
                    out.extend(classify(arm, day, crop, books[crop], trades[crop], card, published[arm, day, crop]))
    write_csv(args.output_csv, out)
    difference = Counter()
    for r in out:
        difference[r["placement"]] += (1 if r["arm"] == "center" else -1) * r["five_tick_contribution"]
    observed = sum(difference.values())
    inside = difference["inside"]
    print("center minus starter, paired five-tick crop markout")
    print("all observed:", observed, "all inside removed:", observed - inside)
    print("algebraic break-even loss fraction:", observed / inside if inside else None)


if __name__ == "__main__":
    main()
