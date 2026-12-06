"""Independently rebuild six crop forecasts and compare daily metrics with the study.

Build each anchor by indexing raw arrays and fit ridge via augmented least squares.
The primary implementation uses rolling pandas frames and normal equations.
"""

import argparse
from itertools import product
from pathlib import Path
import numpy as np
import pandas as pd
from zipfile import ZipFile

PRODUCTS = ["CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET"]


def anchors(bid, ask, flow, volume, crop, day):
    mid = (bid + ask) * 0.5
    own = mid[:, crop]
    ema = np.full(10000, np.nan)
    old = np.nan
    for i, value in enumerate(own):
        if np.isfinite(value):
            old = value if np.isnan(old) else old + (value - old) / 20.0
        ema[i] = old

    def basket(t):
        signed = flow[t - 20 : t, 3]
        quantity = volume[t - 20 : t, 3]
        weights = 2.0 ** (np.arange(-19, 1) / 5.0)
        total = weights @ quantity
        return signed[-5:].sum(), (signed @ weights) / total if total != 0 else 0.0

    peers = [i for i in [0, 1, 2] if i != crop]

    def move5(source, product_index):
        marks = mid[source - 5 : source + 1, product_index]
        return marks[-1] - marks[0] if np.isfinite(marks).all() else np.nan

    for i in range(520, 9995, 5):

        y = own[i + 5] - own[i]
        x = [
            ask[i, crop] - bid[i, crop],
            own[i] - ema[i],
            move5(i, crop),
            flow[i - 5 : i, crop].sum(),
            move5(i - 1, 3),
        ]
        for peer in peers:
            x += [move5(i - 1, peer), flow[i - 5 : i, peer].sum()]
        q5, h20 = basket(i)
        lagged_q5, lagged_h20 = basket(i - 500)
        row = [day, i, y, *x, q5, h20, lagged_q5, lagged_h20]
        if np.isfinite(row).all():
            yield row


def load_anchors(archive):
    data = [[] for _ in range(3)]
    with ZipFile(archive) as market:
        for day in range(22, 37):
            with market.open(f"round_3/prices_round_3_day_{day}.csv") as source:
                prices = pd.read_csv(
                    source,
                    sep=";",
                    usecols=[
                        "timestamp",
                        "product",
                        "bid_price_1",
                        "ask_price_1",
                        "bid_volume_1",
                        "ask_volume_1",
                    ],
                )
                prices = prices[prices["product"].isin(PRODUCTS)]
            bid = np.full((10000, 4), np.nan)
            ask = bid.copy()
            for index, symbol in enumerate(PRODUCTS):
                book = prices[prices["product"] == symbol]
                book = book[
                    (book.bid_volume_1 > 0)
                    & (book.ask_volume_1 > 0)
                    & (book.bid_price_1 > 0)
                    & (book.ask_price_1 >= book.bid_price_1)
                ]
                ticks = book.timestamp.to_numpy() // 100
                bid[ticks, index] = book.bid_price_1
                ask[ticks, index] = book.ask_price_1
            mid = (bid + ask) / 2.0
            with market.open(f"round_3/trades_round_3_day_{day}.csv") as source:
                trades = pd.read_csv(
                    source,
                    sep=";",
                    usecols=[
                        "timestamp",
                        "symbol",
                        "price",
                        "quantity",
                        "buyer",
                        "seller",
                    ],
                )
            trades = trades[
                trades.symbol.isin(PRODUCTS)
                & (trades.buyer != "SUBMISSION")
                & (trades.seller != "SUBMISSION")
            ]
            volume = np.zeros_like(mid)
            flow = volume.copy()
            for index, symbol in enumerate(PRODUCTS):
                tape = trades[trades.symbol == symbol]
                ticks = tape.timestamp.to_numpy() // 100
                quantity = tape.quantity.to_numpy()
                np.add.at(volume[:, index], ticks, quantity)
                np.add.at(
                    flow[:, index],
                    ticks,
                    quantity
                    * np.sign(
                        tape.price.to_numpy() - mid[np.maximum(ticks - 1, 0), index]
                    ),
                )
                absent = np.isnan(mid[:, index]) | np.isnan(
                    np.r_[np.nan, mid[:-1, index]]
                )
                volume[absent, index] = np.nan
                flow[absent, index] = np.nan
            for crop in range(3):
                data[crop].extend(anchors(bid, ask, flow, volume, crop, day))

    return data


def compare(data, daily_file, summary_file):
    reported = pd.read_csv(daily_file).set_index(["crop", "feature", "day"])
    summary = pd.read_csv(summary_file).set_index(["crop", "feature", "block"])
    scored = []
    errors = []
    for crop, crop_rows in enumerate(data):
        rows = np.array(crop_rows)
        train = rows[:, 0] < 30
        training_days = rows[train, 0].astype(int)
        weights = 1.0 / np.bincount(training_days)[training_days]
        weights = weights / weights.sum()
        training_target = rows[train, 2]
        intercept = weights @ training_target

        def prediction(cols):
            x = rows[train][:, cols]
            mean = weights @ x
            std = np.sqrt(weights @ ((x - mean) ** 2))
            std[std < 1e-12] = 1
            X = (x - mean) / std
            # Fit as augmented weighted least squares with unpenalized intercept removed.
            mat = np.vstack(
                [np.sqrt(weights[:, None]) * X, np.sqrt(0.01) * np.eye(len(cols))]
            )
            target = np.r_[
                np.sqrt(weights) * (training_target - intercept), np.zeros(len(cols))
            ]
            coeff = np.linalg.lstsq(mat, target, rcond=None)[0]
            return ((rows[:, cols] - mean) / std) @ coeff + intercept

        # A row begins with day, tick, target and nine controls, followed by Q5, H20 and their lagged values.
        base = list(range(3, 12))
        for j, feature in enumerate(["Q5", "H20"]):
            predictions = [
                prediction(base),
                prediction(base + [12 + j]),
                prediction(base + [14 + j]),
                np.zeros(len(rows)),
            ]
            daily_gains = []
            for day in range(30, 37):
                on_day = rows[:, 0] == day
                n = on_day.sum()
                mses = [
                    np.mean((rows[on_day, 2] - model[on_day]) ** 2)
                    for model in predictions
                ]
                reported_row = reported.loc[(PRODUCTS[crop], feature, day)]
                assert n == reported_row.rows
                err = np.max(
                    np.abs(
                        np.array(mses)
                        - reported_row[
                            ["mse_base", "mse_full", "mse_placebo", "mse_zero"]
                        ].to_numpy(dtype=float)
                    )
                )
                errors.append(err)
                if err > 1e-7:
                    raise AssertionError((PRODUCTS[crop], feature, day, mses, err, n))
                daily_gains.append(mses[0] - mses[1])
            flips = [
                np.mean(np.array(signs) * daily_gains)
                for signs in product([1, -1], repeat=7)
            ]
            p_value = np.mean(np.array(flips) >= np.mean(daily_gains) - 1e-13)
            assert np.isclose(
                p_value, summary.loc[(PRODUCTS[crop], feature, "screen"), "signflip_p"]
            )
            scored.append((PRODUCTS[crop], feature, float(p_value)))
    print(
        "42/42 matches for n and all four daily MSEs; max abs diff vs 10-digit CSV",
        max(errors),
        "pvalues",
        scored,
    )


if __name__ == "__main__":
    study = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--reported",
        type=Path,
        default=study,
        help="Directory containing the author's component-daily.csv and component-summary.csv",
    )
    args = parser.parse_args()
    compare(
        load_anchors(args.archive),
        args.reported / "component-daily.csv",
        args.reported / "component-summary.csv",
    )
