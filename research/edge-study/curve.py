"""Reproduce the futures study in curve.md from the Harvest III archive."""
import argparse
import re
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd


CROPS = ("CARROT", "POTATO", "BROCCOLI")
FUTURE = re.compile(r"^(CARROT|POTATO|BROCCOLI)_F(\d+)$")
OPTION = re.compile(r"^(CARROT|POTATO|BROCCOLI)_([CP])(\d+)_(\d+)$")
GRID = pd.RangeIndex(0, 1_000_000, 100, name="timestamp")
ANCHORS = GRID[:-5:5]
OWN = ["ema_gap", "return5", "return20"]
EXTRA = {
    "curve": ["spot_move", "sibling_move", "basis_innovation"],
    "options": ["option_move"],
    "oi": ["position", "position_change"],
}


def load_day(archive, kind, day, usecols):
    path = f"round_3/{kind}_round_3_day_{day}.csv"
    with archive.open(path) as data:
        return pd.read_csv(data, sep=";", usecols=usecols)


def option_pair_legs(products):
    pairs = {}
    for symbol in products:
        match = OPTION.fullmatch(symbol)
        if match:
            crop, kind, expiry, strike = match.groups()
            pairs.setdefault((crop, int(expiry), int(strike)), {})[kind] = symbol
    return pairs


def recent_update(quoted, bid, ask):
    # Changes across a missing price do not establish quote freshness.
    change = quoted & quoted.shift(1, fill_value=False) & (
        bid.ne(bid.shift(1)) | ask.ne(ask.shift(1))
    )
    return change.rolling(5, min_periods=5).sum().ge(1)


def extract(archive, day):
    df = load_day(archive, "prices", day,
                  ["timestamp", "product", "ask_price_1", "bid_price_1",
                   "bid_volume_1", "ask_volume_1"])
    required = df["product"].isin(CROPS) | df["product"].str.fullmatch(FUTURE) | df["product"].str.fullmatch(OPTION)
    df = df.loc[required]
    if (df["timestamp"] % 100).any() or not df["timestamp"].between(0, 999_900).all():
        raise ValueError("Unexpected timestamp grid")
    df = df.set_index(["timestamp", "product"])
    # Unstack also asserts uniqueness of a symbol's tick.
    bid = df["bid_price_1"].unstack().reindex(GRID)
    ask = df["ask_price_1"].unstack().reindex(GRID)
    quoted = bid.lt(ask) & df["bid_volume_1"].unstack().reindex(GRID).gt(0) & df["ask_volume_1"].unstack().reindex(GRID).abs().gt(0)
    mid = ((bid + ask) / 2).where(quoted)
    observations = load_day(archive, "observations", day,
                            lambda col: col == "timestamp" or col.startswith("oi_") and "_F" in col)
    observations = observations.set_index("timestamp").reindex(GRID)
    pieces = []
    option_signals = {}
    pair_coverage = []
    for (crop, expiry, strike), legs in option_pair_legs(mid.columns).items():
        common = {"day": day, "crop": crop, "expiry": expiry, "strike": strike}
        if set(legs) != {"C", "P"}:
            pair_coverage.append({**common, "two_sided_ticks": 0, "fresh_anchor_count": 0})
            continue
        leg_names = [legs["C"], legs["P"]]
        valid = quoted[leg_names].all(axis=1)
        fresh = recent_update(quoted[leg_names], bid[leg_names], ask[leg_names]).all(axis=1) & valid
        parity = mid[legs["C"]] - mid[legs["P"]]
        move = parity.diff(5).where(fresh & fresh.shift(5, fill_value=False)).shift(1).loc[ANCHORS]
        option_signals[crop, expiry, strike] = move
        pair_coverage.append({**common, "two_sided_ticks": valid.sum(), "fresh_anchor_count": move.count()})
    futures = [s for s in mid.columns if FUTURE.fullmatch(s)]
    for crop in CROPS:
        symbols = [s for s in futures if s.startswith(crop + "_")]
        for symbol in symbols:
            expiry = int(FUTURE.fullmatch(symbol)[2])
            if day > expiry:
                raise ValueError(f"Expired symbol {symbol} on day {day}")
            price = mid[symbol]
            basis = price - mid[crop]
            others = [other for other in symbols if other != symbol]
            oi = observations.get("oi_" + symbol, pd.Series(np.nan, index=GRID))
            piece = pd.DataFrame({
                "spread": (ask[symbol] - bid[symbol]).where(quoted[symbol]),
                "target": price.shift(-5) - price,
                "ema_gap": price - price.ewm(alpha=1/20, adjust=False, ignore_na=True).mean(),
                "return5": price.diff(5),
                "return20": price.diff(20),
                "spot_move": mid[crop].diff(5).shift(1),
                "sibling_move": mid[others].diff(5).mean(axis=1).shift(1),
                "basis_innovation": (basis - basis.ewm(alpha=1/20, adjust=False, ignore_na=True).mean().shift(1)).shift(1),
                "position": oi,
                "position_change": oi.diff(5),
            }).loc[ANCHORS].copy()
            piece = piece.assign(day=day, crop=crop, symbol=symbol, expiry=expiry)
            pieces.append(piece)
    return pd.concat(pieces), option_signals, pair_coverage


def fit_predict(train, score, features):
    # Equal total weight per crop-day; training and scoring are already crop-specific.
    weights = 1 / train.groupby("day")["day"].transform("size").to_numpy()
    x = train[features].to_numpy()
    mean = np.average(x, axis=0, weights=weights)
    scale = np.sqrt(np.average((x - mean)**2, axis=0, weights=weights))
    scale[scale == 0] = 1
    design = np.column_stack([np.ones(len(x)), (x - mean) / scale])
    root_weights = np.sqrt(weights)
    coef = np.linalg.lstsq(design * root_weights[:, None], train["target"] * root_weights, rcond=None)[0]
    return coef[0] + ((score[features].to_numpy() - mean) / scale) @ coef[1:]


def attach_options(days, signals, pairs):
    train = pairs[pairs.day < 30]
    eligible = set(train.groupby(["crop", "expiry", "strike"])["two_sided_ticks"].min().loc[lambda s: s >= .8 * len(GRID)].index)
    pairs["train_eligible"] = [tuple(k) in eligible for k in pairs[["crop", "expiry", "strike"]].to_numpy()]
    for day, frame in days.items():
        frame["option_move"] = np.nan
        for (crop, expiry), group in frame.groupby(["crop", "expiry"]):
            moves = [s for key, s in signals[day].items() if key[:2] == (crop, expiry) and key in eligible]
            if moves:
                median = pd.concat(moves, axis=1).median(axis=1)
                mask = frame["symbol"].eq(group.symbol.iloc[0])
                frame.loc[mask, "option_move"] = median.reindex(frame.index[mask]).to_numpy()
    return pairs


def score_comparisons(all_rows):
    rows = []
    for crop, crop_data in all_rows.groupby("crop"):
        for model, extra in EXTRA.items():
            base = crop_data.dropna(subset=OWN + ["target"])
            data = base.dropna(subset=extra).copy()
            train = data[data.day < 30]
            test = data[data.day >= 30].copy()
            if len(train) > len(OWN + extra) + 1 and len(test):
                for name, feats in (("own", OWN), ("model", OWN + extra)):
                    errors = test.target - fit_predict(train, test, feats)
                    test[name + "_se"] = errors**2
            for day in range(30, 37):
                group = test[test.day == day]
                gbase = base[base.day == day]
                truth = group.target
                rows.append({
                    "crop": crop, "model": model, "day": day, "train_n": len(train), "own_eligible": len(gbase),
                    "n": len(group), "coverage": len(group) / len(gbase) if len(gbase) else np.nan,
                    "spread": group.spread.mean(), "mid_mse": (truth**2).mean(),
                    "own_mse": group.get("own_se", pd.Series(dtype=float)).mean(),
                    "model_mse": group.get("model_se", pd.Series(dtype=float)).mean(),
                    "contract_count": group.symbol.nunique(),
                })
    daily = pd.DataFrame(rows)
    daily["rmse_in_spreads"] = np.sqrt(daily["model_mse"]) / daily["spread"]
    summaries = []
    for (crop, model, stage), g in daily.groupby(["crop", "model", daily.day.le(33).map({True:"30–33", False:"34–36"})]):
        # Only compute an equal-day score when there is a prediction on every day in this stage.
        sums = {key:g[key].mean(skipna=False) for key in ("spread", "mid_mse", "own_mse", "model_mse", "rmse_in_spreads")}
        summaries.append({
            "crop":crop, "model":model, "stage":stage, "n":g.n.sum(), **sums,
            "gain_pct_own":100 * (1 - sums["model_mse"] / sums["own_mse"]),
            "gain_pct_mid":100 * (1 - sums["model_mse"] / sums["mid_mse"]) if sums["mid_mse"] > 0 else np.nan,
            "wins_vs_own":g.model_mse.lt(g.own_mse).sum() if g.model_mse.notna().all() else np.nan,
            "wins_vs_mid":g.model_mse.lt(g.mid_mse).sum() if g.model_mse.notna().all() else np.nan,
        })
    return daily, pd.DataFrame(summaries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    days, signals, pairs = {}, {}, []
    with ZipFile(args.archive) as archive:
        for day in range(22, 37):
            days[day], signals[day], counts = extract(archive, day)
            pairs.extend(counts)
            print(f"Loaded day {day}", flush=True)
    pairs = attach_options(days, signals, pd.DataFrame(pairs))
    all_rows = pd.concat(days.values())
    vintage = all_rows.groupby(["day", "crop", "symbol", "expiry"]).agg(
        anchors=("target", "size"), two_sided_endpoints=("target", "count"), fresh_option=("option_move", "count")
    ).reset_index()
    daily, summary = score_comparisons(all_rows)
    for suffix, table in (("daily", daily), ("summary", summary), ("expiries", vintage), ("option-pairs", pairs)):
        table.to_csv(args.out / f"curve-{suffix}.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    main()
