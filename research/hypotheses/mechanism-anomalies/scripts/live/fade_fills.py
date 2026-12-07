"""Do our option fills lose when they stand against a fade? (section 10)

usage: fade_fills.py FILLS_DIR OUT.csv
FILLS_DIR holds fills_v6_<day>_<us|inside>.csv written by replay.py --fills for flow v6 (cap 2): bot days 22-36 with
"us" fills, player days 19-21 with "inside" fills. Needs HARVEST_DATA. One row per day, crop and class of fill.
"""
import sys, os, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))
import load

CROPS = ('BROCCOLI', 'CARROT', 'POTATO')
OPT = re.compile(r'^(CARROT|POTATO|BROCCOLI)_([CP])\d*_\d+$')
N = 200
HORIZONS = (300, 500, 1000)


def mids(day):
    df = load.prices(day)
    wide = df.pivot(index='timestamp', columns='product', values='mid_price').sort_index()
    return wide.ffill()


def threshold():
    """One standard deviation of price minus its 200-tick average, days 22-29, as in fade_rule.py."""
    out = {}
    for crop in CROPS:
        sds = []
        for d in range(22, 30):
            m = mids(d)[crop]
            sds.append((m - m.ewm(span=N, adjust=False).mean()).std())
        out[crop] = float(np.mean(sds))
    return out


def day_rows(day, scen, fills_dir, thr):
    path = f'{fills_dir}/fills_v6_{day}_{scen}.csv'
    f = pd.read_csv(path, sep=';')
    m = mids(day)
    ts = m.index.values
    step = ts[1] - ts[0]
    pos = {t: i for i, t in enumerate(ts)}
    rows = []
    for crop in CROPS:
        if crop not in m:
            continue
        dev = (m[crop] - m[crop].ewm(span=N, adjust=False).mean()).values
        k = thr[crop]
        g = f[f['product'].str.startswith(crop + '_')]
        g = g[g['product'].str.match(OPT)]
        acc = {}
        for t, sym, q, price in zip(g.timestamp.values, g['product'].values, g.quantity.values, g.price.values):
            i = pos[t]
            if i < N:
                continue
            side = 1 if q > 0 else -1
            crop_dir = side * (1 if OPT.match(sym).group(2) == 'C' else -1)   # +1: the fill makes us long the crop
            d = dev[i]
            cls = 'neutral' if abs(d) < k else ('against' if crop_dir * d > 0 else 'with')
            col = m[sym].values
            a = acc.setdefault(cls, {'lots': 0, 'edge': 0.0, **{h: [0.0, 0] for h in HORIZONS}})
            n = abs(q)
            a['lots'] += n
            a['edge'] += (col[i] - price) * side * n
            for h in HORIZONS:
                if i + h < len(col) and not np.isnan(col[i + h]) and not np.isnan(col[i]):
                    a[h][0] += (col[i + h] - col[i]) * side * n
                    a[h][1] += n
        for cls, a in acc.items():
            row = {'day': day, 'fills': scen, 'crop': crop, 'class': cls, 'lots': a['lots'], 'edge_per_lot': a['edge'] / a['lots']}
            for h in HORIZONS:
                row[f'move_{h}_per_lot'] = a[h][0] / a[h][1] if a[h][1] else np.nan
                row[f'lots_{h}'] = a[h][1]
            rows.append(row)
    return rows


if __name__ == '__main__':
    fills_dir, out = sys.argv[1], sys.argv[2]
    thr = threshold()
    print('thresholds', {k: round(v, 2) for k, v in thr.items()})
    rows = []
    for day in list(range(22, 37)) + [19, 20, 21]:
        scen = 'us' if day >= 22 else 'inside'
        if os.path.exists(f'{fills_dir}/fills_v6_{day}_{scen}.csv'):
            rows += day_rows(day, scen, fills_dir, thr)
    df = pd.DataFrame(rows).round(3)
    df.to_csv(out, index=False)
    for crop in CROPS:
        p = df[df.crop == crop].pivot(index='day', columns='class', values='move_500_per_lot')
        gap = p['against'] - p['with']
        for label, days in (('days 22-29', range(22, 30)), ('days 30-36', range(30, 37)), ('days 19-21', (19, 20, 21))):
            g = gap.reindex(list(days)).dropna()
            if len(g):
                print(f'{crop:9s} {label}: gap per day', [round(x, 2) for x in g], 'mean %.2f se %.2f negative on %d of %d' % (g.mean(), g.std(ddof=1) / np.sqrt(len(g)), (g < 0).sum(), len(g)))
