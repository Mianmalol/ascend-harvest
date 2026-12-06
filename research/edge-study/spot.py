"""Reproduce the frozen 20-tick Harvest spot forecast study on the historical ZIP."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd


CROPS = ('CARROT', 'POTATO', 'BROCCOLI')
WEATHER = ('sunshine', 'rainfall', 'soil_moisture')
OWN = ['mid_minus_ema20', 'own_move20', 'own_move100']
WEATHER_COLUMNS = [f'{name}_innovation' for name in WEATHER] + ['pest_severity']
GRID = pd.RangeIndex(0, 1_000_000, 100, name='timestamp')
HORIZON = 20
RIDGE = 0.01
ARCHIVE_SHA = 'dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04'


def read_inputs(archive, day):
    def path(kind):
        return f'round_3/{kind}_round_3_day_{day}.csv'

    book_cols = ['timestamp', 'product', 'bid_price_1', 'ask_price_1', 'bid_volume_1', 'ask_volume_1']
    with archive.open(path('prices')) as stream:
        chunks = pd.read_csv(stream, sep=';', usecols=book_cols, chunksize=100_000)
        prices = pd.concat([chunk.loc[chunk['product'].isin(CROPS)] for chunk in chunks])
    with archive.open(path('observations')) as stream:
        obs = pd.read_csv(stream, sep=';', usecols=['timestamp', 'pest_alert', *WEATHER])
    if not prices['timestamp'].isin(GRID).all() or not obs['timestamp'].isin(GRID).all():
        raise ValueError(f'Unexpected timestamp on day {day}')
    obs = obs.set_index('timestamp', verify_integrity=True).reindex(GRID)
    valid = ((prices.bid_volume_1 > 0) & (prices.ask_volume_1 > 0)
             & (prices.bid_price_1 > 0) & (prices.ask_price_1 >= prices.bid_price_1))
    prices.loc[~valid, ['bid_price_1', 'ask_price_1']] = np.nan
    bid = prices.pivot(index='timestamp', columns='product', values='bid_price_1').reindex(GRID)
    ask = prices.pivot(index='timestamp', columns='product', values='ask_price_1').reindex(GRID)
    return (bid + ask) / 2, ask - bid, obs


def anchors(mid, spread, obs, day, crop):
    own = mid[crop]
    ema = own.ewm(alpha=1/20, adjust=False, ignore_na=True).mean()
    frame = pd.DataFrame(index=GRID)
    frame['day'] = day
    frame['crop'] = crop
    frame['mid_minus_ema20'] = own - ema
    frame['own_move20'] = own - own.shift(20)
    frame['own_move100'] = own - own.shift(100)
    own_history = own.rolling(101).count().eq(101)
    frame.loc[~own_history, OWN] = np.nan
    for column in WEATHER:
        frame[f'{column}_innovation'] = obs[column] - obs[column].shift(1).rolling(100).mean()
    pest_levels = {'none': 0, 'low': 1, 'high': 2}
    unknown = set(obs.pest_alert.dropna().unique()) - pest_levels.keys()
    if unknown:
        raise ValueError(f'Unknown pest levels: {unknown}')
    frame['pest_severity'] = obs.pest_alert.map(pest_levels)
    for peer in CROPS:
        if peer == crop:
            continue
        lagged = mid[peer].shift(1)
        peer_return = lagged.div(lagged.shift(20)).sub(1)
        frame[f'{peer}_return20'] = peer_return.where(lagged.rolling(21).count().eq(21))
    frame['target'] = own.shift(-HORIZON) - own
    frame['entry_spread'] = spread[crop]
    frame['exit_spread'] = spread[crop].shift(-HORIZON)
    return frame.iloc[100:len(GRID)-HORIZON:HORIZON].reset_index()


def fit(training, columns):
    rows = training.dropna(subset=columns + ['target'])
    day_counts = rows.groupby('day')['target'].transform('size').to_numpy()
    weights = 1.0 / day_counts
    weights /= weights.sum()
    x = rows[columns].to_numpy()
    center = weights @ x
    scale = np.sqrt(weights @ np.square(x - center))
    scale[scale < 1e-12] = 1
    z = (x - center) / scale
    y = rows.target.to_numpy()
    intercept = weights @ y
    beta = np.linalg.solve((z.T * weights) @ z + RIDGE * np.eye(len(columns)),
                           (z.T * weights) @ (y - intercept))
    return center, scale, intercept, beta


def predict(frame, columns, fitted):
    center, scale, intercept, beta = fitted
    return intercept + ((frame[columns].to_numpy() - center) / scale) @ beta


def metrics(group, prediction, comparator):
    y = group.target.to_numpy()
    ema = -group.mid_minus_ema20.to_numpy()
    sign = np.sign(prediction)
    active = sign != 0
    cost = (group.entry_spread.to_numpy() + group.exit_spread.to_numpy()) / 2
    signed_move = sign * y
    return {
        'rows': len(group), 'mse': np.mean((y - prediction)**2),
        'comparator_mse': np.mean((y - comparator)**2), 'mid_mse': np.mean(y**2),
        'ema_mse': np.mean((y - ema)**2), 'mae': np.mean(abs(y - prediction)),
        'comparator_mae': np.mean(abs(y - comparator)), 'mid_mae': np.mean(abs(y)),
        'ema_mae': np.mean(abs(y - ema)), 'entry_spread': group.entry_spread.mean(),
        'mean_abs_prediction': np.mean(abs(prediction)), 'buys': np.sum(sign > 0),
        'sells': np.sum(sign < 0), 'hits': np.sum(signed_move > 0),
        'misses': np.sum(signed_move < 0), 'flat_outcomes': np.sum(active & (y == 0)),
        'signed_mid_move': np.mean(signed_move[active]),
        'crossing_cost': np.mean(cost[active]),
        'round_trip': np.mean((signed_move-cost)[active]),
    }


def evaluate(days):
    results = []
    for crop in CROPS:
        frame = days.loc[days.crop == crop]
        training = frame.loc[frame.day <= 29]
        peers = [f'{peer}_return20' for peer in CROPS if peer != crop]
        families = {'own': OWN, 'weather': OWN + WEATHER_COLUMNS, 'peers': OWN + peers}
        fitted_own = fit(training, OWN)
        for name, columns in families.items():
            fitted = fitted_own if name == 'own' else fit(training, columns)
            for day, available in frame.groupby('day'):
                group = available.dropna(subset=columns + ['target', 'entry_spread', 'exit_spread'])
                p = predict(group, columns, fitted)
                comparator = np.zeros(len(group)) if name == 'own' else predict(group, OWN, fitted_own)
                period = 'fit' if day <= 29 else ('score' if day <= 33 else 'consistency')
                results.append({'crop': crop, 'family': name, 'day': day, 'period': period,
                                'grid_rows': len(available), **metrics(group, p, comparator)})
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--daily', type=Path, required=True)
    args = parser.parse_args()
    with args.zip.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != ARCHIVE_SHA:
            raise ValueError('Expected the frozen Harvest III Day 37 ZIP')
    frames = []
    with ZipFile(args.zip) as archive:
        for day in range(22, 37):
            mid, spread, obs = read_inputs(archive, day)
            frames.extend(anchors(mid, spread, obs, day, crop) for crop in CROPS)
    daily = evaluate(pd.concat(frames, ignore_index=True)).sort_values(['day', 'crop', 'family'])
    daily.to_csv(args.daily, index=False, float_format='%.9f')


if __name__ == '__main__':
    main()
