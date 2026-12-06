"""Independently reconcile the frozen midpoint comparison using the Python standard library."""
import argparse
import csv
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

CROPS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40}
FUTURES = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}


def limit_for(name):
    if name in CROPS:
        return CROPS[name]
    if name == "VEGGIE_BASKET":
        return 30
    crop, contract, *strike = name.split("_")
    if contract.startswith("F"):
        return FUTURES[crop]
    assert contract.startswith(("C", "P")) and strike
    return 50


def day_mids(market, day):
    mids = {}
    with market.open(f"round_3/prices_round_3_day_{day}.csv") as raw:
        records = csv.reader(TextIOWrapper(raw), delimiter=";")
        header = next(records)
        d, ts, product, bid, ask = map(header.index, ("day", "timestamp", "product", "bid_price_1", "ask_price_1"))
        for row in records:
            name = row[product]
            if name in CROPS and row[bid] and row[ask]:
                key = int(row[ts]), name
                assert int(row[d]) == day and key not in mids
                mids[key] = Decimal(int(row[bid]) + int(row[ask])) / 2
    return mids


def audit_run(raw, card, mids):
    assert sha256(raw).hexdigest() == card["fill_sha256"]
    changes = defaultdict(Counter)
    volume, stats = Counter(), Counter()
    trades = csv.DictReader(raw.decode("utf-8-sig").splitlines(), delimiter=";")
    for row in trades:
        ts, name = int(row["timestamp"]), row["product"]
        qty, price = int(row["quantity"]), int(row["price"])
        assert ts in range(0, 1_000_000, 100) and qty != 0
        stats["fill_rows"] += 1
        stats["all_volume"] += abs(qty)
        changes[ts][name] += qty
        if name in CROPS:
            volume[name] += abs(qty)
            if (ts, name) in mids and (ts + 500, name) in mids:
                stats["labeled_units"] += abs(qty)
                stats["markout_total"] += qty * (mids[ts + 500, name] - price)
    assert stats["fill_rows"] == int(card["fills"])
    positions = Counter()
    for ts in range(0, 1_000_000, 100):
        for name, qty in changes.get(ts, {}).items():
            positions[name] += qty
            assert abs(positions[name]) <= limit_for(name), (ts, name, positions[name])
        stats["crop_ticks_at_limit"] += sum(abs(positions[crop]) == lim for crop, lim in CROPS.items())
    for crop in CROPS:
        assert volume[crop] == int(card[crop.lower() + "_volume"])
        assert positions[crop] == int(card[crop.lower() + "_end"])
    stats["crop_volume"] = sum(volume.values())
    stats["pnl"] = Decimal(card["pnl"])
    stats["crop_pnl"] = sum(Decimal(card[crop.lower() + "_pnl"]) for crop in CROPS)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("market_zip", "fills_zip", "cards", "daily"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.cards.open() as f:
        cards = {(int(r["day"]), r["arm"]): r for r in csv.DictReader(f)}
    with args.daily.open() as f:
        daily = {int(r["day"]): r for r in csv.DictReader(f)}
    summary = defaultdict(Counter)
    deltas = []
    with ZipFile(args.market_zip) as market, ZipFile(args.fills_zip) as fills:
        for day in range(22, 30):
            mids = day_mids(market, day)
            for arm in ("center", "midpoint"):
                stats = audit_run(fills.read(f"{arm}/day_{day}.csv"), cards[day, arm], mids)
                for key in ("all_volume", "crop_volume", "labeled_units", "pnl", "crop_pnl", "crop_ticks_at_limit"):
                    assert Decimal(daily[day][arm + "_" + key]) == stats[key], (day, arm, key)
                rate = stats["markout_total"] / stats["labeled_units"]
                assert abs(Decimal(daily[day][arm + "_crop_markout_per_unit"]) - rate) < Decimal("1e-8")
                summary[arm].update(stats)
            delta = Decimal(cards[day, "midpoint"]["pnl"]) - Decimal(cards[day, "center"]["pnl"])
            assert Decimal(daily[day]["delta_pnl"]) == delta
            deltas.append(delta)
            print(f"Day {day}: portfolio difference {delta:+.2f}")
    for arm, s in summary.items():
        print(arm, dict(s), "markout/unit", s["markout_total"] / s["labeled_units"])
    print("Portfolio difference", sum(deltas), "less best day", sum(deltas) - max(deltas),
          "wins", sum(value > 0 for value in deltas), "worst difference", min(deltas))
    print("Crop P&L difference", summary["midpoint"]["crop_pnl"] - summary["center"]["crop_pnl"])


if __name__ == "__main__":
    main()
