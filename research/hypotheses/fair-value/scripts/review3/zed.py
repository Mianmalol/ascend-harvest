"""Closed-loop synthetic day: a player 'Zed' sells one lot to our basket bid before each fall. Does the trader score, follow and release?"""
import importlib.util, sys
import os
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
s = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py"); dm = importlib.util.module_from_spec(s); s.loader.exec_module(dm); sys.modules["datamodel"] = dm
s = importlib.util.spec_from_file_location("tut", os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."), "strategies", "forward-test", "harvest_listen_v1.py")); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
B = "VEGGIE_BASKET"

def run(n_ticks=8000, period=400, fills_at=(0, 10, 20), drop=18, b45_long_at=None, zed_stops_after=None, zed_wrong_after=None, name="Zed", verbose=True, extra=None, half=3):
    for k, v in (extra or {}).items(): setattr(T, k, v)
    tr = T.Trader()
    L = {c: dm.Listing(c, c, "SEASHELLS") for c in ("CARROT", "POTATO", "BROCCOLI", B)}
    lim = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, B: 30}
    mid = {"CARROT": 900, "POTATO": 550, "BROCCOLI": 2500, B: 6500}
    pos = {s_: 0 for s_ in L}; cash = 0.0
    own_prev, events, viol = {}, [], []
    path = []
    for i in range(n_ticks):
        ts = i * 100
        ep, off = divmod(i - 200, period)
        active = i >= 200 and (zed_stops_after is None or ep < zed_stops_after)
        wrong = zed_wrong_after is not None and ep >= zed_wrong_after
        # the basket falls by `drop` between offsets 25 and 75 of each episode, and climbs back between 250 and 300
        if i >= 200 and (zed_stops_after is None or ep < zed_stops_after + 0):
            step = drop / 50
            if 25 <= off < 75: mid[B] -= step * (-1 if wrong else 1)
            if 250 <= off < 300: mid[B] += step * (-1 if wrong else 1)
        depths = {}
        for s_ in L:
            m = round(mid[s_]); d = dm.OrderDepth(); d.buy_orders = {m - half: 20, m - half - 2: 30}; d.sell_orders = {m + half: -20, m + half + 2: -30}; depths[s_] = d
        state = dm.TradingState("", ts, L, depths, {s_: own_prev.get(s_, []) for s_ in L}, {}, {k: v for k, v in pos.items() if v}, dm.Observation({"day": 38}, {}))
        res = tr.run(state)[0]
        own_now = {}
        for s_, orders in res.items():
            if not orders: continue
            p = pos[s_]; d = depths[s_]; bb, ba = max(d.buy_orders), min(d.sell_orders)
            buys = sum(o.quantity for o in orders if o.quantity > 0); sells = -sum(o.quantity for o in orders if o.quantity < 0)
            if p + buys > lim[s_] or p - sells < -lim[s_]: viol.append((i, s_, "limit", p, orders)); continue
            bp = [o.price for o in orders if o.quantity > 0]; sp = [o.price for o in orders if o.quantity < 0]
            if bp and sp and max(bp) >= min(sp): viol.append((i, s_, "selfcross", p, orders))
            for o in orders:
                if o.quantity > 0 and o.price >= ba:
                    q = min(o.quantity, -d.sell_orders[ba]); pos[s_] += q; cash -= q * ba
                    own_now.setdefault(s_, []).append(dm.Trade(s_, ba, q, "SUBMISSION", "B02", ts))
                elif o.quantity < 0 and o.price <= bb:
                    q = min(-o.quantity, d.buy_orders[bb]); pos[s_] -= q; cash += q * bb
                    own_now.setdefault(s_, []).append(dm.Trade(s_, bb, q, "B02", "SUBMISSION", ts))
            # arrivals on resting quotes
            if s_ == B:
                if active and off in fills_at:
                    bids = [o for o in orders if o.quantity > 0 and o.price < ba]
                    if bids:
                        o = max(bids, key=lambda o: o.price); pos[s_] += 1; cash -= o.price
                        own_now.setdefault(s_, []).append(dm.Trade(s_, o.price, 1, "SUBMISSION", name, ts)); events.append((i, "zed sold to us", o.price))
                    else:
                        events.append((i, "zed found no bid", None))
                if b45_long_at is not None and i in b45_long_at:
                    asks = [o for o in orders if o.quantity < 0 and o.price > bb]
                    if asks:
                        o = min(asks, key=lambda o: o.price); pos[s_] -= 1; cash += o.price
                        own_now.setdefault(s_, []).append(dm.Trade(s_, o.price, 1, "B45", "SUBMISSION", ts)); events.append((i, "B45 bought from us", o.price))
        own_prev = own_now
        role = tr.roles.get(name)
        card = role[1].get(1) if role and role[0] == 3 else None
        path.append((i, pos[B], tr.side[3], 0, 3 in tr.led, tr.X[tr.pbase + 3], bool(card and card[7]), tuple(card[:4]) if card else None, tr.lo[tr.ix[B]], tr.hi[tr.ix[B]]))
    pnl = cash + sum(pos[s_] * mid[s_] for s_ in L)
    return path, events, viol, pnl, tr

def show(path, events, viol, pnl, tr, name="Zed", every=None):
    last = None
    first_follow = next((p[0] for p in path if p[6]), None)
    print("  first followed at tick", first_follow, "| limit/self-cross problems:", len(viol), viol[:2], "| pnl", round(pnl))
    for p in path:
        key = (p[2], p[3], p[4], p[6], p[8], p[9])
        if key != last:
            print(f"   tick {p[0]:5d} pos {p[1]:4d} side {p[2]:2d} bots {p[3]:2d} led {p[4]!s:5} tally {p[5]:+.3f} followed {p[6]!s:5} card(e,s1,s2,n) {tuple(round(x,2) for x in p[7]) if p[7] else None} band [{p[8]},{p[9]}]")
            last = key
    return first_follow

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "a"
    if which == "a":
        print("A. Zed alone, bots silent: 3 sells per episode, fall of 18 (6 half-spreads at fill 1), every 400 ticks")
        path, ev, viol, pnl, tr = run(n_ticks=6500)
        ff = show(path, ev, viol, pnl, tr)
        # after following: per-episode minimum position and the position 300 ticks into the episode
        print("  zed events (first 8):", ev[:8], " missing-bid events:", sum(1 for e in ev if e[1] == 'zed found no bid'))
        for ep in range(8, 16):
            a = 200 + ep * 400
            seg = path[a:a + 400]
            if seg: print(f"   episode {ep}: pos at +0 {seg[0][1]}, min pos {min(s[1] for s in seg)}, pos at +150 {seg[150][1]}, at +399 {seg[-1][1]}, led at +399 {seg[-1][4]}, side at +399 {seg[-1][2]}")
    if which == "b":
        print("B. B45 buys the basket ask twice at ticks 150,160 (bots' side +1, position long), then Zed as in A")
        path, ev, viol, pnl, tr = run(n_ticks=6500, b45_long_at=(150, 160))
        show(path, ev, viol, pnl, tr)
        for ep in range(9, 14):
            a = 200 + ep * 400; seg = path[a:a + 400]
            print(f"   episode {ep}: pos at +0 {seg[0][1]}, min pos {min(s[1] for s in seg)}, pos at +150 {seg[150][1]}, at +399 {seg[-1][1]}, led at +399 {seg[-1][4]}, side at +399 {seg[-1][2]}")
    if which == "c":
        print("C. Zed followed, then stops for good after episode 12: is the position released?")
        path, ev, viol, pnl, tr = run(n_ticks=7000, zed_stops_after=12)
        show(path, ev, viol, pnl, tr)
        print("   final:", path[-1])
    if which == "d":
        print("D. Zed right for 12 episodes, then wrong: when is it dropped?")
        path, ev, viol, pnl, tr = run(n_ticks=12000, zed_wrong_after=12)
        show(path, ev, viol, pnl, tr)
        print("   final:", path[-1])
    if which == "e":
        print("E. bot day check: same flow but the name is a bot code B77 and SCORE_BOTS False")
        path, ev, viol, pnl, tr = run(n_ticks=6500, name="B77")
        print("   roles", {k: v[0] for k, v in tr.roles.items()}, "live", tr.live, "due", len(tr.due), "max |pos|", max(abs(p[1]) for p in path), "sides ever nonzero", any(p[2] for p in path))
