"""What the resting side earned at each price level on Day 37: at the bots' quotes and 1, 2, 3+ ticks inside them.

usage: maker_by_level.py DATA_DIR OUT.csv
For every print on the public tape: its distance inside the recorded (bots') best quotes, which side rested (the
side the price is closer to is the taker's), the resting side's edge against the mid at the print, and its result
against the mid 500 ticks later and at the close. Prints exactly at the mid have no side and are counted apart.
Our own fills (my_trades) are split out, with bots and players as counterparties.
"""
import sys, re
import numpy as np, pandas as pd

def group(sym):
    m = re.match(r'^(CARROT|POTATO|BROCCOLI)_F\d+$', sym)
    if m: return 'futures ' + m.group(1)
    m = re.match(r'^(CARROT|POTATO|BROCCOLI)_[CP]\d*_\d+$', sym)
    if m: return 'options ' + m.group(1)
    return 'basket' if sym == 'VEGGIE_BASKET' else 'crop ' + sym

if __name__ == '__main__':
    data, out = sys.argv[1], sys.argv[2]
    p = pd.read_csv(f'{data}/prices_day_37.csv', sep=';', usecols=['timestamp', 'product', 'bid_price_1', 'ask_price_1'])
    t = pd.read_csv(f'{data}/trades_day_37.csv', sep=';', usecols=['timestamp', 'symbol', 'price', 'quantity'])
    o = pd.read_csv(f'{data}/my_trades_day_37.csv', sep=';')
    bid = p.pivot(index='timestamp', columns='product', values='bid_price_1').sort_index()
    ask = p.pivot(index='timestamp', columns='product', values='ask_price_1').sort_index()
    mid = ((bid + ask) / 2).ffill()
    ts = mid.index.values; step = ts[1] - ts[0]; n = len(ts)
    # tag our own fills on the tape
    o['who'] = np.where(o.buyer == 'SUBMISSION', o.seller, o.buyer)
    o['cp'] = np.where(o.who.str.match(r'^B\d\d$'), 'us_vs_bot', 'us_vs_player')
    key = ['timestamp', 'symbol', 'price', 'quantity']
    t['seq'] = t.groupby(key).cumcount(); o['seq'] = o.groupby(key).cumcount()
    t = t.merge(o[key + ['seq', 'cp']], on=key + ['seq'], how='left'); t['cp'] = t.cp.fillna('others')
    rows = []
    for sym, g in t.groupby('symbol'):
        if sym not in mid: continue
        i = (g.timestamp.values // step).astype(int)
        b = bid[sym].values[i]; a = ask[sym].values[i]; m = mid[sym].values
        px = g.price.values; q = g.quantity.values
        ok = ~np.isnan(b) & ~np.isnan(a)
        up = a - px; dn = px - b                      # distance below the ask, above the bid
        side = np.where(up < dn, -1, np.where(dn < up, 1, 0))   # resting side: -1 sold (taker bought), +1 bought
        level = np.minimum(up, dn)
        m0 = (a + b) / 2
        m500 = m[np.minimum(i + 500, n - 1)]; mc = m[-1]
        edge = side * (m0 - px); r500 = side * (m500 - px); rc = side * (mc - px)
        for k in range(len(g)):
            if not ok[k]: continue
            lv = level[k]
            lab = 'at mid' if side[k] == 0 else ('through' if lv < 0 else 'at bots' if lv == 0 else '1 inside' if lv == 1 else '2 inside' if lv == 2 else '3+ inside')
            rows.append((group(sym), lab, g.cp.values[k], q[k], edge[k] * q[k], r500[k] * q[k], rc[k] * q[k], (a[k] - b[k]) / 2 * q[k]))
    d = pd.DataFrame(rows, columns=['group', 'level', 'who', 'lots', 'edge', 'r500', 'rclose', 'half'])
    s = d.groupby(['group', 'level', 'who'])[['lots', 'edge', 'r500', 'rclose', 'half']].sum().reset_index()
    for c in ('edge', 'r500', 'rclose', 'half'):
        s[c + '_per_lot'] = (s[c] / s.lots).round(2)
    s = s.drop(columns=['edge', 'r500', 'rclose', 'half'])
    s.to_csv(out, index=False)
    kind = d.assign(kind=d.group.str.split(' ').str[0])
    for name, df in (('by kind and level, everyone', kind.groupby(['kind', 'level'])), ('by kind, level and who', kind.groupby(['kind', 'level', 'who']))):
        a = df[['lots', 'edge', 'r500', 'rclose', 'half']].sum()
        for c in ('edge', 'r500', 'rclose', 'half'): a[c] = (a[c] / a.lots).round(2)
        print(name); print(a.to_string())
