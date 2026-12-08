"""Review 5 (section 22): three made-up situations fed to the exit variant itself, tick by tick, to see what the code
does where the recorded days never go. No recorded data is used and nothing here is a result of the study.

usage: edge_cases.py

A  going flat with one contract that cannot be sold (its bid side is empty): does the group stay "going flat", and
   what happens to the other contract of the group meanwhile?
B  after an exit: are lots that arrive later left alone until a new side is set, and does a second exit fire?
C  with a switch on, can a take made while going flat add to a position or cross zero? (No jump rule here.)

To keep the runs short the futures voice is given a half-life of 8 ticks; nothing else is changed.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = "/home/user/data/raw/round_3/round_3"
VARIANT = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test", "harvest_listen_v1_exit.py")

spec = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py")
dm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dm)
sys.modules["datamodel"] = dm


def trader(**over):
    spec = importlib.util.spec_from_file_location("variant_under_test", VARIANT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for k, v in over.items():
        assert hasattr(mod, k), k
        setattr(mod, k, v)
    return mod.Trader()


SYMS = {"CARROT": (None, None, None), "CARROT_F40": ("CARROT", "future", 40), "CARROT_F43": ("CARROT", "future", 43)}
LISTINGS = {s: dm.Listing(s, s, "SEASHELLS", u, k, None, e) for s, (u, k, e) in SYMS.items()}
LIMIT = {"CARROT": 80, "CARROT_F40": 30, "CARROT_F43": 30}


def play(tr, ticks, fills_in=None, no_bid=None, size=50):
    """Feed `ticks` states. fills_in: {tick: [(symbol, name, +1 the bot buys from us / -1 it sells to us)]}, placed one
    tick inside the quote. no_bid: {symbol: range of ticks with an empty bid side}. Takes fill in full; resting quotes
    fill only when fills_in says so. Returns [(tick, sides, positions, takes)]."""
    pos = dict.fromkeys(SYMS, 0)
    own, out = {}, []
    for t in range(ticks):
        depths = {}
        for s in SYMS:
            d = dm.OrderDepth()
            d.buy_orders = {} if no_bid and t in no_bid.get(s, ()) else {1000: size}
            d.sell_orders = {1010: -size}
            depths[s] = d
        st = dm.TradingState("", t * 100, LISTINGS, depths, own, {}, dict(pos), dm.Observation({"day": 37}, {}))
        res = tr.run(st)[0]
        own, takes = {}, {}
        for s, orders in res.items():
            buys = sum(o.quantity for o in orders if o.quantity > 0)
            sells = -sum(o.quantity for o in orders if o.quantity < 0)
            assert pos[s] + buys <= LIMIT[s] and pos[s] - sells >= -LIMIT[s], "an order set the exchange would refuse"
            for o in orders:
                if o.quantity > 0 and depths[s].sell_orders and o.price >= 1010:
                    pos[s] += o.quantity
                    takes[s] = takes.get(s, 0) + o.quantity
                    own.setdefault(s, []).append(dm.Trade(s, 1010, o.quantity, "SUBMISSION", "BOOK", t * 100))
                elif o.quantity < 0 and depths[s].buy_orders and o.price <= 1000:
                    pos[s] += o.quantity
                    takes[s] = takes.get(s, 0) + o.quantity
                    own.setdefault(s, []).append(dm.Trade(s, 1000, -o.quantity, "BOOK", "SUBMISSION", t * 100))
        hit = set()
        for s, name, sd in (fills_in or {}).get(t, ()):
            rest = [o for o in res.get(s, ()) if o.quantity < 0 and o.price == 1009] if sd > 0 else \
                   [o for o in res.get(s, ()) if o.quantity > 0 and o.price == 1001]
            if rest and (s, sd) not in hit:                         # a one-lot quote fills once a tick
                hit.add((s, sd))
                pos[s] -= sd
                own.setdefault(s, []).append(dm.Trade(s, rest[0].price, 1, name if sd > 0 else "SUBMISSION", "SUBMISSION" if sd > 0 else name, t * 100))
        out.append((t, list(tr.side), dict(pos), takes))
    return out


def show(rows, pick):
    for t, side, pos, takes in rows:
        if t in pick:
            print(f"   tick {t:3d}: futures side {side[4]:2d}; positions F40 {pos['CARROT_F40']:3d}, F43 {pos['CARROT_F43']:3d}; takes this tick {takes or '-'}")


if __name__ == "__main__":
    fast = {"B47": (1.0, 8)}

    print("A. going flat while CARROT_F43 has no bid from tick 12 to tick 59, and B66 (not trusted) sells us one lot of F40 a tick")
    tr = trader(OUT=1, FUT_VOICES=fast)
    fills = {0: [("CARROT_F40", "B47", 1)]}
    fills.update({t: [("CARROT_F40", "B66", -1)] for t in range(14, 60)})
    rows = play(tr, 70, fills, no_bid={"CARROT_F43": range(12, 60)})
    show(rows, (1, 2, 11, 12, 13, 16, 17, 20, 40, 59, 60, 61, 64, 69))
    in3 = [r for r in rows if r[1][4] == 3]
    extra = sum(-r[3].get("CARROT_F40", 0) for r in in3[1:] if r[3].get("CARROT_F40", 0) < 0)
    print(f"   going flat for {len(in3)} ticks ({in3[0][0]} to {in3[-1][0]}); F40 was sold back to zero {sum(1 for r in in3[1:] if r[3].get('CARROT_F40', 0) < 0)} more times "
          f"({extra} lots) after its first flattening, while F43 could not be sold")

    print("\nB. after an exit, B66 sells us one lot of F40 a tick for 20 ticks; no trusted fill")
    tr = trader(OUT=1, FUT_VOICES=fast)
    fills = {0: [("CARROT_F40", "B47", 1)]}
    fills.update({t: [("CARROT_F40", "B66", -1)] for t in range(30, 50)})
    rows = play(tr, 60, fills)
    show(rows, (2, 11, 12, 13, 16, 29, 35, 49, 59))
    n3 = sum(1 for a, b in zip(rows, rows[1:]) if a[1][4] != 3 and b[1][4] == 3)
    after = [r for r in rows if r[0] >= 20]
    print(f"   times sent flat: {n3}; takes in the futures after tick 20: {sum(abs(v) for r in after for v in r[3].values())} lots; F40 at the end: {rows[-1][2]['CARROT_F40']}")

    print("\nC. 400 random sequences (a switch on): does a take made while going flat ever add to a position or cross zero?")
    import random
    bad = spells = sent = 0
    for seed in range(400):
        rnd = random.Random(seed)
        kw = dict(FUT_VOICES=fast)
        kw.update(rnd.choice([dict(OUT=1), dict(OUT=1 / 2), dict(OUT=1 / 8), dict(CLOCK=5), dict(CLOCK=20), dict(OUT=1 / 4, CLOCK=10)]))
        tr = trader(**kw)
        fills = {}
        for t in range(120):
            if rnd.random() < 0.08:
                fills.setdefault(t, []).append((rnd.choice(["CARROT_F40", "CARROT_F43"]), "B47", rnd.choice([1, -1])))
            if rnd.random() < 0.5:
                fills.setdefault(t, []).append((rnd.choice(["CARROT_F40", "CARROT_F43"]), "B66", rnd.choice([1, -1])))
        rows = play(tr, 120, fills, size=rnd.choice([3, 10, 50]))
        prev = dict.fromkeys(SYMS, 0)
        was3 = False
        for t, side, pos, takes in rows:
            sent += side[4] == 3 and not was3
            was3 = side[4] == 3
            if side[4] == 3:
                spells += 1
                for s, q in takes.items():
                    p = prev[s]
                    if s != "CARROT" and (p == 0 or q * p > 0 or abs(q) > abs(p)):
                        bad += 1
            prev = pos
    print(f"   times sent flat {sent}; ticks spent going flat {spells}; takes that added or crossed zero {bad}")
