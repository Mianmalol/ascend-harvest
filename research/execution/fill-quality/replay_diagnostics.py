"""Rebuild spot inventory paths and five-tick markouts from official fill exports."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

CROPS = ("CARROT", "POTATO", "BROCCOLI")
LIMITS = dict(zip(CROPS, (80, 100, 40)))


def summarize(orders, mid, crop):
    ticks = mid.index
    changes = orders.groupby("timestamp").quantity.sum().reindex(ticks, fill_value=0)
    pos = changes.cumsum()
    fill_mid = orders.timestamp.map(mid)
    future_mid = (orders.timestamp + 500).map(mid)
    valid = fill_mid.notna() & future_mid.notna()
    qty = orders.loc[valid, "quantity"]
    units = qty.abs().sum()
    capture = (qty * (fill_mid[valid] - orders.loc[valid, "price"])).sum()
    drift = (qty * (future_mid[valid] - fill_mid[valid])).sum()
    assert pos.abs().max() <= LIMITS[crop]
    return dict(fill_rows=len(orders), volume=orders.quantity.abs().sum(),
                ending_position=pos.iloc[-1], max_abs_position=pos.abs().max(),
                mean_abs_position=pos.abs().mean(), ticks_at_limit=pos.abs().eq(LIMITS[crop]).sum(),
                labeled_units=units, capture_per_unit=capture / units if units else np.nan,
                signed_drift_per_unit=drift / units if units else np.nan,
                five_tick_markout=(capture + drift) / units if units else np.nan)


def run(market_zip, fills_zip, replay_csv):
    runs = pd.read_csv(replay_csv)
    out = []
    with ZipFile(market_zip) as market, ZipFile(fills_zip) as fills:
        for day, daily in runs.groupby("day"):
            prices = pd.read_csv(market.open(f"round_3/prices_round_3_day_{day}.csv"), sep=";",
                                 usecols=["timestamp", "product", "bid_price_1", "ask_price_1"])
            for run in daily.itertuples():
                trades = pd.read_csv(fills.open(f"{run.arm}/day_{day}.csv"), sep=";")
                assert len(trades) == run.fills
                for crop in CROPS:
                    book = prices[prices["product"] == crop].set_index("timestamp")
                    mid = ((book.ask_price_1 + book.bid_price_1) / 2).reindex(range(0, 1000000, 100))
                    result = summarize(trades[trades["product"] == crop], mid, crop)
                    assert result["volume"] == getattr(run, crop.lower() + "_volume")
                    assert result["ending_position"] == getattr(run, crop.lower() + "_end")
                    out.append(dict(arm=run.arm, day=day, product=crop, **result))
    return pd.DataFrame(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("market_zip", "fills_zip", "replay_csv", "output_csv"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run(args.market_zip, args.fills_zip, args.replay_csv).to_csv(args.output_csv, index=False)
