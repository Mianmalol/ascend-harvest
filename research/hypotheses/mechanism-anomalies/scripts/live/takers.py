"""What takers earned at each price level, and the price path around takes at the bots' quotes (section 12).

usage: takers.py LIVE_DIR OUT_DIR
LIVE_DIR holds prices_day_37.csv and trades_day_37.csv (or Day 38's, with HARVEST_LIVE_DAY=38); bot days 34-36 (the same 65 listings) come from HARVEST_DATA.
The side a print's price is closer to is the taker's side; prints exactly at the mid have none. A taker's result is
measured against the mid h ticks later, after what was paid to cross. Writes takers-by-level.csv and taker-path.csv.
"""
import sys, os, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))
from load import raw_path

H = (1, 5, 20, 100, 500)
OFFS = list(range(-1000, 1001, 50))


def kind(sym):
    if re.match(r'^(CARROT|POTATO|BROCCOLI)_F\d+$', sym): return 'futures'
    if re.match(r'^(CARROT|POTATO|BROCCOLI)_[CP]\d*_\d+$', sym): return 'options'
    return 'basket' if sym == 'VEGGIE_BASKET' else 'crops'


def day(pp, tp):
    p = pd.read_csv(pp, sep=';', usecols=['timestamp', 'product', 'bid_price_1', 'ask_price_1'])
    t = pd.read_csv(tp, sep=';', usecols=['timestamp', 'symbol', 'price', 'quantity'])
    bid = p.pivot(index='timestamp', columns='product', values='bid_price_1').sort_index()
    ask = p.pivot(index='timestamp', columns='product', values='ask_price_1').sort_index()
    mid = ((bid + ask) / 2).ffill().bfill()
    n = len(mid); step = mid.index[1] - mid.index[0]
    rows = []
    for sym, g in t.groupby('symbol'):
        if sym not in mid: continue
        i = (g.timestamp.values // step).astype(int)
        b = bid[sym].values[i]; a = ask[sym].values[i]; m = mid[sym].values
        px = g.price.values; q = g.quantity.values
        ok = ~np.isnan(b) & ~np.isnan(a)
        up = a - px; dn = px - b
        tk = np.where(up < dn, 1, np.where(dn < up, -1, 0))        # +1: the taker bought
        level = np.minimum(up, dn)
        lab = np.where(tk == 0, 'at mid', np.where(level < 0, 'through', np.where(level == 0, 'at bots', np.where(level == 1, '1 inside', np.where(level == 2, '2 inside', '3+ inside')))))
        d = {'kind': kind(sym), 'level': lab, 'lots': q, 'paid': tk * (px - (a + b) / 2) * q}
        for h in H: d[f'g{h}'] = tk * (m[np.minimum(i + h, n - 1)] - px) * q
        d['gclose'] = tk * (m[-1] - px) * q
        for o in OFFS:                                            # mid path in the taker's direction, relative to the mid at the take
            j = i + o
            inside = (j >= 0) & (j < n)
            d[f'p{o}'] = np.where(inside, tk * (m[np.clip(j, 0, n - 1)] - m[i]) * q, np.nan)
            d[f'w{o}'] = np.where(inside, q, 0)
        rows.append(pd.DataFrame(d)[ok])
    return pd.concat(rows)


if __name__ == '__main__':
    live, out = sys.argv[1], sys.argv[2]
    D = int(os.environ.get('HARVEST_LIVE_DAY', '37'))        # the live day in LIVE_DIR (37 or 38)
    sets = {f'day {D}': [(f'{live}/prices_day_{D}.csv', f'{live}/trades_day_{D}.csv')],
            'bot days 34-36': [(raw_path('prices', 3, d), raw_path('trades', 3, d)) for d in (34, 35, 36)]}
    lev, path = [], []
    for name, files in sets.items():
        d = pd.concat([day(*f) for f in files]); nd = len(files)
        s = d.groupby(['kind', 'level']).sum(numeric_only=True)
        r = pd.DataFrame({'lots_per_day': (s.lots / nd).round(0), 'paid_per_lot': (s.paid / s.lots).round(2)})
        for c in [f'g{h}' for h in H] + ['gclose']:
            r[c.replace('g', 'result_') + '_per_lot'] = (s[c] / s.lots).round(2)
        r['total_500_per_day'] = (s.g500 / nd).round(0); r['total_close_per_day'] = (s.gclose / nd).round(0)
        r.insert(0, 'days', name); lev.append(r.reset_index())
        a = d[d.level.isin(['at bots', 'through'])].groupby('kind').sum(numeric_only=True)
        for k in a.index:
            for o in OFFS:
                path.append((name, k, o, round(a.loc[k, f'p{o}'] / a.loc[k, f'w{o}'], 3)))
    lev = pd.concat(lev); lev.to_csv(f'{out}/takers-by-level.csv', index=False)
    pd.DataFrame(path, columns=['days', 'kind', 'offset_ticks', 'mid_move_in_taker_direction']).to_csv(f'{out}/taker-path.csv', index=False)
    print(lev[lev.level == 'at bots'].to_string())
