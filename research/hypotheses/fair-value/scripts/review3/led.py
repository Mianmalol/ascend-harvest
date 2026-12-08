"""Unit checks of a player-led position: the tally takes over, fades, and the position goes back to where it stood."""
import importlib.util, sys
import os
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
s = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py"); dm = importlib.util.module_from_spec(s); s.loader.exec_module(dm); sys.modules["datamodel"] = dm
s = importlib.util.spec_from_file_location("tut", os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."), "strategies", "forward-test", "harvest_listen_v1.py")); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
B = "VEGGIE_BASKET"
def mk():
    tr = T.Trader()
    L = {c: dm.Listing(c, c, "SEASHELLS") for c in ("CARROT", "POTATO", "BROCCOLI", B)}
    return tr, L
def tick(tr, L, i, pos, own=None):
    depths = {}
    for s_, m in (("CARROT", 900), ("POTATO", 550), ("BROCCOLI", 2500), (B, 6500)):
        d = dm.OrderDepth(); d.buy_orders = {m - 3: 20}; d.sell_orders = {m + 3: -20}; depths[s_] = d
    st = dm.TradingState("", i * 100, L, depths, {s_: (own or {}).get(s_, []) for s_ in L}, {}, {k: v for k, v in pos.items() if v}, dm.Observation({"day": 38}, {}))
    return tr.run(st)[0]
def scenario(title, bots_tally, player_tally, p0, n=8, bots_last=None, fill=True):
    tr, L = mk(); pos = {B: p0}
    tick(tr, L, 0, pos); tr.live = True
    tr.X[3] = bots_tally                    # B45's basket tally (first voice, column 3)
    tr.X[tr.pbase + 3] = player_tally
    out = []
    for i in range(1, n + 1):
        res = tick(tr, L, i, pos)
        o = res[B]
        if fill:
            for od in o:                    # takes fill in full; quotes do not
                if od.price in (6503, 6497): pos[B] += od.quantity
        out.append(f"t{i}: side {tr.side[3]:2d} led {int(3 in tr.led)} pos {pos[B]:3d} orders {[(x.price, x.quantity) for x in o]}")
    print(title); print("   " + "\n   ".join(out))
scenario("1. bots +1.0, followed player -0.8 (sum +0.2, inside THR), flat position", 1.0, -0.8, 0)
scenario("2. bots silent, position drifted to -10, player's tally -0.45 (inside THR, never led): nothing is taken", 0.0, -0.45, -10, n=5)
tr, L = mk(); pos = {B: -10}; tick(tr, L, 0, pos); tr.live = True; tr.X[tr.pbase + 3] = -0.9
print("3. bots silent; position -10 by drift; a followed player leads short, then fades: the position returns to about -10")
for i in range(1, 140):
    res = tick(tr, L, i, pos)
    for od in res[B]:
        if od.price in (6503, 6497): pos[B] += od.quantity
    if i in (1, 2, 3, 84, 85, 86, 87, 88, 89, 90, 139): print(f"   t{i}: side {tr.side[3]:2d} led {int(3 in tr.led)} tally {tr.X[tr.pbase+3]:+.3f} pos {pos[B]:3d}")
