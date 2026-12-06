"""Compare the frozen midpoint and incumbent official replays on reused days 22–29."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "execution/fill-quality"))
from replay_diagnostics import CROPS, summarize

DAYS = range(22, 30)
ARMS = ("center", "midpoint")
TICKS = range(0, 1_000_000, 100)


def select_runs(replay_csv):
    runs = pd.read_csv(replay_csv)
    expected = pd.MultiIndex.from_product([DAYS, ARMS], names=["day", "arm"])
    pairs = runs[runs.day.isin(DAYS) & runs.arm.isin(ARMS)].set_index(["day", "arm"])
    if not pairs.index.is_unique or len(expected.difference(pairs.index)):
        raise ValueError("Need exactly one official replay per arm on each day 22–29.")
    fields = ["pnl", "fills", "fill_sha256"] + [
        f"{crop.lower()}_{field}" for crop in CROPS for field in ("end", "volume", "pnl")
    ]
    if pairs[fields].isna().any().any():
        raise ValueError("Missing an official P&L, fill count, hash, crop volume or position.")
    return pairs.loc[expected]


def read_trades(fills, run, day, arm):
    data = fills.read(f"{arm}/day_{day}.csv")
    if sha256(data).hexdigest() != run.fill_sha256:
        raise ValueError(f"{arm} day {day}: fill export hash differs from the replay row")
    trades = pd.read_csv(BytesIO(data), sep=";")
    if len(trades) != run.fills or not trades.timestamp.isin(TICKS).all():
        raise ValueError(f"{arm} day {day}: fill count or timestamp grid mismatch")
    return trades


def compare(market_zip, fills_zip, replay_csv):
    runs = select_runs(replay_csv)
    products = []
    daily = []
    with ZipFile(market_zip) as market, ZipFile(fills_zip) as fills:
        for day in DAYS:
            with market.open(f"round_3/prices_round_3_day_{day}.csv") as file:
                prices = pd.read_csv(file, sep=";", usecols=["day", "timestamp", "product",
                                                           "bid_price_1", "ask_price_1"])
            if not prices.day.eq(day).all():
                raise ValueError(f"Day mismatch in market history for day {day}")
            prices = prices.loc[prices["product"].isin(CROPS)].copy()
            prices["mid"] = (prices.bid_price_1 + prices.ask_price_1) / 2
            mid = prices.pivot(index="timestamp", columns="product", values="mid").reindex(TICKS)
            for arm in ARMS:
                run = runs.loc[(day, arm)]
                trades = read_trades(fills, run, day, arm)
                crops = []
                for crop in CROPS:
                    row = summarize(trades[trades["product"] == crop], mid[crop], crop)
                    prefix = crop.lower()
                    if (row["volume"] != run[f"{prefix}_volume"]
                            or row["ending_position"] != run[f"{prefix}_end"]):
                        raise ValueError(f"{arm} day {day} {crop}: volume or terminal inventory mismatch")
                    crops.append(dict(day=day, arm=arm, product=crop, pnl=run[f"{prefix}_pnl"], **row))
                products.extend(crops)
                by_crop = pd.DataFrame(crops)
                units = by_crop.labeled_units.sum()
                markout = (by_crop.labeled_units * by_crop.five_tick_markout).sum()
                daily.append(dict(day=day, arm=arm, pnl=run.pnl, crop_pnl=by_crop.pnl.sum(),
                                  fills=len(trades), all_volume=trades.quantity.abs().sum(),
                                  crop_volume=by_crop.volume.sum(), labeled_units=units,
                                  crop_markout_per_unit=markout / units if units else float("nan"),
                                  crop_ticks_at_limit=by_crop.ticks_at_limit.sum()))
    totals = pd.DataFrame(daily).set_index(["day", "arm"])
    center, midpoint = (totals.xs(arm, level="arm") for arm in ARMS)
    paired = pd.concat([center.add_prefix("center_"), midpoint.add_prefix("midpoint_"),
                        (midpoint - center).add_prefix("delta_")], axis=1)
    return paired.round(8), pd.DataFrame(products)


def report(paired):
    delta = paired.delta_pnl
    best, worst = delta.idxmax(), delta.idxmin()
    print(f"Portfolio delta {delta.sum():+,.2f}, wins {(delta > 0).sum()}/{len(delta)}.")
    print(f"Best day {best}: {delta[best]:+,.2f}. Worst day {worst}: {delta[worst]:+,.2f}.")
    print(f"Portfolio delta excluding best day {delta.drop(best).sum():+,.2f}.")
    print(f"Crop P&L delta {paired.delta_crop_pnl.sum():+,.2f}.")
    for arm in ARMS:
        volume = paired[f"{arm}_crop_volume"].sum()
        labeled = paired[f"{arm}_labeled_units"]
        weighted = (paired[f"{arm}_crop_markout_per_unit"] * labeled).sum()
        markout = weighted / labeled.sum() if labeled.sum() else float("nan")
        limit = paired[f"{arm}_crop_ticks_at_limit"].sum()
        denominator = len(DAYS) * len(TICKS) * len(CROPS)
        print(f"{arm}: {volume:,} crop units, five-tick markout {markout:.4f} on "
              f"{labeled.sum():,} labeled units, at limit {limit:,}/{denominator:,} crop-ticks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("market_zip", "fills_zip", "replay_csv", "daily_output", "crop_output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    paired, crops = compare(args.market_zip, args.fills_zip, args.replay_csv)
    paired.to_csv(args.daily_output)
    crops.round(8).to_csv(args.crop_output, index=False)
    report(paired)
