"""Test whether strictly lagged basket prints improve five-tick spot crop forecasts."""
import argparse
import hashlib
from itertools import product
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd

# Use the existing study's equal-day weighted, normalized ridge implementation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'edge-study'))
from spot import ARCHIVE_SHA, CROPS, fit, predict

BASKET = 'VEGGIE_BASKET'
SYMBOLS = (*CROPS, BASKET)
GRID = pd.RangeIndex(10_000, name='tick')
HORIZON = 5
LAG = 500
FEATURES = ('Q5', 'H20')
PRICE_COLS = ['bid_price_1', 'ask_price_1', 'bid_volume_1', 'ask_volume_1']
SPLITS = {'screen': range(30, 34), 'consistency': range(34, 37)}


def load_day(archive, day, table, symbol_col, columns):
    with archive.open(f'round_3/{table}_round_3_day_{day}.csv') as stream:
        reader = pd.read_csv(stream, sep=';', usecols=['timestamp', symbol_col, *columns], chunksize=100_000)
        frame = pd.concat([chunk.loc[chunk[symbol_col].isin(SYMBOLS)] for chunk in reader], ignore_index=True)
    if not ((frame.timestamp % 100 == 0) & frame.timestamp.between(0, 999900)).all():
        raise ValueError(f'Unexpected {table} timestamp on day {day}')
    frame['tick'] = frame.timestamp // 100
    return frame


def book_and_flow(prices, trades, day):
    valid = ((prices.bid_volume_1 > 0) & (prices.ask_volume_1 > 0) &
             (prices.bid_price_1 > 0) & (prices.ask_price_1 >= prices.bid_price_1))
    prices = prices.copy()
    prices.loc[~valid, PRICE_COLS] = np.nan
    bid, ask = [prices.pivot(index='tick', columns='product', values=c).reindex(index=GRID, columns=SYMBOLS)
                for c in PRICE_COLS[:2]]
    mid = (bid + ask) / 2
    own = trades.buyer.eq('SUBMISSION') | trades.seller.eq('SUBMISSION')
    public = trades.loc[~own].copy()
    if not (public.quantity.gt(0) & public.price.gt(0)).all():
        raise ValueError(f'Bad public print on {day}')
    prior_mid = mid.shift().rename_axis(columns='symbol').stack().rename('prior_mid')
    public = public.join(prior_mid, on=['tick', 'symbol'], validate='many_to_one')
    public['signed'] = np.sign(public.price - public.prior_mid) * public.quantity
    signed, volume = [public.groupby(['tick', 'symbol'])[field].sum().unstack()
                      .reindex(index=GRID, columns=SYMBOLS).fillna(0).where(mid.shift().notna() & mid.notna())
                      for field in ('signed', 'quantity')]
    audit = []
    for sym in SYMBOLS:
        tape = public.loc[public.symbol.eq(sym)]
        audit.append(dict(day=day, product=sym, valid_books=mid[sym].count(), public_prints=len(tape),
                          own_excluded=(own & trades.symbol.eq(sym)).sum(), missing_prior=tape.prior_mid.isna().sum(),
                          tied_mid=(tape.signed == 0).sum(), missing_source=(~tape.tick.isin(mid[sym].dropna().index)).sum()))
    return bid, ask, mid, signed, volume, audit


def controls_for(crop):
    own = ['spread', 'gap_ema20', 'own_move5', 'own_flow5', 'basket_move5']
    return own + [f'{peer}_{field}' for peer in CROPS if peer != crop for field in ('move5', 'flow5')]


def basket_features(signed, volume):
    # At t the newest signable print is t-1, compared to that source tick's t-2 book.
    net = signed[BASKET].shift()
    vol = volume[BASKET].shift()
    weights = 2 ** (-np.arange(19, -1, -1) / 5)
    num = net.rolling(20).apply(lambda x: x @ weights, raw=True)
    den = vol.rolling(20).apply(lambda x: x @ weights, raw=True)
    return pd.DataFrame({'Q5': net.rolling(5).sum(), 'H20': num.div(den.where(den != 0)).mask(den == 0, 0)})


def make_day(archive, day):
    prices = load_day(archive, day, 'prices', 'product', PRICE_COLS)
    trades = load_day(archive, day, 'trades', 'symbol', ['buyer', 'seller', 'price', 'quantity'])
    bid, ask, mid, signed, volume, audit = book_and_flow(prices, trades, day)
    features = basket_features(signed, volume)
    delayed = features.shift(LAG).add_prefix('delayed_')
    frames = []
    for crop in CROPS:
        own = mid[crop]
        frame = features.join(delayed)
        frame['crop'] = crop
        frame['day'] = day
        frame['spread'] = ask[crop] - bid[crop]
        frame['gap_ema20'] = own - own.ewm(alpha=1/20, adjust=False, ignore_na=True).mean()
        frame['own_move5'] = own.diff(5).where(own.rolling(6).count() == 6)
        frame['own_flow5'] = signed[crop].shift().rolling(5).sum()
        for sym in SYMBOLS:
            if sym == crop:
                continue
            slug = 'basket' if sym == BASKET else sym
            history = mid[sym].shift()
            frame[f'{slug}_move5'] = history.diff(5).where(history.rolling(6).count() == 6)
            if sym != BASKET:
                frame[f'{slug}_flow5'] = signed[sym].shift().rolling(5).sum()
        frame['target'] = own.shift(-HORIZON) - own
        frame['bid'], frame['ask'] = bid[crop], ask[crop]
        frame['exit_bid'], frame['exit_ask'] = bid[crop].shift(-HORIZON), ask[crop].shift(-HORIZON)
        frames.append(frame.iloc[520:-HORIZON:HORIZON].reset_index())
    # Descriptive ACF computed only on training days, at decision anchors.
    acf = []
    if day <= 29:
        paired = features.join(delayed).iloc[520:-HORIZON:HORIZON]
        for feature in FEATURES:
            pair = paired[[feature, f'delayed_{feature}']].dropna()
            acf.append(dict(day=day, feature=feature, pairs=len(pair), correlation=pair.iloc[:, 0].corr(pair.iloc[:, 1])))
    return pd.concat(frames), audit, acf


def signflip(gains):
    daily = np.asarray(gains, dtype=float)
    signs = np.array(list(product([-1, 1], repeat=len(daily))))
    observed = daily.mean()
    return np.mean((signs @ daily / len(daily)) >= observed - 1e-14 * max(1.0, abs(observed)))


def holm(pvalues):
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p, kind='stable')
    adjusted = np.empty(len(p))
    adjusted[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    return adjusted


def mse(values):
    return np.mean(np.square(values))


def mean_on(values, mask):
    return np.mean(values[mask]) if np.any(mask) else np.nan


def score_day(group, feature, base_pred, full_pred, lag_pred, beta):
    y = group.target.to_numpy()
    direction = np.sign(beta * group[feature].to_numpy())
    active = direction != 0
    move = direction * y
    # Bid/ask endpoints select a one-unit marketable entry and opposite exit.
    crossing = np.where(direction > 0, group.exit_bid - group.ask, group.bid - group.exit_ask)
    benefit = np.square(y-base_pred) - np.square(y-full_pred)
    episodes = pd.DataFrame({'episode': group.tick.to_numpy() // 100, 'delta': benefit,
                             'active': active}).groupby('episode').agg({'delta': ['mean', 'sum'], 'active': 'sum'})
    ep_mean = episodes['delta']['mean']
    absolute = episodes['delta']['sum'].abs()
    row = dict(rows=len(group), mse_full=mse(y-full_pred), mse_base=mse(y-base_pred), mse_zero=mse(y),
               mse_placebo=mse(y-lag_pred), mae_full=np.mean(abs(y-full_pred)), mae_base=np.mean(abs(y-base_pred)),
               mae_zero=np.mean(abs(y)), mae_placebo=np.mean(abs(y-lag_pred)),
               positive=(direction > 0).sum(), negative=(direction < 0).sum(), inactive=(~active).sum(),
               flat_active=np.sum(active & (y == 0)), mean_entry_spread=mean_on(group.spread.to_numpy(), active),
               mean_exit_spread=mean_on((group.exit_ask-group.exit_bid).to_numpy(), active),
               signed_mid=mean_on(move, active), crossing=mean_on(crossing, active),
               buy_signed_mid=mean_on(move, direction > 0), sell_signed_mid=mean_on(move, direction < 0),
               buy_crossing=mean_on(crossing, direction > 0), sell_crossing=mean_on(crossing, direction < 0),
               episodes=len(episodes), active_episodes=(episodes['active']['sum'] > 0).sum(),
               episodes_improved=(ep_mean > 0).sum(), episode_p10=ep_mean.quantile(.1),
               episode_median=ep_mean.median(), episode_p90=ep_mean.quantile(.9),
               largest_abs_episode_share=absolute.max()/absolute.sum() if absolute.sum() else np.nan)
    return row


def evaluate(frames, acf):
    daily, slopes = [], []
    corr = acf.groupby('feature').correlation.mean()
    for crop in CROPS:
        frame = frames.loc[frames.crop.eq(crop)].copy()
        base = controls_for(crop)
        swap_features = [f for f in FEATURES if abs(corr[f]) > .10]
        if swap_features:
            # Train permutation stays within training. Evaluation uses a donor eight days earlier.
            donor = frame[['day', 'tick', *swap_features]].rename(columns={'day': 'donor', **{f: f'swap_{f}' for f in swap_features}})
            frame['donor'] = np.where(frame.day <= 29, 22 + (frame.day - 22 + 7) % 8, frame.day - 8)
            frame = frame.merge(donor, on=['donor', 'tick'], how='left', validate='many_to_one')
        keys = [*base, *FEATURES, *(f'delayed_{f}' for f in FEATURES), 'target', 'bid', 'ask', 'exit_bid', 'exit_ask']
        complete = frame.dropna(subset=keys)
        train = complete[complete.day <= 29]
        base_fit = fit(train, base)
        for feature in FEATURES:
            cols = base + [feature]
            placebo = base + [f'delayed_{feature}']
            fitted, lag_fit = fit(train, cols), fit(train, placebo)
            slope = fitted[3][-1] / fitted[1][-1]
            slopes.append(dict(crop=crop, feature=feature, training_rows=len(train), slope=slope,
                               center=fitted[0][-1], scale=fitted[1][-1], lag500_acf=corr[feature]))
            swap = base + [f'swap_{feature}'] if feature in swap_features else None
            swap_fit = fit(train, swap) if swap else None
            for day, group in complete.loc[complete.day >= 30].groupby('day'):
                row = score_day(group, feature, predict(group, base, base_fit), predict(group, cols, fitted),
                                predict(group, placebo, lag_fit), slope)
                if swap:
                    # Report the descriptive control and active forecast on identical swap-eligible rows.
                    swap_group = group.dropna(subset=swap)
                    row['swap_rows'] = len(swap_group)
                    if not swap_group.empty:
                        row['mse_day_swap'] = mse(swap_group.target - predict(swap_group, swap, swap_fit))
                        row['mse_full_on_swap_rows'] = mse(swap_group.target - predict(swap_group, cols, fitted))
                daily.append(dict(crop=crop, feature=feature, day=day, grid_rows=(frame.day == day).sum(), **row))
    return pd.DataFrame(daily), pd.DataFrame(slopes)


def summarize(daily):
    rows, tests = [], []
    for (crop, feat), group in daily.groupby(['crop', 'feature']):
        gains = group.mse_base - group.mse_full
        if list(group.day) != list(range(30, 37)):
            raise ValueError(f'Missing evaluation days for {crop} {feat}')
        tests.append(dict(crop=crop, feature=feat, signflip_p=signflip(gains),
                          largest_abs_day_share=gains.abs().max()/gains.abs().sum() if gains.abs().sum() else np.nan))
        for block, days in SPLITS.items():
            subset = group[group.day.isin(days)]
            means = subset.select_dtypes('number').mean()
            improvement = 1 - means.mse_full / means.mse_base
            wins = (subset.mse_full < subset.mse_base).sum()
            passed = improvement >= .02 and means.mse_full < min(means.mse_zero, means.mse_placebo) and wins >= (3 if block == 'screen' else 2)
            rows.append(dict(crop=crop, feature=feat, block=block, rows=subset.rows.sum(), mse_base=means.mse_base,
                             mse_full=means.mse_full, mse_zero=means.mse_zero, mse_placebo=means.mse_placebo,
                             improvement_pct=100*improvement, wins=wins, block_pass=passed, mae_base=means.mae_base,
                             mae_full=means.mae_full, mae_zero=means.mae_zero, mae_placebo=means.mae_placebo,
                             buys=subset.positive.sum(), sells=subset.negative.sum(), inactive=subset.inactive.sum(),
                             signed_mid=means.signed_mid, crossing=means.crossing, worst_day_pct=(100*(1-subset.mse_full/subset.mse_base)).min()))
    summary = pd.DataFrame(rows)
    checks = pd.DataFrame(tests)
    checks['holm_p'] = holm(checks.signflip_p)
    summary = summary.merge(checks, on=['crop', 'feature'])
    summary['shortlist'] = summary.groupby(['crop', 'feature']).block_pass.transform('all') & (summary.holm_p <= .05)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with args.archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != ARCHIVE_SHA:
            raise ValueError('Unexpected archive checksum')
    frames, audit, acf = [], [], []
    with ZipFile(args.archive) as archive:
        for day in range(22, 37):
            frame, audits, corr = make_day(archive, day)
            frames.append(frame)
            audit.extend(audits)
            acf.extend(corr)
    acf = pd.DataFrame(acf)
    daily, slopes = evaluate(pd.concat(frames, ignore_index=True), acf)
    summary = summarize(daily)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, frame in [('daily', daily), ('summary', summary), ('models', slopes), ('audit', pd.DataFrame(audit)), ('acf', acf)]:
        frame.to_csv(args.out / f'component-{name}.csv', index=False, float_format='%.10g')


if __name__ == '__main__':
    main()
