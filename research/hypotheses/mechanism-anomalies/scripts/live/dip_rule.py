"""Dip rule of section 13: after a 20-tick move beyond a bot-day trigger, take the bots' quote against the move.

usage: dip_rule.py OUT.csv [LIVE_DIR]
Trigger per product: the level |mid(t) - mid(t-20)| exceeds on a given share of ticks on bot days 22-29.
Needs HARVEST_DATA; LIVE_DIR (optional) holds prices_day_37.csv.
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))
import load

LIM = {'CARROT': 80, 'POTATO': 100, 'BROCCOLI': 40, 'VEGGIE_BASKET': 30}
LOOK, HOLD = 20, 500
LIVE = {}


def book(day, sym):
    if day == 37:
        x = LIVE[sym]
    else:
        df = load.prices(day); x = df[df['product'] == sym].sort_values('timestamp')
    return x['bid_price_1'].values, x['bid_volume_1'].values, x['ask_price_1'].values, x['ask_volume_1'].values, x['mid_price'].values


def trigger(sym, share):
    xs = []
    for d in range(22, 30):
        m = book(d, sym)[4]
        xs.append(np.abs(m[LOOK:] - m[:-LOOK]))
    return float(np.quantile(np.concatenate(xs), 1 - share))


def run(day, sym, thr, late=0):
    bb, bv, ba, av, mid = book(day, sym)
    n = len(mid); L = LIM[sym]
    pos = 0; cash = 0.0; tgt = 0; last = -10**9; lots = 0; sig = np.zeros(n, dtype=int)
    for t in range(LOOK, n):
        r = mid[t] - mid[t - LOOK]
        if r <= -thr: sig[t] = 1
        elif r >= thr: sig[t] = -1
    for t in range(n - 1):
        s = sig[t - late] if t - late >= 0 else 0
        if s:
            tgt = s * L; last = t
        elif tgt and t - last >= HOLD:
            tgt = 0
        need = tgt - pos
        if need > 0 and not np.isnan(ba[t]):
            q = int(min(need, av[t])); pos += q; cash -= q * ba[t]; lots += q
        elif need < 0 and not np.isnan(bb[t]):
            q = int(min(-need, bv[t])); pos -= q; cash += q * bb[t]; lots += q
    return cash + pos * mid[-1], lots, int((sig != 0).sum())


if __name__ == '__main__':
    out = sys.argv[1]
    days = list(range(22, 37)) + [1, 2, 3, 19, 20, 21]
    if len(sys.argv) > 2:
        p = pd.read_csv(f'{sys.argv[2]}/prices_day_37.csv', sep=';', usecols=['timestamp', 'product', 'bid_price_1', 'bid_volume_1', 'ask_price_1', 'ask_volume_1', 'mid_price'])
        for sym in LIM: LIVE[sym] = p[p['product'] == sym].sort_values('timestamp')
        days.append(37)
    rows = []
    for share in (0.01, 0.025, 0.005):
        for sym in LIM:
            thr = trigger(sym, share)
            for d in days:
                for late in (0, 1, 5):
                    pnl, lots, nsig = run(d, sym, thr, late)
                    rows.append((share, sym, round(thr, 2), d, late, round(pnl, 1), lots, nsig))
    df = pd.DataFrame(rows, columns=['trigger_share', 'product', 'trigger', 'day', 'ticks_late', 'pnl', 'lots', 'trigger_ticks'])
    df.to_csv(out, index=False)
    blocks = {'bot 22-29': range(22, 30), 'bot 30-36': range(30, 37), 'test days': (1, 2, 3, 19, 20, 21), 'day 37': (37,)}
    for share in (0.01, 0.025, 0.005):
        x = df[df.trigger_share == share]
        print('trigger share', share, x.groupby('product').trigger.first().to_dict())
        for late in (0, 1, 5):
            y = x[x.ticks_late == late]
            line = []
            for name, ds in blocks.items():
                z = y[y.day.isin(list(ds))]
                if len(z): line.append(f"{name}: {z.groupby('day').pnl.sum().mean():.0f}/day ({z.groupby('day').lots.sum().mean():.0f} lots)")
            print('  late', late, ' | '.join(line))
        y = x[(x.ticks_late == 0) & x.day.isin([1, 2, 3, 19, 20, 21, 37])]
        print(y.pivot(index='day', columns='product', values='pnl').round(0).assign(total=lambda t: t.sum(axis=1)).to_string())
