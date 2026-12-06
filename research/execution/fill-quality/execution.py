"""Audit official starter spot fills and measure five-tick markouts on posted quotes."""
import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import TextIOWrapper
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

SPOT = {"CARROT": (80, 10), "POTATO": (100, 12), "BROCCOLI": (40, 5), "VEGGIE_BASKET": (30, 4)}
STEP = 100
DAYS = range(30, 34)
TESTS = ("flow", "ema", "travel")
SIDES = ("buy", "sell")


def rows(archive, name):
    with archive.open(name) as raw, TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, delimiter=";")


def ticks(row):
    tick, remainder = divmod(int(row["timestamp"]), STEP)
    if remainder or not 0 <= tick < 10000:
        raise ValueError(f"Unexpected timestamp {row['timestamp']}")
    return tick


def read_day(history, fills_archive, day):
    books = {symbol: {} for symbol in SPOT}
    fills = {symbol: defaultdict(list) for symbol in SPOT}
    flow = {symbol: Counter() for symbol in SPOT}
    for row in rows(history, f"round_3/prices_round_3_day_{day}.csv"):
        symbol = row["product"]
        if symbol not in SPOT or not row["bid_price_1"] or not row["ask_price_1"]:
            continue
        bid, ask = int(row["bid_price_1"]), int(row["ask_price_1"])
        tick = ticks(row)
        if ask < bid or tick in books[symbol]:
            raise ValueError(f"Invalid book {day} {symbol} {tick}")
        books[symbol][tick] = (bid, ask, 0.5 * (bid + ask))
    for row in rows(history, f"round_3/trades_round_3_day_{day}.csv"):
        symbol = row["symbol"]
        if symbol not in SPOT:
            continue
        tick = ticks(row)
        book = books[symbol].get(tick)
        if book:
            price = float(row["price"])
            sign = (price > book[2]) - (price < book[2])
            flow[symbol][tick] += sign * int(row["quantity"])
    fill_rows = 0
    for row in rows(fills_archive, f"starter/day_{day}.csv"):
        fill_rows += 1
        symbol = row["product"]
        if symbol in SPOT:
            qty = int(row["quantity"])
            if not qty:
                raise ValueError(f"Zero quantity at line {row}")
            fills[symbol][ticks(row)].append((qty, float(row["price"])))
    return books, flow, fills, fill_rows


def starter_quotes(bid, ask, fair, position, limit, size):
    if ask - bid <= 2:
        return {}
    center = fair - 2.0 * position / limit
    orders = {}
    price = min(bid + 1, int(center - 0.5))
    if position < limit and price < ask:
        orders[1] = (price, min(size, limit - position))
    price = max(ask - 1, int(center + 0.5) + 1)
    if position > -limit and price > bid:
        orders[-1] = (price, min(size, limit + position))
    return orders


@dataclass
class Outcomes:
    posted: int = 0
    opportunities_drift: float = 0.0
    filled: int = 0
    fill_rows: int = 0
    volume: int = 0
    fill_drift: float = 0.0
    capture: float = 0.0

    def observe(self, drift, trades, mid, sign):
        self.posted += 1
        self.opportunities_drift += drift
        if trades:
            self.filled += 1
            self.fill_rows += len(trades)
            for qty, price in trades:
                self.volume += abs(qty)
                self.fill_drift += abs(qty) * drift
                self.capture += abs(qty) * sign * (mid - price)

    def combine(self, other):
        for field in vars(self):
            setattr(self, field, getattr(self, field) + getattr(other, field))


def support(sign, threshold):
    if sign >= threshold:
        return "aligned"
    if sign <= -threshold:
        return "opposed"
    return "neutral"


def analyze_spot(day, symbol, books, flow, fills, groups):
    limit, size = SPOT[symbol]
    fair = None
    position = 0
    audit = dict(day=day, product=symbol, valid_books=len(books), posted=0, filled_sides=0,
                 fill_rows=0, fill_units=0, unreachable_rows=0, off_quote_rows=0,
                 worse_than_limit_rows=0, oversize_sides=0, limit_breaches=0, max_abs_pos=0,
                 ticks_started_at_limit=0, near_limit_ticks=0, reducing_units=0, missing_horizon_quotes=0,
                 sum_abs_start_position=0, end_position=0)
    for tick in range(10000):
        trades = fills.get(tick, [])
        audit["ticks_started_at_limit"] += abs(position) == limit
        audit["near_limit_ticks"] += abs(position) >= 0.9 * limit
        audit["sum_abs_start_position"] += abs(position)
        audit["fill_rows"] += len(trades)
        audit["fill_units"] += sum(abs(qty) for qty, _ in trades)
        book = books.get(tick)
        orders = {}
        if book:
            bid, ask, mid = book
            fair = mid if fair is None else fair + (mid - fair) / 20
            orders = starter_quotes(bid, ask, fair, position, limit, size)
        audit["posted"] += len(orders)
        trade_sides = defaultdict(list)
        for qty, price in trades:
            sign = 1 if qty > 0 else -1
            trade_sides[sign].append((qty, price))
            order = orders.get(sign)
            if not order:
                audit["unreachable_rows"] += 1
            elif price != order[0]:
                audit["off_quote_rows"] += 1
                if sign * (price - order[0]) > 0:
                    audit["worse_than_limit_rows"] += 1
        audit["filled_sides"] += len(trade_sides)
        # Each order lives for this tick. Reconstruct using position before any fills on it.
        for sign, (price, posted_size) in orders.items():
            side_fills = trade_sides.get(sign, [])
            fill_qty = sum(abs(qty) for qty, _ in side_fills)
            audit["oversize_sides"] += fill_qty > posted_size
            reducing = sign * position < 0
            if reducing:
                audit["reducing_units"] += min(abs(position), fill_qty)
            target = books.get(tick + 5)
            if not target:
                audit["missing_horizon_quotes"] += 1
                continue
            drift = sign * (target[2] - mid)
            touch = bid if sign == 1 else ask
            distance = sign * (price - touch)
            priority = "inside" if distance > 0 else ("at" if distance == 0 else "behind")
            side = "buy" if sign == 1 else "sell"
            stratum = (side, reducing, ask - bid, priority)
            labels = {"ema": support(sign * (fair - mid), 1)}
            if tick >= 5 and all(t in books for t in range(tick - 5, tick)):
                previous_flow = sum(flow.get(t, 0) for t in range(tick - 5, tick))
                labels["flow"] = support(sign * previous_flow, 1)
            if tick >= 6 and all(t in books for t in range(tick - 6, tick)):
                distance_traveled = sum(abs(books[t][2] - books[t - 1][2]) for t in range(tick - 5, tick))
                labels["travel"] = "high" if distance_traveled > (ask - bid) / 2 else "low"
            for test, label in labels.items():
                groups[test, stratum, label].observe(drift, side_fills, mid, sign)
        position += sum(qty for qty, _ in trades)
        audit["limit_breaches"] += abs(position) > limit
        audit["max_abs_pos"] = max(audit["max_abs_pos"], abs(position))
    audit["end_position"] = position
    return audit


def write_csv(path, records):
    if not records:
        raise ValueError(f"Empty output {path}")
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, records[0].keys(), lineterminator="\n")
        writer.writeheader()
        for rec in records:
            writer.writerow({key: round(val, 6) if isinstance(val, float) else val for key, val in rec.items()})


def avg(total, denom):
    return total / denom if denom else None


def group_row(day, symbol, test, side, label, obj):
    return dict(day=day, product=symbol, test=test, side=side, group=label,
                posted=obj.posted, filled_quotes=obj.filled, fill_rows=obj.fill_rows,
                units=obj.volume, fraction_filled=avg(obj.filled, obj.posted),
                opp_drift=avg(obj.opportunities_drift, obj.posted),
                fill_drift=avg(obj.fill_drift, obj.volume), capture=avg(obj.capture, obj.volume),
                net_markout=avg(obj.fill_drift + obj.capture, obj.volume))


METRICS = ("opp_drift", "fill_drift", "capture", "net_markout", "fraction_filled")


def compare(day, symbol, test, side, groups):
    """Use the same weights for both predictor groups and the two outcome populations."""
    left, right = ("low", "high") if test == "travel" else ("aligned", "opposed")
    strata = sorted({st for family, st, label in groups if family == test and label in (left, right)
                     and (side == "both" or st[0] == side)})
    totals = {label: Outcomes() for label in (left, right)}
    supported = {label: Outcomes() for label in (left, right)}
    weighted = {label: Counter() for label in (left, right)}
    weight_total = 0
    common_strata = 0
    for st in strata:
        pair = {label: groups.get((test, st, label), Outcomes()) for label in (left, right)}
        for label, obj in pair.items():
            totals[label].combine(obj)
        weight = min(obj.volume for obj in pair.values())
        if not weight:
            continue
        common_strata += 1
        weight_total += weight
        for label, obj in pair.items():
            supported[label].combine(obj)
            metrics = group_row(day, symbol, test, side, label, obj)
            for metric in METRICS:
                weighted[label][metric] += weight * metrics[metric]
    rec = dict(day=day, product=symbol, test=test, side=side, first=left, second=right,
               strata=len(strata), common_strata=common_strata, matched_weight=weight_total)
    for prefix, label in (("first", left), ("second", right)):
        rec[prefix + "_all_quotes"] = totals[label].posted
        rec[prefix + "_supported_quotes"] = supported[label].posted
        rec[prefix + "_all_units"] = totals[label].volume
        rec[prefix + "_supported_units"] = supported[label].volume
        for metric in METRICS:
            rec[prefix + "_" + metric] = avg(weighted[label][metric], weight_total)
    for metric in METRICS:
        rec["delta_" + metric] = avg(weighted[left][metric] - weighted[right][metric], weight_total)
    return rec


def outputs_for_day(day, symbol, groups):
    compact = defaultdict(Outcomes)
    for (test, stratum, label), obj in groups.items():
        side = stratum[0]
        compact[test, side, label].combine(obj)
    raw = [group_row(day, symbol, *key, obj) for key, obj in sorted(compact.items())]
    matched = [compare(day, symbol, test, side, groups) for test in TESTS for side in (*SIDES, "both")]
    return raw, matched


def summarize(raw, matched):
    results = []
    for symbol in SPOT:
        for test in TESTS:
            for side in (*SIDES, "both"):
                group = [r for r in matched if (r["product"], r["test"], r["side"]) == (symbol, test, side)]
                supported = [r for r in group if r["matched_weight"]]
                rec = dict(product=symbol, test=test, side=side, days_with_support=len(supported),
                           matched_weight=sum(r["matched_weight"] for r in group))
                for prefix in ("first", "second"):
                    for suffix in ("all_quotes", "supported_quotes", "all_units", "supported_units"):
                        k = prefix + "_" + suffix
                        rec[k] = sum(r[k] for r in group)
                for m in METRICS:
                    rec["mean_daily_delta_" + m] = mean(r["delta_" + m] for r in supported) if supported else None
                    rec["days_positive_delta_" + m] = sum(r["delta_" + m] > 0 for r in supported)
                # Secondary width criterion includes every observed high-travel fill.
                high_net = []
                if test == "travel":
                    for day in DAYS:
                        subset = [r for r in raw if r["day"] == day and r["product"] == symbol and
                                  r["test"] == test and r["group"] == "high" and r["units"] > 0]
                        side_net = {r["side"]: r["net_markout"] for r in subset}
                        target_sides = SIDES if side == "both" else (side,)
                        if all(s in side_net for s in target_sides):
                            high_net.append(all(side_net[s] < 0 for s in target_sides))
                rec["days_negative_high_travel"] = sum(high_net) if test == "travel" else None
                rec["days_observed_high_travel"] = len(high_net) if test == "travel" else None
                results.append(rec)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path)
    parser.add_argument("official_fills", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args()
    research = Path(__file__).resolve().parents[2]
    replay_csv = research / "hypotheses/carrot-imbalance/passive-quotes/results/replays.csv"
    with replay_csv.open() as f:
        official = {int(r["day"]): r for r in csv.DictReader(f) if r["version"] == "starter"}
    audits, raw, matched = [], [], []
    with ZipFile(args.history) as history, ZipFile(args.official_fills) as fills_archive:
        for day in DAYS:
            books, flow, fills, n_fills = read_day(history, fills_archive, day)
            assert n_fills == int(official[day]["fills"]), (day, "wrong starter export")
            for symbol in SPOT:
                groups = defaultdict(Outcomes)
                audit = analyze_spot(day, symbol, books[symbol], flow[symbol], fills[symbol], groups)
                audits.append(audit)
                if symbol == "CARROT":
                    assert audit["end_position"] == int(official[day]["carrot_end_position"])
                    assert audit["fill_units"] == int(official[day]["carrot_volume"])
                group_rows, matched_rows = outputs_for_day(day, symbol, groups)
                raw.extend(group_rows)
                matched.extend(matched_rows)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "execution-audit.csv", audits)
    # A passive maker fill must be reachable at a legal price and size.
    failures = ("unreachable_rows", "worse_than_limit_rows", "oversize_sides", "limit_breaches")
    if any(a[k] for a in audits for k in failures):
        raise ValueError("Public reconstruction disagrees with official fills. Inspect execution-audit.csv.")
    write_csv(args.out / "execution-groups.csv", raw)
    write_csv(args.out / "execution-daily.csv", matched)
    write_csv(args.out / "execution-aggregate.csv", summarize(raw, matched))


if __name__ == "__main__":
    main()
