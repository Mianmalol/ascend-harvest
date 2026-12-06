"""Attribute official basket fills to entry capture and subsequent inventory movement."""
import argparse
from contextlib import nullcontext
from math import isclose
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd


SYMBOL = "VEGGIE_BASKET"
LIMIT = 30
TICKS = pd.RangeIndex(0, 1_000_000, 100, name="timestamp")
HORIZON = 500


def basket_mid(history, day):
    columns = ["timestamp", "product", "bid_price_1", "ask_price_1"]
    with history.open(f"round_3/prices_round_3_day_{day}.csv") as source:
        book = pd.read_csv(source, sep=";", usecols=columns)
    book = book.loc[book["product"] == SYMBOL].set_index("timestamp")
    if book.index.has_duplicates or not book.index.isin(TICKS).all():
        raise ValueError(f"Unexpected basket timestamps on day {day}")
    if (book.bid_price_1 > book.ask_price_1).any():
        raise ValueError(f"Crossed basket book on day {day}")
    return ((book.bid_price_1 + book.ask_price_1) / 2).reindex(TICKS)


def summarize(trades, mid, run):
    if len(trades) != run.fills:
        raise ValueError("Portfolio fill count differs from official result")
    fills = trades[trades["product"] == SYMBOL]
    qty = fills.quantity
    if not fills.timestamp.isin(mid.index).all():
        raise ValueError("Basket fill timestamp outside the day")
    if (qty == 0).any() or not np.isfinite(fills[["price", "quantity"]]).all().all():
        raise ValueError("Invalid basket fill")
    if (qty % 1 != 0).any():
        raise ValueError("Non-integral basket fill quantity")

    # End-of-tick positions hold through to the next tick's quote.
    change = fills.groupby("timestamp").quantity.sum().reindex(mid.index, fill_value=0)
    position = change.cumsum()
    start = position.shift(1, fill_value=0)
    volume, ending = int(qty.abs().sum()), int(position.iloc[-1])
    if volume != run.basket_volume or ending != run.basket_end:
        raise ValueError("Basket volume or ending position differs from official result")
    if position.abs().max() > LIMIT:
        raise ValueError("Basket position limit exceeded")
    fill_mid = fills.timestamp.map(mid)
    if fill_mid.isna().any() or pd.isna(mid.iloc[-1]):
        raise ValueError("A basket fill or the closing tick lacks a public midpoint")

    capture = (qty * (fill_mid - fills.price)).sum()
    # Missing intermediate marks may be carried only between fills. Each fill
    # and the final tick must have an observed mark (checked above).
    inventory_move = (start * mid.ffill().diff()).sum()
    trade_cash = -(qty * fills.price).sum()
    marked = trade_cash + ending * mid.iloc[-1]
    if not isclose(capture + inventory_move, marked, rel_tol=0, abs_tol=1e-6):
        raise ValueError("Trade cash plus closing inventory fails the attribution identity")
    if not np.isfinite(run.basket_pnl):
        raise ValueError("Missing official basket P&L")

    future_mid = (fills.timestamp + HORIZON).map(mid)
    valid = future_mid.notna()
    marked_units = int(qty[valid].abs().sum())
    capture_5 = (qty[valid] * (fill_mid[valid] - fills.price[valid])).sum()
    drift_5 = (qty[valid] * (future_mid[valid] - fill_mid[valid])).sum()
    return dict(
        arm=run.arm, day=run.day, portfolio_fill_rows=len(trades),
        basket_fill_rows=len(fills), volume=volume, ending_position=ending,
        max_abs_position=int(position.abs().max()), mean_abs_position=position.abs().mean(),
        ticks_start_at_limit=int((start.abs() == LIMIT).sum()),
        ticks_end_at_limit=int((position.abs() == LIMIT).sum()),
        available_midpoint_ticks=int(mid.notna().sum()), closing_public_mid=mid.iloc[-1],
        trade_cash=trade_cash, spread_capture=capture, inventory_price_move=inventory_move,
        gross_public_mid_pnl=marked, official_basket_pnl=run.basket_pnl,
        # Includes carry, closing fair vs public mid and any other scoring differences.
        settlement_residual=run.basket_pnl - marked, five_tick_units=marked_units,
        five_tick_unlabeled_units=volume - marked_units, five_tick_capture=capture_5,
        five_tick_drift=drift_5, five_tick_gross_markout=capture_5 + drift_5,
        five_tick_markout_per_unit=(capture_5 + drift_5) / marked_units if marked_units else np.nan,
    )


def audit(history_path, fills_path, runs_path):
    runs = pd.read_csv(runs_path)
    required = {"arm", "day", "fills", "basket_pnl", "basket_volume", "basket_end"}
    missing = required.difference(runs)
    if missing or runs.empty or runs.duplicated(["arm", "day"]).any():
        raise ValueError(f"Expected one official row per arm/day. Missing fields: {sorted(missing)}")
    result = []
    container = nullcontext(None) if fills_path.is_dir() else ZipFile(fills_path)
    with ZipFile(history_path) as history, container as archive:
        for day, group in runs.groupby("day", sort=False):
            mid = basket_mid(history, day)
            for run in group.itertuples():
                name = f"{run.arm}/day_{day}.csv"
                source = archive.open(name) if archive is not None else (fills_path / name).open("rb")
                with source as stream:
                    trades = pd.read_csv(stream, sep=";", usecols=["timestamp", "product", "price", "quantity"])
                try:
                    result.append(summarize(trades, mid, run))
                except ValueError as exc:
                    raise ValueError(f"{run.arm} day {day}: {exc}") from exc
    return pd.DataFrame(result).sort_values(["arm", "day"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("market_zip", "fills_directory_or_zip", "replay_csv", "output_csv"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    audit(args.market_zip, args.fills_directory_or_zip, args.replay_csv).to_csv(
        args.output_csv, index=False, float_format="%.8f"
    )
