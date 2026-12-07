"""Local tape replay of a Harvest trader on one day's prices, trades and observations CSVs.

This is NOT the exchange engine. It replays the recorded book and the recorded trades and asks, tick by tick,
what the trader's orders would have filled against them:

1. Orders that cross the recorded book fill against its visible levels at their prices.
2. Resting orders fill against the recorded trades of the same tick, read as taker flow. A trade at or above the
   best ask is a taker buy, one at or below the best bid a taker sell; a trade strictly inside the spread (only
   other players quote there) is a buy above the mid and a sell below it. Our resting sell at price a fills from
   taker buys printed at prices worse for the taker than a (>= a with ties to us, > a with ties to others), and
   symmetrically for bids. Each recorded trade can fill us once, up to its quantity, times the volume share.
   With --no-touch, prints at or past the recorded best bid or ask are ignored: on player days some of them are
   players trading against the bots' quotes, which the exchange matches before any player quote.
3. Nothing reacts to us: the book, the other trades and the closing prices are the recorded ones. There is no
   queue model beyond the tie rule, no extra demand at better prices, and no bot reaction.

P&L marks every position at the last recorded mid of the day. Interest on cash and storage on long spot are
ignored, so absolute numbers differ from the exchange's fair-value marks.

Usage: python3 replay.py TRADER.py PRICES.csv TRADES.csv OBS.csv [--ties us|others] [--share 1.0]
                         [--datamodel DIR] [--fills OUT.csv] [--json]
"""
import argparse
import csv
import importlib.util
import json
import re
import sys
import time
from collections import defaultdict

SPOT = {"CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET", "SUNLIGHT_INDEX"}
LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30, "SUNLIGHT_INDEX": 50}
FUT_LIMITS = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
OPTION_LIMIT = 50
ROUND2_OPTION_EXPIRY = 33  # Round 2 series without an expiry in the symbol (CARROT_C_1100) expire after day 33

FUT_RE = re.compile(r"^([A-Z]+)_F(\d+)$")
OPT_RE = re.compile(r"^([A-Z]+)_([CP])(\d*)_(\d+)$")


def contract_terms(sym):
    """(underlying, kind, strike, expiryDay, limit) from the symbol name."""
    m = FUT_RE.match(sym)
    if m:
        return m.group(1), "future", None, int(m.group(2)), FUT_LIMITS[m.group(1)]
    m = OPT_RE.match(sym)
    if m:
        exp = int(m.group(3)) if m.group(3) else ROUND2_OPTION_EXPIRY
        return m.group(1), "call" if m.group(2) == "C" else "put", float(m.group(4)), exp, OPTION_LIMIT
    return None, None, None, None, LIMITS.get(sym, 50)


def num(x):
    if x == "":
        return None
    try:
        f = float(x)
    except ValueError:
        return x
    return int(f) if f.is_integer() and "." not in x else f


def read_ticks(prices_path):
    """Yield (timestamp, day, {sym: (bids [(p, v)] best first, asks [(p, v)] best first)}) in time order."""
    with open(prices_path, newline="") as fh:
        rd = csv.reader(fh, delimiter=";")
        header = next(rd)
        ix = {k: i for i, k in enumerate(header)}
        cur, day, book = None, None, {}
        for row in rd:
            if not row:
                continue
            ts = int(row[ix["timestamp"]])
            if ts != cur:
                if cur is not None:
                    yield cur, day, book
                cur, day, book = ts, int(row[ix["day"]]), {}
            bids, asks = [], []
            for lvl in (1, 2, 3):
                bp, bv = row[ix[f"bid_price_{lvl}"]], row[ix[f"bid_volume_{lvl}"]]
                if bp != "" and bv != "":
                    bids.append((int(float(bp)), int(float(bv))))
                ap, av = row[ix[f"ask_price_{lvl}"]], row[ix[f"ask_volume_{lvl}"]]
                if ap != "" and av != "":
                    asks.append((int(float(ap)), int(float(av))))
            book[row[ix["product"]]] = (bids, asks)
        if cur is not None:
            yield cur, day, book


def read_trades(trades_path):
    by_ts = defaultdict(lambda: defaultdict(list))
    with open(trades_path, newline="") as fh:
        rd = csv.DictReader(fh, delimiter=";")
        for r in rd:
            by_ts[int(r["timestamp"])][r["symbol"]].append(
                (int(float(r["price"])), int(float(r["quantity"])), r.get("buyer") or "", r.get("seller") or ""))
    return by_ts


def read_obs(obs_path):
    out = {}
    with open(obs_path, newline="") as fh:
        rd = csv.DictReader(fh, delimiter=";")
        for r in rd:
            out[int(r["timestamp"])] = {k: num(v) for k, v in r.items() if k != "timestamp" and v is not None}
    return out


def load_trader(path, datamodel_dir):
    sys.path.insert(0, datamodel_dir)
    spec = importlib.util.spec_from_file_location("trader_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Trader()


def side_of(price, bids, asks):
    """+1 taker buy, -1 taker sell, 0 unknown, from where the print sits against the recorded book."""
    if asks and price >= asks[0][0]:
        return 1
    if bids and price <= bids[0][0]:
        return -1
    if bids and asks:
        mid = (bids[0][0] + asks[0][0]) / 2
        return 1 if price > mid else -1 if price < mid else 0
    return 0


def run(trader_path, prices, trades, obs, datamodel_dir, ties="us", share=1.0, exclude=(), fills_out=None,
        touch=True, hide_own=False):
    dm_spec = importlib.util.spec_from_file_location("datamodel", f"{datamodel_dir}/datamodel.py")
    dm = importlib.util.module_from_spec(dm_spec)
    dm_spec.loader.exec_module(dm)
    sys.modules["datamodel"] = dm
    trader = load_trader(trader_path, datamodel_dir)
    tape = read_trades(trades)
    observations = read_obs(obs)

    position = defaultdict(int)
    cash = defaultdict(float)
    volume = defaultdict(int)
    nfills = defaultdict(int)
    passive_vol = defaultdict(int)
    taker_vol = defaultdict(int)
    eligible = defaultdict(int)  # recorded taker volume at prices our quotes would have beaten or tied
    carry = defaultdict(float)   # fractional share remainder per (sym, side)
    rejected = 0
    errors = 0
    listings = None
    traderData = ""
    own_prev = {}
    market_prev = {}
    last_mid = {}
    cpu = []
    fills_log = []
    limits = {}
    day = None
    with_tie = ties == "us"

    for ts, day, book in read_ticks(prices):
        if listings is None:
            listings = {}
            for sym in book:
                if sym in exclude:
                    continue
                und, kind, strike, exp, lim = contract_terms(sym)
                listings[sym] = dm.Listing(sym, sym, "SEASHELLS", und, kind, strike, exp)
                limits[sym] = lim
        depths = {}
        for sym, (bids, asks) in book.items():
            d = dm.OrderDepth()
            d.buy_orders = {p: v for p, v in bids}
            d.sell_orders = {p: -v for p, v in asks}
            depths[sym] = d
            if bids and asks:
                last_mid[sym] = (bids[0][0] + asks[0][0]) / 2
        pv = dict(observations.get(ts, {}))
        pv.setdefault("day", day)
        state = dm.TradingState(traderData, ts, listings, depths, own_prev, market_prev, dict(position),
                                dm.Observation(pv, {}))
        t0 = time.perf_counter()
        try:
            out = trader.run(state)
            result, _conv, traderData = out
        except Exception as exc:  # the exchange logs and skips the tick
            errors += 1
            if errors <= 3:
                print(f"tick {ts}: {type(exc).__name__}: {exc}", file=sys.stderr)
            result = {}
        cpu.append(time.perf_counter() - t0)

        own_now = {}
        left = {}
        ticks_trades = tape.get(ts, {})
        for sym, orders in (result or {}).items():
            if not orders or sym not in book:
                continue
            lim = limits.get(sym, 50)
            pos = position[sym]
            buy_q = sum(o.quantity for o in orders if o.quantity > 0)
            sell_q = -sum(o.quantity for o in orders if o.quantity < 0)
            if pos + buy_q > lim or pos - sell_q < -lim:
                rejected += 1
                continue
            bids, asks = book[sym]
            ask_left = [list(x) for x in asks]
            bid_left = [list(x) for x in bids]
            every = [[p, q, side_of(p, bids, asks)] for p, q, _b, _s in ticks_trades.get(sym, ())]
            prints = [pr for pr in every
                      if touch or not ((asks and pr[0] >= asks[0][0]) or (bids and pr[0] <= bids[0][0]))]
            buys_rest, sells_rest = [], []
            fills = []
            for o in orders:
                q = o.quantity
                if q > 0:
                    for lvl in ask_left:
                        if q == 0 or lvl[0] > o.price:
                            break
                        take = min(q, lvl[1])
                        if take:
                            fills.append((lvl[0], take, "book"))
                            lvl[1] -= take
                            q -= take
                    if q:
                        buys_rest.append([o.price, q])
                elif q < 0:
                    q = -q
                    for lvl in bid_left:
                        if q == 0 or lvl[0] < o.price:
                            break
                        take = min(q, lvl[1])
                        if take:
                            fills.append((lvl[0], -take, "book"))
                            lvl[1] -= take
                            q -= take
                    if q:
                        sells_rest.append([o.price, q])
            # resting orders against the recorded taker flow, best-priced order first
            if sells_rest:
                sells_rest.sort()
                pool = [pr for pr in prints if pr[2] == 1]
                for order in sells_rest:
                    for pr in pool:
                        if pr[1] <= 0:
                            continue
                        if pr[0] > order[0] or (with_tie and pr[0] == order[0]):
                            key = (sym, -1)
                            avail = pr[1] * share + carry[key]
                            take = min(order[1], int(avail))
                            carry[key] = avail - take if take < order[1] else 0.0
                            eligible[sym] += pr[1]
                            if take > 0:
                                fills.append((order[0], -take, "passive"))
                                order[1] -= take
                                pr[1] -= take
                        if order[1] == 0:
                            break
            if buys_rest:
                buys_rest.sort(reverse=True)
                pool = [pr for pr in prints if pr[2] == -1]
                for order in buys_rest:
                    for pr in pool:
                        if pr[1] <= 0:
                            continue
                        if pr[0] < order[0] or (with_tie and pr[0] == order[0]):
                            key = (sym, 1)
                            avail = pr[1] * share + carry[key]
                            take = min(order[1], int(avail))
                            carry[key] = avail - take if take < order[1] else 0.0
                            eligible[sym] += pr[1]
                            if take > 0:
                                fills.append((order[0], take, "passive"))
                                order[1] -= take
                                pr[1] -= take
                        if order[1] == 0:
                            break
            if hide_own:
                left[sym] = [(pr[0], pr[1]) for pr in every if pr[1] > 0]
            for px, q, how in fills:
                position[sym] += q
                cash[sym] -= px * q
                volume[sym] += abs(q)
                nfills[sym] += 1
                if how == "passive":
                    passive_vol[sym] += abs(q)
                else:
                    taker_vol[sym] += abs(q)
                own_now.setdefault(sym, []).append(
                    dm.Trade(sym, px, abs(q), "SUBMISSION" if q > 0 else "", "" if q > 0 else "SUBMISSION", ts))
                if fills_out is not None:
                    fills_log.append((ts, sym, q, px, how))
        own_prev = own_now
        market_prev = {s: [dm.Trade(s, p, q, b, se, ts) for p, q, b, se in lst] for s, lst in ticks_trades.items()}
        for s, lst in left.items():  # the exchange lists our fills under own_trades only
            market_prev[s] = [dm.Trade(s, p, q, "", "", ts) for p, q in lst]

    pnl = {s: cash[s] + position[s] * last_mid.get(s, 0.0) for s in set(cash) | set(position)}
    if fills_out is not None:
        with open(fills_out, "w", newline="") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["timestamp", "product", "quantity", "price", "how"])
            w.writerows(fills_log)
    cpu.sort()
    return {
        "day": day,
        "pnl": sum(pnl.values()),
        "by_product": {s: {"pnl": round(pnl[s], 2), "position": position[s], "volume": volume[s],
                           "fills": nfills[s], "passive": passive_vol[s], "taker": taker_vol[s],
                           "eligible": eligible[s]} for s in sorted(pnl)},
        "rejected": rejected,
        "errors": errors,
        "cpu_us_mean": 1e6 * sum(cpu) / max(1, len(cpu)),
        "cpu_us_p99": 1e6 * cpu[int(0.99 * (len(cpu) - 1))] if cpu else 0.0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trader")
    ap.add_argument("prices")
    ap.add_argument("trades")
    ap.add_argument("obs")
    ap.add_argument("--datamodel", required=True, help="directory holding datamodel.py")
    ap.add_argument("--ties", choices=("us", "others"), default="us")
    ap.add_argument("--share", type=float, default=1.0, help="fraction of each eligible print we may fill")
    ap.add_argument("--exclude", default="", help="comma-separated symbols hidden from the trader's listings")
    ap.add_argument("--fills")
    ap.add_argument("--no-touch", action="store_true", help="prints at or past the recorded touch cannot fill us")
    ap.add_argument("--hide-own", action="store_true",
                    help="drop the quantity that filled us from the next tick's market_trades, as the exchange does")
    args = ap.parse_args()
    res = run(args.trader, args.prices, args.trades, args.obs, args.datamodel, args.ties, args.share,
              tuple(s for s in args.exclude.split(",") if s), args.fills, not args.no_touch, args.hide_own)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
