"""Replay traders on the live day (Day 37) from the exchange's files.

usage: day37_replay.py DATA_DIR OUT_DIR name=trader.py [name=trader.py ...]
DATA_DIR holds prices_day_37.csv, trades_day_37.csv, observations_day_37.csv and my_trades_day_37.csv as downloaded.
The public tape contains our own fills. Fills where we were the taker (our buy at or above the recorded best ask, our
sell at or below the best bid) are removed from it, because a different trader would not have sent them; fills where
someone hit our resting quote stay, because that taker was there whoever was quoting. Needs HARVEST_DATA for the
datamodel. Writes OUT_DIR/day37-replays.csv and one fills file per trader and fill assumption. P&L is at closing mids.
"""
import sys, os, csv
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..', 'execution', 'player-days'))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'order-flow', 'scripts'))
import replay
from load import DATAMODEL_DIR

SCEN = {"us": ("us", 1.0, True), "others": ("others", 1.0, True), "inside": ("us", 1.0, False)}


def tape_without_our_takes(data, out):
    path = f'{out}/trades_day_37_without_our_takes.csv'
    t = pd.read_csv(f'{data}/trades_day_37.csv', sep=';', dtype=str, keep_default_na=False)
    o = pd.read_csv(f'{data}/my_trades_day_37.csv', sep=';')
    p = pd.read_csv(f'{data}/prices_day_37.csv', sep=';', usecols=['timestamp', 'product', 'bid_price_1', 'ask_price_1'])
    o = o.merge(p, left_on=['timestamp', 'symbol'], right_on=['timestamp', 'product'], how='left')
    we_buy = o.buyer == 'SUBMISSION'
    took = (we_buy & (o.price >= o.ask_price_1)) | (~we_buy & (o.price <= o.bid_price_1))
    drop = o[took].groupby(['timestamp', 'symbol', 'price', 'quantity']).size().to_dict()
    keep = []
    for ts, sym, px, q in zip(t.timestamp, t.symbol, t.price, t.quantity):
        k = (int(ts), sym, float(px), int(q))
        if drop.get(k, 0) > 0:
            drop[k] -= 1
            keep.append(False)
        else:
            keep.append(True)
    t[keep].to_csv(path, sep=';', index=False)
    return path, int(took.sum()), int(o[took].quantity.sum()), len(t), int(sum(keep))


def one(job):
    name, path, scen, data, out, tape = job
    ties, share, touch = SCEN[scen]
    res = replay.run(path, f'{data}/prices_day_37.csv', tape, f'{data}/observations_day_37.csv', DATAMODEL_DIR, ties, share, (),
                     f'{out}/fills_{name}_37_{scen}.csv', touch, True)
    g = {"crops": 0.0, "basket": 0.0, "futures": 0.0, "options": 0.0}
    v = {"crops": 0, "basket": 0, "futures": 0, "options": 0}
    for sym, r in res["by_product"].items():
        k = "futures" if replay.FUT_RE.match(sym) else "options" if replay.OPT_RE.match(sym) else "basket" if sym == "VEGGIE_BASKET" else "crops"
        g[k] += r["pnl"]; v[k] += r["volume"]
    return [name, scen, round(res["pnl"], 1)] + [round(g[k], 1) for k in g] + [v[k] for k in v] + [res["errors"], res["rejected"]]


if __name__ == '__main__':
    data, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    tape, n_take, lots_take, n_all, n_keep = tape_without_our_takes(data, out)
    print(f'removed {n_take} of our taker fills ({lots_take} lots) from {n_all} prints, {n_keep} left', flush=True)
    traders = [a.split('=', 1) for a in sys.argv[3:]]
    jobs = [(n, p, s, data, out, tape) for n, p in traders for s in SCEN]
    with ProcessPoolExecutor(3) as ex:
        rows = list(ex.map(one, jobs))
    with open(f'{out}/day37-replays.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['trader', 'fills', 'pnl', 'crops', 'basket', 'futures', 'options', 'lots_crops', 'lots_basket', 'lots_futures', 'lots_options', 'errors', 'rejected'])
        w.writerows(rows)
