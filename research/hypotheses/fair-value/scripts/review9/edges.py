"""Review 9, item 1: the edges of the wait, on a made-up book fed straight to the candidate's follow step.

usage: edges.py            (HARVEST_ROUND3 holds datamodel.py)
Each case prints, per tick, T for a take, w for a skipped (waiting) tick, . for no take wanted, x for no orders at all,
then what the reviewer expected from the text of section 27. A mismatch prints FAIL and the script exits 1.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.environ.get("HARVEST_ROUND3", "/home/user/data/raw/round_3/round_3")
s = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py")
dm = importlib.util.module_from_spec(s)
s.loader.exec_module(dm)
sys.modules["datamodel"] = dm
s = importlib.util.spec_from_file_location("cand", os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_patient.py"))
T = importlib.util.module_from_spec(s)
s.loader.exec_module(T)

SYMS = ["CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET", "CARROT_F45", "CARROT_F30"]


def listings():
    out = {}
    for sym in SYMS:
        if "_F" in sym:
            out[sym] = dm.Listing(sym, sym, "SEASHELLS", "CARROT", "future", None, int(sym[-2:]))
        else:
            out[sym] = dm.Listing(sym, sym, "SEASHELLS")
    return out


def depth(kind):
    d = dm.OrderDepth()
    if kind == "dear":            # fv 1000, cost of a buy 4, of a sell 4: above every spot CUT but the basket's
        d.buy_orders, d.sell_orders = {996: 10, 994: 30}, {1004: -10, 1006: -30}
    elif kind == "cheap":         # cost 1
        d.buy_orders, d.sell_orders = {999: 10, 997: 30}, {1001: -10, 1003: -30}
    elif kind == "one":           # the two bid layers on one price
        d.buy_orders, d.sell_orders = {996: 40}, {1004: -10, 1006: -30}
    elif kind == "crossed":
        d.buy_orders, d.sell_orders = {1004: 10}, {1004: -10}
    elif kind == "noask":
        d.buy_orders, d.sell_orders = {996: 10, 994: 30}, {}
    return d


def play(script, sym="CARROT", day=30, limit_check=True):
    """script: per tick (book kind, position, side) or None for a tick on which the follow step is not called."""
    tr = T.Trader()
    tr._plan(listings(), day)
    k, out = tr.ix[sym], ""
    L, g = tr.lim[k], tr.grp[k]
    for t, step in enumerate(script):
        tr.t = t
        if step is None:
            out += "."
            continue
        kind, p, side = step
        if g < 7:
            tr.side[g] = side
        d = depth(kind)
        bb, ba = (max(d.buy_orders), min(d.sell_orders)) if d.buy_orders and d.sell_orders else (0, 0)
        q = tr._quotes(k, bb, ba) if ba > bb else []
        orders = tr._act(k, p, bb, ba, d, q)
        buys = sum(o.quantity for o in orders if o.quantity > 0)
        sells = -sum(o.quantity for o in orders if o.quantity < 0)
        assert not limit_check or (p + buys <= L and p - sells >= -L), ("limit", t, p, orders)
        bp, ap = [o.price for o in orders if o.quantity > 0], [o.price for o in orders if o.quantity < 0]
        assert not (bp and ap and max(bp) >= min(ap)), ("cross", t, orders)
        take = [o for o in orders if o.price in (bb, ba)]
        if take:
            assert abs(take[0].quantity) <= abs((d.sell_orders if take[0].quantity > 0 else d.buy_orders)[take[0].price]), "more than the size shown"
            out += "T" if take[0].quantity > 0 else "S"
        elif not orders:
            out += "x"
        else:
            assert len(orders) == 2 and sorted(o.quantity for o in orders) == [-1, 1], ("a waiting tick sends both one-lot quotes", orders)
            out += "w"
    return out


fails = 0


def case(name, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {got}" + ("" if ok else f"   expected {want}"))


B, S = 1, -1
case("dear every tick, buying: 5 waits then a take every tick", play([("dear", 0, B)] * 12), "wwwwwTTTTTTT")
case("a cheap tick ends the wait at once, and a dear tick after it still waits (the run is 3 ticks old)", play([("dear", 0, B)] * 2 + [("cheap", 0, B)] + [("dear", 0, B)] * 4), "wwTwwTT")
case("selling", play([("dear", 0, S)] * 7), "wwwwwSS")
case("direction flips on tick 3: a new run of 5", play([("dear", 0, B)] * 3 + [("dear", 0, S)] * 7), "wwwwwwwwSS")
case("follow step not called on tick 3 (inside the band): a new run", play([("dear", 0, B)] * 3 + [None] + [("dear", 0, B)] * 7), "www.wwwwwTT")
case("one level on a side takes at once; the clock keeps running", play([("dear", 0, B)] * 2 + [("one", 0, B)] + [("dear", 0, B)] * 4), "wwTwwTT")
case("a crossed book sends nothing and restarts the clock", play([("dear", 0, B)] * 4 + [("crossed", 0, B)] + [("dear", 0, B)] * 7), "wwwwxwwwwwTT")
case("a one-sided book sends nothing and restarts the clock", play([("dear", 0, B)] * 4 + [("noask", 0, B)] + [("dear", 0, B)] * 6), "wwwwxwwwwwT")
case("the lot handed back at the long limit never waits (CARROT limit 80)", play([("dear", 80, B)] * 3), "SSS")
case("... nor at the short limit", play([("dear", -80, S)] * 3), "TTT")
case("one lot short of the limit, side long: nothing to take", play([("dear", 79, B)] * 2), "ww")   # both quotes, no take: reads as w
case("going home (side 2, home 0) from +10 waits like a build", play([("dear", 10, 2)] * 7), "wwwwwSS")
case("the basket's CUT is 6: a cost of 4 is not dear", play([("dear", 0, B)] * 3, sym="VEGGIE_BASKET"), "TTT")
case("a live future waits", play([("dear", 0, B)] * 7, sym="CARROT_F45"), "wwwwwTT")
case("a future expiring today is only handed back at the limit", play([("dear", 30, B)] * 2 + [("dear", 5, B)] * 2, sym="CARROT_F30"), "SSww")
# a new day: the same Trader object, tick 0 -> _plan runs again and the run is forgotten
tr = T.Trader()
tr._plan(listings(), 30)
tr.want[0] = (9999, 9996, 1)
tr._plan(listings(), 31)
case("a new day forgets the run", str(tr.want[0]), str((-9, 0, 0)))
print("PATIENT", T.PATIENT, "CUT", T.CUT)
sys.exit(1 if fails else 0)
