"""Review 6 (section 23): made-up situations fed to the slow-exit candidate itself, tick by tick, to see what the
code does where the recorded days rarely or never go. No recorded data is used; nothing here is a result of the study.

usage: edge_cases.py [--fuzz N]

A  E1: going flat while one futures contract has no bid; an untrusted bot keeps selling us the other contract.
B  E2: a B33 jump while BROCCOLI and the basket are going flat.
B2 E2: a jump while BROCCOLI's futures are going flat, one contract stuck and the other freed and drifted.
C  E3: a followed player turns a lapsed CARROT side and fades once the lapsed side's exit is due.
C2 E3 must not fire: the player fades before the exit is due; and the player arrives after the exit is done.
C3 a followed player takes over a group that is going flat, then fades.
D  a new day (timestamp 0) starts while a group is going flat.
E  a single product with no bid for 100 ticks while going flat (FLAT_MAX).
F  random sequences: (i) the candidate with OUT = 0 sends the entry's orders, tick for tick; (ii) with OUT on,
   invariants of the flat set, the bands, the takes and the exchange's limit rule.

To keep runs short the voices are given half-lives of 8 ticks, and in C a followed player's fade is 10 ticks; a
followed player is made by writing a scored card into the trader after tick 0 (as _heard would make it).
"""
import argparse
import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = "/home/user/data/raw/round_3/round_3"
FT = os.path.join(HERE, "..", "..", "..", "..", "..", "strategies", "forward-test")
FILES = {"cand": "harvest_listen_v1_slowexit.py", "var": "harvest_listen_v1_exit.py", "entry": "harvest_listen_v1_jump.py"}

spec = importlib.util.spec_from_file_location("datamodel", f"{R3}/datamodel.py")
dm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dm)
sys.modules["datamodel"] = dm

SYMS = {  # symbol: (underlying, kind, expiry, limit, base price)
    "CARROT": (None, None, None, 80, 1000),
    "BROCCOLI": (None, None, None, 40, 2000),
    "VEGGIE_BASKET": (None, None, None, 30, 6500),
    "CARROT_F40": ("CARROT", "future", 40, 30, 1100),
    "CARROT_F43": ("CARROT", "future", 43, 30, 1200),
    "BROCCOLI_F40": ("BROCCOLI", "future", 40, 15, 2100),
    "BROCCOLI_F43": ("BROCCOLI", "future", 43, 15, 2200),
}
LISTINGS = {s: dm.Listing(s, s, "SEASHELLS", u, k, None, e) for s, (u, k, e, _, _) in SYMS.items()}
LIMIT = {s: v[3] for s, v in SYMS.items()}
FAST = dict(VOICES={"B45": (1.0, 8), "B16": (1.0, 8)}, FUT_VOICES={"B47": (1.0, 8)})


def trader(which, **over):
    spec = importlib.util.spec_from_file_location(f"t_{which}", os.path.join(FT, FILES[which]))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for k, v in over.items():
        assert hasattr(mod, k), k
        setattr(mod, k, v)
    tr = mod.Trader()
    tr._mod = mod
    return tr


def line_of(tr, text, after=None):
    """Line number in the trader's file of the first line containing text (after the line containing `after`)."""
    with open(type(tr)._aim.__code__.co_filename) as f:
        lines = f.read().splitlines()
    start = 0
    if after:
        start = next(i for i, x in enumerate(lines) if after in x)
    return next(i + 1 for i in range(start, len(lines)) if text in lines[i])


def follow(tr, name, fam):
    """Make `name` a followed player of family fam (0 crops, 1 basket, 2 futures), as _heard and _score would."""
    tr.roles[name] = (3, {fam: [30, 90.0, 400.0, 30, 0.0, -10 ** 9, 5, True]}, name)
    tr.live = True


def play(tr, ticks, script=None, size=50, day=37, t0=0, pos=None, base=None, players=()):
    """Feed ticks to tr. script(t) -> dict(fills=[(sym, name, sd)], nobid=set, noask=set, shift={sym: d}).
    sd=+1: the taker buys from our ask. Resting quotes fill one lot per arrival at our price, if inside the book.
    Takes fill against two levels of `size` lots each. The exchange's limit rule refuses all of a product's orders
    when all buys or all sells could pass the limit. Returns rows and the final positions."""
    pos = dict.fromkeys(SYMS, 0) if pos is None else dict(pos)
    base = {s: v[4] for s, v in SYMS.items()} if base is None else base
    own, rows = {}, []
    jumps = []
    if not hasattr(tr, "_wrapped"):
        orig = tr._jump

        def _jump(*a, **k):
            jumps.append(tr.t if hasattr(tr, "t") else None)
            return orig(*a, **k)
        tr._jump = _jump
        tr._wrapped = True
        tr._jumps = jumps
    for t in range(t0, t0 + ticks):
        sc = (script(t) if script else None) or {}
        for s, d in sc.get("shift", {}).items():
            base[s] += d
        depths = {}
        for s in SYMS:
            d = dm.OrderDepth()
            b = base[s]
            d.buy_orders = {} if s in sc.get("nobid", ()) else {b: size, b - 1: size}
            d.sell_orders = {} if s in sc.get("noask", ()) else {b + 10: -size, b + 11: -size}
            depths[s] = d
        st = dm.TradingState("", t * 100, LISTINGS, depths, own, {}, dict(pos), dm.Observation({"day": day}, {}))
        if t == t0 + 1:
            for name, fam in players:
                follow(tr, name, fam)
        res = tr.run(st)[0]
        own, takes, refused, orders = {}, {}, [], {}
        resting = {}
        for s, ol in res.items():
            orders[s] = sorted((o.price, o.quantity) for o in ol)
            buys = sum(o.quantity for o in ol if o.quantity > 0)
            sells = -sum(o.quantity for o in ol if o.quantity < 0)
            if pos[s] + buys > LIMIT[s] or pos[s] - sells < -LIMIT[s]:
                refused.append(s)
                continue
            asks = sorted(depths[s].sell_orders.items())
            bids = sorted(depths[s].buy_orders.items(), reverse=True)
            rest = []
            for o in ol:
                q = o.quantity
                if q > 0:
                    for px, v in asks:
                        if q == 0 or px > o.price:
                            break
                        n = min(q, -v)
                        q -= n
                        pos[s] += n
                        takes[s] = takes.get(s, 0) + n
                        own.setdefault(s, []).append(dm.Trade(s, px, n, "SUBMISSION", "BOOK", t * 100))
                    if q:
                        rest.append((o.price, q))
                elif q < 0:
                    q = -q
                    for px, v in bids:
                        if q == 0 or px < o.price:
                            break
                        n = min(q, v)
                        q -= n
                        pos[s] -= n
                        takes[s] = takes.get(s, 0) - n
                        own.setdefault(s, []).append(dm.Trade(s, px, n, "BOOK", "SUBMISSION", t * 100))
                    if q:
                        rest.append((o.price, -q))
            resting[s] = rest
        hit = set()
        bb = {s: max(depths[s].buy_orders) if depths[s].buy_orders else None for s in SYMS}
        ba = {s: min(depths[s].sell_orders) if depths[s].sell_orders else None for s in SYMS}
        for s, name, sd in sc.get("fills", ()):
            if (s, sd) in hit or bb[s] is None or ba[s] is None:
                continue
            cand = [r for r in resting.get(s, ()) if (r[1] < 0 if sd > 0 else r[1] > 0) and bb[s] < r[0] < ba[s]]
            if not cand:
                continue
            hit.add((s, sd))
            px = cand[0][0]
            pos[s] -= sd
            own.setdefault(s, []).append(dm.Trade(s, px, 1, name if sd > 0 else "SUBMISSION", "SUBMISSION" if sd > 0 else name, t * 100))
        rows.append(dict(t=t, side=list(tr.side), flat={tr.syms[k] for k in getattr(tr, "flat", ())},
                         out_t=list(getattr(tr, "out_t", [0] * 7)), led=set(tr.led), pos=dict(pos), takes=takes,
                         refused=refused, orders=orders, jump=bool(jumps and jumps[-1] == t),
                         home={tr.syms[k]: tr.home[k] for k in tr.idx}, band={tr.syms[k]: (tr.lo[k], tr.hi[k]) for k in tr.idx},
                         fresh=list(tr.fresh) if hasattr(tr, "fresh") else None))
    return rows, pos, base


def show(rows, syms, groups, pick=None, only_change=True):
    last = None
    for r in rows:
        key = (tuple(r["side"][g] for g in groups), tuple(r["pos"][s] for s in syms), tuple(sorted(r["flat"] & set(syms))), bool(r["takes"]))
        if (pick and r["t"] in pick) or (not pick and (not only_change or key != last)):
            tk = {s: q for s, q in r["takes"].items() if s in syms}
            print(f"   t {r['t']:4d}: sides {[r['side'][g] for g in groups]} pos {[r['pos'][s] for s in syms]} "
                  f"flat {sorted(r['flat'] & set(syms)) or '-'} takes {tk or '-'}{' JUMP' if r['jump'] else ''}"
                  f"{' REFUSED ' + str(r['refused']) if r['refused'] else ''}")
        last = key


def lots(rows, syms):
    return sum(abs(q) for r in rows for s, q in r["takes"].items() if s in syms)


def scen_A():
    print("A. E1: CARROT futures go flat while CARROT_F43 has no bid (ticks 30-149); B66 sells us one lot of F40 a tick (40-110)")
    for which in ("cand", "var"):
        tr = trader(which, OUT=1 / 8, **FAST)
        script = lambda t: dict(fills=([("CARROT_F40", "B47", 1)] if t == 0 else []) + ([("CARROT_F40", "B66", -1)] if 40 <= t <= 110 else []),
                                nobid={"CARROT_F43"} if 30 <= t < 150 else set())
        rows, pos, _ = play(tr, 160, script, size=8)
        in3 = [r for r in rows if r["side"][4] == 3]
        print(f"  {which}: going flat ticks {in3[0]['t']}-{in3[-1]['t']} ({len(in3)}); lots taken in F40 while flat after it first "
              f"reached 0: {sum(abs(r['takes'].get('CARROT_F40', 0)) for r in in3 if r['t'] > min(x['t'] for x in in3 if abs(x['pos']['CARROT_F40']) <= 2))}; "
              f"end F40 {pos['CARROT_F40']} F43 {pos['CARROT_F43']}; refused {sum(len(r['refused']) for r in rows)}")
        if which == "cand":
            show(rows, ("CARROT_F40", "CARROT_F43"), (4,), pick=(0, 1, 2, 4, 31, 32, 33, 34, 35, 36, 40, 41, 44, 45, 80, 81, 82, 83, 84, 85, 86, 110, 150, 159))


def scen_B():
    print("\nB. E2: B45 sets BROCCOLI (and the basket) long at tick 0; at tick 40, while BROCCOLI goes flat, B33 lifts our BROCCOLI ask (our bid is left out while we sell)")
    for which in ("cand", "var"):
        tr = trader(which, OUT=1 / 8, **FAST)
        script = lambda t: dict(fills=[("BROCCOLI", "B45", 1)] if t == 0 else [("BROCCOLI", "B33", 1)] if t == 40 else [])
        rows, pos, _ = play(tr, 120, script, size=4)
        syms = ("BROCCOLI", "VEGGIE_BASKET", "BROCCOLI_F40", "BROCCOLI_F43")
        print(f"  {which}: lots taken {lots(rows, syms)}; end {[pos[s] for s in syms]}; refused {sum(len(r['refused']) for r in rows)}")
        show(rows, syms, (2, 3, 6))


def scen_B2():
    print("\nB2. E2 with a freed contract: B47 sets BROCCOLI futures long at 0; F43 has no bid from 30; B66 buys/sells F40 after it is"
          " freed; B33 lifts our BROCCOLI ask at tick 60")
    for which in ("cand", "var"):
        tr = trader(which, OUT=1 / 8, **FAST)

        def script(t):
            f = []
            if t == 0:
                f.append(("BROCCOLI_F40", "B47", 1))
            if 45 <= t <= 50:
                f.append(("BROCCOLI_F40", "B66", -1))
            if t == 60:
                f.append(("BROCCOLI", "B33", 1))
            return dict(fills=f, nobid={"BROCCOLI_F43"} if 30 <= t < 140 else set())
        rows, pos, _ = play(tr, 150, script, size=4)
        syms = ("BROCCOLI_F40", "BROCCOLI_F43")
        print(f"  {which}: end {[pos[s] for s in syms]}; refused {sum(len(r['refused']) for r in rows)}")
        show(rows, syms + ("BROCCOLI",), (2, 6), pick=tuple(range(28, 40)) + (44, 45, 50, 51, 52, 58, 59, 60, 61, 62, 63, 64, 65, 66, 70, 80, 84, 88, 100, 110, 112, 116, 120, 149))


def scen_C():
    print("\nC. E3: B45 sets CARROT long at 0 (lapses about tick 8, exit due about tick 32); followed player Pat (weight 1) sells"
          " to us at tick 10 and turns the side; Pat's tally fades (half-life 10)")
    for which in ("cand", "var", "entry"):
        over = dict(H=(10, 10, 50), NEW_W=1.0, **FAST)
        if which != "entry":
            over["OUT"] = 1 / 8
        tr = trader(which, **over)
        script = lambda t: dict(fills=[("CARROT", "B45", 1)] if t == 0 else [("CARROT", "Pat", -1)] if t == 10 else [])
        rows, pos, _ = play(tr, 90, script, size=40, players=(("Pat", 0),))
        print(f"  {which}: lots taken in CARROT {lots(rows, ('CARROT',))}; end CARROT {pos['CARROT']}")
        show(rows, ("CARROT",), (0,))


def scen_C2():
    print("\nC2. E3 must not fire. (a) Pat turns the side at 10 but fades before the lapsed exit is due (B45 half-life 200)."
          " (b) Pat sells to us at 60, after the exit is done.")
    for label, voices, when in (("a", {"B45": (1.0, 200), "B16": (1.0, 8)}, 10), ("b", FAST["VOICES"], 60)):
        tr = trader("cand", OUT=1 / 8, H=(10, 10, 50), NEW_W=1.0, VOICES=voices, FUT_VOICES=FAST["FUT_VOICES"])
        e3 = []
        orig = tr._aim
        L3 = line_of(tr, "self._aim(g, 2)", after="def _sides")

        def wrap(g, w, orig=orig, e3=e3, tr=tr, L3=L3):
            if w == 2 and sys._getframe(1).f_lineno == L3:
                e3.append(tr.t)
            return orig(g, w)
        tr._aim = wrap
        script = lambda t, when=when: dict(fills=[("CARROT", "B45", 1)] if t == 0 else [("CARROT", "Pat", -1)] if t == when else [])
        rows, pos, _ = play(tr, 140, script, size=40, players=(("Pat", 0),))
        print(f"  ({label}) E3 firings: {e3 or 'none'}; end CARROT {pos['CARROT']}")
        show(rows, ("CARROT",), (0,))


def scen_C3():
    print("\nC3. Pat (weight 1) lifts our CARROT ask at tick 35 while CARROT is going flat (our bid is left out while we sell),"
          " then fades")
    for which in ("cand", "var"):
        tr = trader(which, OUT=1 / 8, H=(10, 10, 50), NEW_W=1.0, **FAST)
        script = lambda t: dict(fills=[("CARROT", "B45", 1)] if t == 0 else [("CARROT", "Pat", 1)] if t == 35 else [])
        rows, pos, _ = play(tr, 200, script, size=8, players=(("Pat", 0),))
        print(f"  {which}: end CARROT {pos['CARROT']}; fresh at end {rows[-1]['fresh'][0]}; side {rows[-1]['side'][0]}")
        show(rows, ("CARROT",), (0,))


def scen_D():
    print("\nD. A new day (timestamp 0 again, same trader object) while CARROT futures are going flat with F43 unsellable")
    tr = trader("cand", OUT=1 / 8, **FAST)
    script = lambda t: dict(fills=[("CARROT_F40", "B47", 1)] if t == 0 else [], nobid={"CARROT_F43"} if t >= 30 else set())
    rows, pos, base = play(tr, 40, script, size=8)
    r = rows[-1]
    print(f"   end of day 1: side {r['side'][4]} flat {sorted(r['flat'])} out_t {r['out_t'][4]} pos F40 {pos['CARROT_F40']} F43 {pos['CARROT_F43']}")
    for carry in (True, False):
        tr2 = tr
        rows2, pos2, _ = play(tr2, 80, None, size=8, day=38, t0=0, pos=pos if carry else None)
        r0, rl = rows2[0], rows2[-1]
        print(f"   day 2 with positions {'carried' if carry else 'reset'}: tick 0 side {r0['side'][4]} flat {sorted(r0['flat']) or '-'} "
              f"out_t {r0['out_t'][4]} fresh {r0['fresh'][4]}; tick 79 pos F40 {pos2['CARROT_F40']} F43 {pos2['CARROT_F43']}; "
              f"lots taken {lots(rows2, ('CARROT_F40', 'CARROT_F43'))}")


def scen_E():
    print("\nE. CARROT spot going flat with no bid from tick 33 to 199 (book of 5 lots a level)")
    tr = trader("cand", OUT=1 / 8, **FAST)
    script = lambda t: dict(fills=[("CARROT", "B45", 1)] if t == 0 else [], nobid={"CARROT"} if 33 <= t < 200 else set())
    rows, pos, _ = play(tr, 220, script, size=5)
    in3 = [r for r in rows if r["side"][0] == 3]
    print(f"   going flat ticks {in3[0]['t']}-{in3[-1]['t']} (out_t {in3[0]['out_t'][0]}); end CARROT {pos['CARROT']}; "
          f"lots taken after tick 33 {sum(abs(r['takes'].get('CARROT', 0)) for r in rows if r['t'] >= 33)}")


def fuzz(n):
    print(f"\nF. {n} random sequences")
    names = ["B45", "B16", "B04", "B29", "B47", "B33", "B66", "B07", "Pat", "Quin"]
    eq_bad = eq_ticks = 0
    inv = dict(refused=0, stale_flat=0, freed_band=0, freed_take=0, long_flat=0, add_or_cross=0, exits=0, e3=0, reaim=0, freed=0)
    for seed in range(n):
        rnd = random.Random(seed)
        fast = rnd.random() < 0.7
        over = dict(FAST) if fast else {}
        if rnd.random() < 0.5:
            over["H"] = (10, 10, 50)
        players = tuple((p, rnd.choice([0, 1, 2])) for p in ("Pat", "Quin") if rnd.random() < 0.5)
        ticks = 200
        size = rnd.choice([2, 4, 8, 50])
        script_rows = {}
        for t in range(ticks):
            f = []
            for _ in range(rnd.choice([0, 0, 0, 1, 1, 2])):
                f.append((rnd.choice(list(SYMS)), rnd.choice(names), rnd.choice([1, -1])))
            if rnd.random() < 0.03:
                f.append(("BROCCOLI", "B33", rnd.choice([1, -1])))
            nobid = {s for s in SYMS if rnd.random() < 0.02}
            noask = {s for s in SYMS if rnd.random() < 0.02}
            shift = {s: rnd.choice([-1, 1]) for s in SYMS if rnd.random() < 0.1}
            if rnd.random() < 0.02:
                shift["BROCCOLI"] = rnd.choice([-12, 12])
            script_rows[t] = dict(fills=f, nobid=nobid, noask=noask, shift=shift)
        script = script_rows.get
        # (i) OUT = 0 against the entry
        a, _, _ = play(trader("cand", OUT=0, **over), ticks, script, size=size, players=players)
        b, _, _ = play(trader("entry", **over), ticks, script, size=size, players=players)
        for x, y in zip(a, b):
            eq_ticks += 1
            if x["orders"] != y["orders"]:
                eq_bad += 1
        # (ii) invariants with an exit on
        out = rnd.choice([1 / 8, 1 / 2, 1])
        tr = trader("cand", OUT=out, **over)
        e3, reaim = [], []
        orig = tr._aim
        L3 = line_of(tr, "self._aim(g, 2)", after="def _sides")

        def wrap(g, w, orig=orig, tr=tr, e3=e3, reaim=reaim, L3=L3):
            f = sys._getframe(1)
            if w == 2 and f.f_lineno == L3:
                e3.append(tr.t)
                assert all(tr.home[k] == 0 for k in tr.members[g])
            if w == 3 and f.f_code.co_name == "_jump":
                reaim.append(tr.t)
            return orig(g, w)
        tr._aim = wrap
        rows, _, _ = play(tr, ticks, script, size=size, players=players)
        inv["e3"] += len(e3)
        inv["reaim"] += len(reaim)
        prev = dict.fromkeys(SYMS, 0)
        start3 = {}
        prev_flat = set()
        for r in rows:
            inv["refused"] += len(r["refused"])
            for s in r["flat"]:
                g = tr.grp[tr.ix[s]]
                if r["side"][g] != 3:
                    inv["stale_flat"] += 1
            for g in range(7):
                if r["side"][g] == 3:
                    if g not in start3:
                        inv["exits"] += 1
                    if g not in start3 or r["t"] in reaim:
                        start3[g] = r["t"]
                    if r["t"] - start3[g] > tr._mod.FLAT_MAX + tr._mod.EVERY:
                        inv["long_flat"] += 1
                    for k in tr.members[g]:
                        s = tr.syms[k]
                        q = r["takes"].get(s, 0)
                        p0 = prev[s]
                        if s not in r["flat"]:
                            if s in prev_flat:
                                inv["freed"] += 1
                            if r["band"][s] != (1 - LIMIT[s], LIMIT[s] - 1):
                                inv["freed_band"] += 1
                            if q and not r["jump"] and not (abs(q) == 1 and abs(p0) >= LIMIT[s]):
                                inv["freed_take"] += 1
                        elif q and not r["jump"] and (p0 == 0 or q * p0 > 0 or abs(q) > abs(p0)):
                            inv["add_or_cross"] += 1
                else:
                    start3.pop(g, None)
            prev = r["pos"]
            prev_flat = set(r["flat"])
    print(f"   (i) OUT = 0 against the entry: {eq_bad} of {eq_ticks} ticks with different orders")
    print(f"   (ii) with an exit on: {inv}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fuzz", type=int, default=150)
    a = ap.parse_args()
    scen_A()
    scen_B()
    scen_B2()
    scen_C()
    scen_C2()
    scen_C3()
    scen_D()
    scen_E()
    fuzz(a.fuzz)
