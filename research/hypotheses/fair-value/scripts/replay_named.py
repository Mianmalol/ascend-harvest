"""Section 18, check H1: run a real trader file on a recorded day and feed it named fills. Not the exchange engine.

usage: replay_named.py TRADER.py [--days 22-36] [--set "NAME=python expression" ...] [--out FILE.csv] [--fills DIR]
       HARVEST_ROUND3 (default /home/user/data/raw/round_3/round_3) holds the exchange's price and observation files
       and datamodel.py; HARVEST_DAY37 (default /home/user/data/raw/day37) the Day 37 files and HARVEST_DAY38
       (default /home/user/data/raw/day38) the Day 38 files; HARVEST_NPZ, HARVEST_FILLS as in follow.py.

Section 15b's assumptions, applied to the trader's own orders:
  books    the recorded bot-only book of each tick (three levels); nothing reacts to us.
  limit    if position + all buys, or position - all sells, could pass the limit, every order of that product is refused.
  takes    an order at or through the bots' quote fills against the displayed levels up to its price.
  ears     every fill of that day's saved official run (follow.ears) is a taker arriving on that side at that price. It
           fills one of our resting lots when our price is at least as good for the taker, at our price, one lot per
           arrival and at most our resting size. The trader sees the fill, with the taker's name, on the next tick.
           Days 37 and 38 (live): the arrivals are our own live fills on resting quotes (takes of ours removed), names
           as recorded. Day 38 has no close marks here, so its futures are valued at the closing mid.
  P&L      cash + position x the exchange's close mark for futures (close-marks.csv), closing mid otherwise.
"--set" replaces a module constant of the trader before it is instantiated, for the controls and variants.
run(..., probe=obj) calls obj.tick(trader, ts, pos, last_mid, log) after each tick's fills and adds obj.done(...) to
the result; it changes nothing in the replay (section 22's exit study uses it).
"""
import argparse
import importlib.util
import os
import sys
import time
from collections import defaultdict

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                                 # so that it also runs under python -I
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "execution", "player-days"))
import replay  # noqa: E402

import follow  # noqa: E402
from common import RESULTS  # noqa: E402

R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
D37 = os.environ.get("HARVEST_DAY37", "/home/user/data/raw/day37")
LIVE = {37: D37, 38: os.environ.get("HARVEST_DAY38", "/home/user/data/raw/day38"),
        39: os.environ.get("HARVEST_DAY39", "/home/user/data/raw/day39")}     # live days: our own files
TRUSTED = {"spot": ("B45",), "futures": ("B47",)}       # what "heard" counts (test T2)


def arrivals(d):
    """{timestamp: [(product, side, price, name, lots)]}; side +1 = the taker buys from our ask."""
    if d in LIVE:
        o = pd.read_csv(f"{LIVE[d]}/my_trades_day_{d}.csv", sep=";")
        p = pd.read_csv(f"{LIVE[d]}/prices_day_{d}.csv", sep=";", usecols=["timestamp", "product", "bid_price_1", "ask_price_1"])
        o = o.merge(p, left_on=["timestamp", "symbol"], right_on=["timestamp", "product"], how="left")
        we_buy = o.buyer == "SUBMISSION"
        took = (we_buy & (o.price >= o.ask_price_1)) | (~we_buy & (o.price <= o.bid_price_1))
        o = o[~took]
        we_buy = o.buyer == "SUBMISSION"
        rows = zip(o.timestamp, o.symbol, (-1 if b else 1 for b in we_buy), o.price,
                   (s if b else y for b, s, y in zip(we_buy, o.seller, o.buyer)), o.quantity.abs())
    else:
        t, _ = follow.ears(d)
        rows = zip(t["timestamp"], t["product"], t["side"], t["price"], t["counterparty"], t["quantity"].abs())
    out = defaultdict(list)
    for ts, sym, sd, pr, name, q in rows:
        out[int(ts)].append((sym, int(sd), float(pr), str(name), int(q)))
    return out


def family(sym, d):
    m = replay.FUT_RE.match(sym)
    if m:
        return "futures" if int(m.group(2)) > d else "expiring"
    return "options" if replay.OPT_RE.match(sym) else "basket" if sym == "VEGGIE_BASKET" else "spot"


def run(trader_path, d, overrides=(), fills_out=None, loose=False, probe=None):
    dm_spec = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py")
    dm = importlib.util.module_from_spec(dm_spec)
    dm_spec.loader.exec_module(dm)
    sys.modules["datamodel"] = dm
    spec = importlib.util.spec_from_file_location("trader_under_test", trader_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name, expr in overrides:
        assert hasattr(mod, name), name
        setattr(mod, name, eval(expr))
    trader = mod.Trader()
    prices = f"{LIVE[d]}/prices_day_{d}.csv" if d in LIVE else f"{R3}/prices_round_3_day_{d}.csv"
    obs = replay.read_obs(f"{LIVE[d]}/observations_day_{d}.csv" if d in LIVE else f"{R3}/observations_round_3_day_{d}.csv")
    arr = arrivals(d)
    pos, cash, last_mid, limits = defaultdict(int), defaultdict(float), {}, {}
    st = dict(heard=0, ear_fills=0, ear_lots=0, take_lots=0, refused=0, errors=0, self_cross=0, arrivals=0)
    listings, own_prev, cpu, log = None, {}, [], []
    for ts, day, book in replay.read_ticks(prices):
        if listings is None:
            listings = {}
            for sym in book:
                und, kind, strike, exp, lim = replay.contract_terms(sym)
                listings[sym] = dm.Listing(sym, sym, "SEASHELLS", und, kind, strike, exp)
                limits[sym] = lim
        depths = {}
        for sym, (bids, asks) in book.items():
            dep = dm.OrderDepth()
            dep.buy_orders = {p: v for p, v in bids}
            dep.sell_orders = {p: -v for p, v in asks}
            depths[sym] = dep
            if bids and asks:
                last_mid[sym] = (bids[0][0] + asks[0][0]) / 2
        pv = dict(obs.get(ts, {}))
        pv.setdefault("day", day)
        state = dm.TradingState("", ts, listings, depths, own_prev, {}, dict(pos), dm.Observation(pv, {}))
        t0 = time.perf_counter()
        try:
            result = trader.run(state)[0]
        except Exception as exc:
            st["errors"] += 1
            if st["errors"] <= 3:
                print(f"day {d} tick {ts}: {type(exc).__name__}: {exc}", file=sys.stderr)
            result = {}
        cpu.append(time.perf_counter() - t0)
        own_now = {}
        resting = {}
        for sym, orders in (result or {}).items():
            if not orders or sym not in book:
                continue
            lim, p = limits[sym], pos[sym]
            buys = sum(o.quantity for o in orders if o.quantity > 0)
            sells = -sum(o.quantity for o in orders if o.quantity < 0)
            if p + buys > lim or p - sells < -lim:
                st["refused"] += 1
                continue
            bids, asks = book[sym]
            ask_left, bid_left = [list(x) for x in asks], [list(x) for x in bids]
            rest = []
            for o in orders:
                q = o.quantity
                if q > 0:
                    for lvl in ask_left:
                        if q == 0 or lvl[0] > o.price:
                            break
                        n = min(q, lvl[1])
                        if n:
                            lvl[1] -= n; q -= n
                            pos[sym] += n; cash[sym] -= n * lvl[0]; st["take_lots"] += n
                            own_now.setdefault(sym, []).append(dm.Trade(sym, lvl[0], n, "SUBMISSION", "BOOK", ts))
                            log.append((ts, sym, n, lvl[0], "BOOK"))
                    if q:
                        rest.append([o.price, q])
                elif q < 0:
                    q = -q
                    for lvl in bid_left:
                        if q == 0 or lvl[0] < o.price:
                            break
                        n = min(q, lvl[1])
                        if n:
                            lvl[1] -= n; q -= n
                            pos[sym] -= n; cash[sym] += n * lvl[0]; st["take_lots"] += n
                            own_now.setdefault(sym, []).append(dm.Trade(sym, lvl[0], n, "BOOK", "SUBMISSION", ts))
                            log.append((ts, sym, -n, lvl[0], "BOOK"))
                    if q:
                        rest.append([o.price, -q])
            bid_px = [r[0] for r in rest if r[1] > 0]
            ask_px = [r[0] for r in rest if r[1] < 0]
            if bid_px and ask_px and max(bid_px) >= min(ask_px):
                st["self_cross"] += 1
            resting[sym] = rest
        for sym, sd, pr, name, lots in arr.get(ts, ()):
            st["arrivals"] += 1
            rest = resting.get(sym)
            if not rest:
                continue
            if sd > 0:                                   # the taker buys: our lowest ask at or below its price
                cands = sorted((r for r in rest if r[1] < 0 and (loose or r[0] <= pr)), key=lambda r: r[0])
            else:
                cands = sorted((r for r in rest if r[1] > 0 and (loose or r[0] >= pr)), key=lambda r: -r[0])
            if not cands:
                continue
            r = cands[0]
            n = min(1, abs(r[1]), lots)
            r[1] += n if sd > 0 else -n
            if loose:                                    # section 15b exactly: any resting lot fills, at the saved run's price
                r = (pr, r[1])
            pos[sym] -= sd * n
            cash[sym] += sd * n * r[0]
            st["ear_fills"] += 1; st["ear_lots"] += n
            fam = family(sym, d)
            if name in TRUSTED["spot"] and fam in ("spot", "basket") or name in TRUSTED["futures"] and fam in ("futures", "expiring"):
                st["heard"] += 1
            own_now.setdefault(sym, []).append(dm.Trade(sym, r[0], n, name if sd > 0 else "SUBMISSION", "SUBMISSION" if sd > 0 else name, ts))
            log.append((ts, sym, -sd * n, r[0], name))
        own_prev = own_now
        if probe is not None:
            probe.tick(trader, ts, pos, last_mid, log)
    out = dict(day=d, spot=0.0, basket=0.0, futures=0.0, expiring=0.0, options=0.0)
    for sym in sorted(set(cash) | set(pos)):             # a fixed order, so that reruns agree to the last digit
        out[family(sym, d)] += cash[sym] + pos[sym] * follow.MARKS.get((d, sym), last_mid.get(sym, 0.0))
    out["total"] = out["spot"] + out["basket"] + out["futures"]          # comparable with sections 5 to 16
    out["all"] = out["total"] + out["expiring"] + out["options"]
    out.update(st)
    if probe is not None:
        out.update(probe.done(d, pos, last_mid))
    out["cpu_us"] = round(1e6 * sum(cpu) / max(1, len(cpu)), 1)             # mean, as the exchange reports it; local Python
    out["cpu_median_us"] = round(1e6 * sorted(cpu)[len(cpu) // 2], 1) if cpu else 0.0
    if fills_out:
        pd.DataFrame(log, columns=["timestamp", "product", "quantity", "price", "counterparty"]).to_csv(fills_out, sep=";", index=False)
    return out


def _one(job):
    return run(*job)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    ap = argparse.ArgumentParser()
    ap.add_argument("trader")
    ap.add_argument("--days", default="22-36")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--out")
    ap.add_argument("--fills")
    ap.add_argument("--loose", action="store_true", help="an arrival fills any resting lot on that side at the saved run's price (decomposition only)")
    a = ap.parse_args()
    lo, _, hi = a.days.partition("-")
    days = range(int(lo), int(hi or lo) + 1)
    over = tuple(tuple(x.split("=", 1)) for x in a.set)
    if a.fills:
        os.makedirs(a.fills, exist_ok=True)
    jobs = [(a.trader, d, over, f"{a.fills}/day_{d}.csv" if a.fills else None, a.loose) for d in days]
    with ProcessPoolExecutor(min(8, len(jobs))) as ex:
        R = pd.DataFrame(list(ex.map(_one, jobs))).set_index("day").round(1)
    pd.set_option("display.width", 250)
    print(R.to_string())
    for name, sl in (("22-29", slice(22, 29)), ("30-36", slice(30, 36))):
        g = R.loc[sl]
        if len(g):
            print(f"days {name}: total {g.total.mean():,.0f} a day (all {g['all'].mean():,.0f}), positive {int((g.total > 0).sum())} of {len(g)}, "
                  f"heard {g.heard.mean():.0f}, refused {int(g.refused.sum())}, errors {int(g.errors.sum())}, cpu {g.cpu_us.mean():.1f} us")
    if a.out:
        R.to_csv(a.out)
