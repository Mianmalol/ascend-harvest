"""Review 5 (section 22): an independent calculation of the exit study from a fill log and the recorded price files.

usage: indep_exit.py FILLS_DIR --days 22,30 [--out 1/8] [--clock 0] [--thr 0.5] [--trace TRACE_DIR]
                     [--exit-name out1/8] [--csv FILE.csv] [--label unit] [--stepwise]
       FILLS_DIR and TRACE_DIR come from trace_run.py (or FILLS_DIR from replay_named.py --fills).
       --stepwise fades the tallies one multiplication per read, as the trader does, instead of in closed form: it
       is there to show that a disagreement at a threshold is floating-point rounding and nothing else.

It imports nothing of the author's: not the trader, not replay_named.py, not the Probe of exit_study.py. Inputs are
  the fill log of one replay (timestamp;product;quantity;price;counterparty; BOOK = a take of ours),
  the exchange's price file of the day, and the close marks (futures-curve/results/close-marks.csv).
The constants below are the ones at the top of the trader file (voices, half-lives, limits).

What it does, per day:
 1. money: total (cash + closing position at the close mark, or the closing mid) and its parts: spread on takes,
    edge of resting fills, position x price move while a side is set and while none is, mark.
 2. state: rebuilds every fading tally in closed form from the named fills in the log (a fill counts only if it was
    strictly inside the bot quote of the tick it happened on; it is heard one tick later), reads the confidence
    on the trader's schedule (at a trusted fill, else every 4 ticks) and runs the rule as section 22 states it:
    side set at or beyond THR; with a switch on, once per lapse, a group goes flat (to within 2 lots of zero)
    when the confidence in the lapsed side's direction is below OUT x THR, or CLOCK ticks after it last stood at
    or beyond THR; the jump rule's positions go home.
 3. checks: predicts every take from that state and the book and compares it with the BOOK fills in the log; if a
    trace of the trader's own state is given (trace_run.py), compares the two tick by tick; checks that no take made
    while going flat adds to a position or crosses zero; and measures how long each group stayed "going flat".
 4. the held split of the Probe, with two more cuts: lots that came through takes (jump rule, hand-backs, exits)
    against lots that came on the resting quotes; and the position left behind at the lapse, before and after the
    lapsed side's confidence has faded below THR / 8 (three half-lives of one fill).
 5. Day 37 only: the players' scorecard, restated from the trader's docstring, because two followed names set the
    basket's side on that day.
"""
import argparse
import csv
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROUND3 = "/home/user/data/raw/round_3/round_3"
DAY37 = "/home/user/data/raw/day37"
MARKS = os.path.join(HERE, "..", "..", "..", "derivatives", "futures-curve", "results", "close-marks.csv")
PUBLISHED = os.path.join(HERE, "..", "..", "results")

SPOT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40}
FUT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
BASKET, BASKET_LIMIT = "VEGGIE_BASKET", 30
VOICES = {"B45": (1.0, 200), "B16": (1.0, 100), "B04": (1 / 3, 50), "B29": (1 / 3, 20)}
FUT_VOICE, FUT_HL = "B47", 1000
RESERVE, SLACK, EVERY = 2, 2, 4
JUMP_BOT, JUMP_CROP, JUMP_MIN, JUMP_LEVELS = "B33", "BROCCOLI", 8, 2
N = 10000
CROPS = list(SPOT)
# players (Day 37 only): the trader's scorecard, restated from its docstring and constants
SEEDS = {("Thomas", 1): (28, 111.8, 1648.6, 60), ("Susie", 1): (25, 149.1, 3298.3, 57), ("Attis", 1): (26, 203.5, 9664.7, 79)}
NEW_W, HZ = 0.4, (100, 100, 500)                     # weight of a followed name's fill; horizon and fade by family
EP_MIN, EP_TODAY, Z_ON, Z_OFF, X_ON, X_OFF = 10, 5, 3.0, 2.0, 1.0, 0.5


def load_day(d):
    f = f"{DAY37}/prices_day_{d}.csv" if d == 37 else f"{ROUND3}/prices_round_3_day_{d}.csv"
    p = pd.read_csv(f, sep=";")
    p["tick"] = p.timestamp // 100
    syms = sorted(p["product"].unique())
    out = {"syms": syms}
    for c in ("bid_price_1", "bid_volume_1", "bid_price_2", "bid_volume_2", "ask_price_1", "ask_volume_1", "ask_price_2", "ask_volume_2"):
        out[c] = p.pivot(index="tick", columns="product", values=c).reindex(index=range(N), columns=syms).to_numpy(float)
    return out


def terms(sym, d):
    """(group, limit, crop index): 0-2 crops, 3 basket, 4-6 a crop's live futures, 7 a future expiring today, -1 other."""
    if sym in SPOT:
        return CROPS.index(sym), SPOT[sym], CROPS.index(sym)
    if sym == BASKET:
        return 3, BASKET_LIMIT, -1
    m = re.fullmatch(r"([A-Z]+)_F(\d+)", sym)
    if m and m.group(1) in FUT:
        j = CROPS.index(m.group(1))
        return (4 + j if int(m.group(2)) > d else 7), FUT[m.group(1)], j
    return -1, 0, -1


def run(d, fills_dir, OUT=0.0, CLOCK=0, THR=0.5, trace_dir=None, verbose=True, stepwise=False):
    B = load_day(d)
    syms = B["syms"]
    ix = {s: k for k, s in enumerate(syms)}
    n = len(syms)
    grp, lim, crop = zip(*(terms(s, d) for s in syms))
    bb, ba, bv, av = B["bid_price_1"], B["ask_price_1"], B["bid_volume_1"], B["ask_volume_1"]
    both = ~np.isnan(bb) & ~np.isnan(ba)
    mid = np.where(both, (bb + ba) / 2, np.nan)
    mid_raw = mid
    mid = pd.DataFrame(mid).ffill().bfill().to_numpy()              # the last mid seen, as a position is valued; before a
    #                                                                 product's first two-sided book nothing can be held in it

    F = pd.read_csv(f"{fills_dir}/day_{d}.csv", sep=";")
    F["tick"] = F.timestamp // 100
    F["k"] = F["product"].map(ix)
    F["book"] = F.counterparty == "BOOK"
    members = [[k for k in range(n) if grp[k] == g] for g in range(7)]
    traded = [k for k in range(n) if 0 <= grp[k] < 7]

    # ---- positions before and after each tick's fills
    dq = np.zeros((N, n))
    np.add.at(dq, (F.tick.to_numpy(), F.k.to_numpy()), F.quantity.to_numpy())
    after = dq.cumsum(axis=0)
    before = after - dq
    took = np.zeros((N, n))
    T = F[F.book]
    np.add.at(took, (T.tick.to_numpy(), T.k.to_numpy()), T.quantity.to_numpy())

    # ---- money
    marks = {r["symbol"]: float(r["close_mark"]) for r in csv.DictReader(open(MARKS)) if int(r["day"]) == d}
    fam = {"spot": 0.0, "basket": 0.0, "futures": 0.0}
    mark_part = 0.0
    for k in traded:
        g = grp[k]
        cash = -(F.quantity[F.k == k] * F.price[F.k == k]).sum()
        last = marks.get(syms[k], mid[-1, k])
        fam["spot" if g < 3 else "basket" if g == 3 else "futures"] += cash + after[-1, k] * last
        mark_part += after[-1, k] * (last - mid[-1, k])
    total = sum(fam.values())
    Ft = F[F.k.isin(traded)]
    edge = Ft.quantity.to_numpy() * (mid[Ft.tick.to_numpy(), Ft.k.to_numpy()] - Ft.price.to_numpy())
    spread, rest = edge[Ft.book.to_numpy()].sum(), edge[~Ft.book.to_numpy()].sum()

    # ---- what the trader hears: a named fill at tick u is known at tick u + 1
    H = F[~F.book & (F.tick + 1 < N)].copy()
    inside = (bb[H.tick.to_numpy(), H.k.to_numpy()] < H.price.to_numpy()) & (H.price.to_numpy() < ba[H.tick.to_numpy(), H.k.to_numpy()])
    not_inside = int((~inside).sum())
    H = H[inside]
    tall = {}                                                       # (kind, column) -> [(tick heard, signed weight, half-life)]
    jump_at = {}
    players = set()
    pfill = {}                                                      # tick heard -> [(name, family, group, product, sign)]
    for u, k, q, name in zip(H.tick, H.k, H.quantity, H.counterparty):
        s = -1 if q > 0 else 1                                      # it sold to us / it bought from us
        g = grp[k]
        if name in VOICES and 0 <= g <= 3:
            w, hl = VOICES[name]
            tall.setdefault(("spot", g), []).append((u + 1, s * w, hl))
        elif name == FUT_VOICE and g >= 4:
            tall.setdefault(("fut", crop[k]), []).append((u + 1, float(s), FUT_HL))
        elif name == JUMP_BOT and syms[k] == JUMP_CROP:
            jump_at[u + 1] = jump_at.get(u + 1, 0) + s
        elif not re.fullmatch(r"B\d+", name):
            players.add(name)
            fam_ = 2 if g >= 4 else 1 if g == 3 else 0
            pfill.setdefault(u + 1, []).append((name, fam_, (4 + crop[k]) if g >= 4 else g, k, s))
    arr = {key: (np.array([x[0] for x in v]), np.array([x[1] for x in v]), np.array([x[2] for x in v], float)) for key, v in tall.items()}
    add_ticks = set()
    for t_, _, _ in arr.values():
        add_ticks.update(t_.tolist())

    def tally(key, t):
        if key not in arr:
            return 0.0
        tt, ww, hl = arr[key]
        m = tt <= t
        return float((ww[m] * 0.5 ** ((t - tt[m]) / hl[m])).sum())

    # the same sums the way the trader writes them (one multiplication per read, then the new fills), used only with
    # stepwise=True to see whether a disagreement at a threshold is rounding and nothing else
    step = {}                                                       # (kind, column, half-life) -> value
    step_adds = {}
    for key, (tt, ww, hl) in arr.items():
        for a_, b_, c_ in zip(tt.tolist(), ww.tolist(), hl.tolist()):
            step_adds.setdefault(a_, []).append(((key[0], key[1], c_), b_))
            step.setdefault((key[0], key[1], c_), 0.0)
    order = [200.0, 100.0, 50.0, 20.0, 1000.0]

    def step_read(t, age_):
        for key in step:
            step[key] *= 0.5 ** (age_ / key[2])
        for key, v in step_adds.get(t, ()):
            step[key] += v
        c = [sum(step.get(("spot", j, h), 0.0) for h in order[:4]) for j in range(4)]
        u = [step.get(("fut", j, 1000.0), 0.0) for j in range(3)]
        return c, u

    # ---- the rule, read on the trader's schedule
    side = [0] * 7
    fresh, was = [-1] * 7, [0] * 7
    led, home = set(), [0] * n
    S = np.zeros((N, 7), dtype=np.int8)
    events = []                                                     # (tick, group, what)
    knife = []
    pred = np.zeros((N, n))
    jb = ix.get(JUMP_CROP, -1)
    jgroups = (2, 3, 6)
    age = 0
    exits_on = bool(OUT or CLOCK)
    conf_at = {}

    def in_band(g, t, centre):
        return all(max(1 - lim[k], centre(k) - SLACK) <= before[t, k] <= min(lim[k] - 1, centre(k) + SLACK) for k in members[g])

    LATE = np.zeros((N, 7), dtype=bool)                             # no side, and the lapsed side's confidence below THR / 8
    last_w, late = [0] * 7, [False] * 7
    odd = dict(bots_on=0, after_home=0)
    old_prev = [0] * 7                                              # the state each group was in before its present one
    jumped = np.zeros(N, dtype=np.int8)                             # ticks on which the jump rule fired
    HOME = np.full((N, n), np.nan)                                  # where a position going home is going
    cards, due, ptal, live = {}, {}, [[] for _ in range(7)], False
    live_from = None
    for t in range(N):
        age += 1
        padd = False
        for name, f, g, k, s in pfill.get(t, ()):                   # a player's fill: scored, and heard if the name is followed
            card = cards.get((name, f))
            if card is None:
                e0, s1, s2, n0 = SEEDS.get((name, f), (0, 0.0, 0.0, 0))
                card = cards[(name, f)] = dict(ep=e0, s1=s1, s2=s2, n=n0, cur=0.0, last=-10 ** 9, today=0, on=False)
            if t - card["last"] >= HZ[f]:
                if card["today"]:
                    card["ep"] += 1
                    card["s1"] += card["cur"]
                    card["s2"] += card["cur"] ** 2
                    card["cur"] = 0.0
                card["today"] += 1
            card["last"] = t
            due.setdefault(t - 1 + HZ[f], []).append((card, k, s, mid_raw[t - 1, k], (ba[t - 1, k] - bb[t - 1, k]) / 2))
            if card["on"]:
                ptal[g].append((t, s * NEW_W))
                padd = True
        if t in add_ticks or age >= EVERY or live or padd:
            if stepwise:
                c, u = step_read(t, age)
            else:
                c = [tally(("spot", j), t) for j in range(4)]
                u = [tally(("fut", j), t) for j in range(3)]
            age = 0
            conf = (c[0], c[1], c[2], c[3] + 0.5 * (c[0] + c[1] + c[2]), u[0], u[1], u[2])
            conf_at[t] = conf
            P = [sum(x * 0.5 ** ((t - tt) / HZ[0 if g < 3 else 1 if g == 3 else 2]) for tt, x in ptal[g]) for g in range(7)]
            P[3] += 0.5 * (P[0] + P[1] + P[2])
            for g, s in enumerate(conf):
                if abs(abs(s) - THR) < 1e-9 or (OUT and abs(abs(s) - OUT * THR) < 1e-9):
                    knife.append((t, g, s))
                w = b = 1 if s >= THR else -1 if s <= -THR else 0
                if P[g]:
                    s += P[g]
                    w = 1 if s >= THR else -1 if s <= -THR else 0
                if b:
                    last_w[g], late[g] = b, False
                else:
                    late[g] = last_w[g] != 0 and last_w[g] * conf[g] < THR / 8
                old = side[g]
                if w and w != b:                                    # a followed player's tally makes or turns the side
                    if g not in led:
                        led.add(g)
                        for k in members[g]:
                            home[k] = before[t, k]
                elif w:
                    led.discard(g)
                    if exits_on:
                        fresh[g], was[g] = t, w
                elif g in led:                                      # a player's or the jump rule's position going home
                    w = 2
                    if old == 2 and in_band(g, t, lambda k: home[k]):
                        led.discard(g)
                        w = 0
                elif exits_on:
                    if old == 3:
                        w = 0 if in_band(g, t, lambda k: 0) else 3
                    elif fresh[g] >= 0 and ((OUT and was[g] * s < OUT * THR) or (CLOCK and t - fresh[g] >= CLOCK)):
                        fresh[g] = -1
                        w = 3
                        odd["bots_on"] += b != 0                    # sent flat while the bots' own confidence set a side
                        odd["after_home"] += old_prev[g] == 2       # sent flat straight after a position went home
                if w != old:
                    old_prev[g] = old
                    side[g] = w
                    if w in (1, -1):
                        what = "set"
                    elif old in (1, -1):
                        what = "lapse+flat" if w == 3 else "lapse"
                    else:
                        what = {0: "free", 2: "home", 3: "flat"}[w]
                    events.append((t, g, what))
        # ---- the jump rule, after the sides are read
        jw = 0
        if jump_at.get(t) and jb >= 0 and t > 0 and both[t, jb] and both[t - 1, jb]:
            jw = 1 if jump_at[t] > 0 else -1
            if not jw * (bb[t, jb] + ba[t, jb] - bb[t - 1, jb] - ba[t - 1, jb]) < 2 * JUMP_MIN:
                jw = 0
        if jw:
            for g in jgroups:
                if side[g] == 0 and g not in led:
                    for k in members[g]:
                        home[k] = before[t, k]
                    led.add(g)
                    side[g] = 2
                    events.append((t, g, "jump-home"))
        S[t] = side
        LATE[t] = late
        jumped[t] = jw
        for g in led:
            for k in members[g]:
                HOME[t, k] = home[k]
        for card, k, s, m0, half in due.pop(t, ()):                 # the outcome of fills one horizon old
            if not both[t, k] or np.isnan(m0) or not m0:
                continue
            card["cur"] += s * ((bb[t, k] + ba[t, k]) / 2 - m0) / half
            card["n"] += 1
            tot, sq = card["s1"] + card["cur"], card["s2"] + card["cur"] ** 2
            z, mean = (tot / sq ** 0.5 if sq > 0 else 0.0), tot / card["n"]
            if card["on"]:
                card["on"] = z >= Z_OFF and mean >= X_OFF
            elif card["ep"] + 1 >= EP_MIN and card["today"] >= EP_TODAY and z >= Z_ON and mean >= X_ON:
                card["on"] = live = True
                if live_from is None:
                    live_from = t
        # ---- the takes this state asks for
        for k in traded:
            if not both[t, k] or ba[t, k] <= bb[t, k]:
                continue
            g, L, p = grp[k], lim[k], before[t, k]
            if jw and g in jgroups:
                room = L - 1 - jw * p
                if room > 0:
                    lv = (("ask_volume_1", "ask_volume_2") if jw > 0 else ("bid_volume_1", "bid_volume_2"))[:JUMP_LEVELS]
                    q = 0
                    for name in lv:
                        v = B[name][t, k]
                        if np.isnan(v):
                            break
                        q += v
                        if q >= room:
                            break
                    pred[t, k] = jw * min(q, room)
                continue
            w = side[g]
            buy = sell = 0
            if w:
                aim = home[k] if w == 2 else 0 if w == 3 else w * (L - RESERVE)
                need = aim - p
                if need > SLACK:
                    buy = need
                elif need < -SLACK:
                    sell = -need
            if p >= L:
                sell = max(sell, p - L + 1)
            elif p <= -L:
                buy = max(buy, -p - L + 1)
            if buy:
                pred[t, k] = min(buy, av[t, k])
            elif sell:
                pred[t, k] = -min(sell, bv[t, k])

    # ---- compare the predicted takes with the BOOK fills in the log
    cols = traded
    miss = np.argwhere(pred[:, cols] != took[:, cols])
    other_takes = float(np.abs(took[:, [k for k in range(n) if k not in traded]]).sum())

    # ---- going flat: never adds, never crosses zero; how long a group stays "going flat"
    bad_flat = 0
    flat_lots = 0.0
    for t, k in zip(T.tick, T.k):
        g = grp[k]
        if g < 7 and S[t, g] == 3:
            q, p = took[t, k], before[t, k]
            flat_lots += abs(q)
            if p == 0 or q * p > 0 or abs(q) > abs(p):
                bad_flat += 1
                if verbose:
                    print(f"  day {d}: take while going flat that adds or crosses zero: tick {t}, {syms[k]}, position {p:.0f}, take {q:+.0f}, "
                          f"jump heard this tick: {jump_at.get(t, 0)}")
    spells = []
    for g in range(7):
        on3 = S[:, g] == 3
        edges = np.flatnonzero(np.diff(np.r_[0, on3.astype(int), 0]))
        spells += [(int(a), g, int(b - a)) for a, b in zip(edges[::2], edges[1::2])]
    n_exits = len(spells)
    # an exit that found the group already inside two lots of zero moved nothing
    idle = sum(1 for a, g, ln in spells if all(abs(before[a, k]) <= SLACK for k in members[g]))

    # ---- positions: while a side is set, and while none is (the Probe's split, plus takes against resting fills)
    on = np.isin(S, (1, -1))
    pos_set = pos_held = held_left = came_rest = came_book = left_late = late_lot_ticks = early_lot_ticks = 0.0
    stale = 0
    by_group_held = np.zeros(7)
    for k in traded:
        g = grp[k]
        move = np.diff(mid[:, k])
        p, o = after[:-1, k], on[:-1, g]
        pos_set += (p[o] * move[o]).sum()
        pos_held += (p[~o] * move[~o]).sum()
        by_group_held[g] += (p[~o] * move[~o]).sum()
        left = np.empty(N)
        cb = np.empty(N)
        cur, acc = after[0, k], 0.0
        for t in range(N):
            if on[t, g] or t == 0:
                cur, acc = after[t, k], 0.0
            else:
                acc += took[t, k]
            left[t], cb[t] = cur, acc
        held_left += (left[:-1][~o] * move[~o]).sum()
        lt = LATE[:-1, g] & ~o
        left_late += (left[:-1][lt] * move[lt]).sum()
        late_lot_ticks += np.abs(left[:-1][lt]).sum()
        early_lot_ticks += np.abs(left[:-1][~o & ~lt]).sum()
        came_book += (cb[:-1][~o] * move[~o]).sum()
        came_rest += ((p - left[:-1] - cb[:-1])[~o] * move[~o]).sum()
        stale += int(np.abs(after[:, k])[~on[:, g]].sum())

    # ---- the takes by what asked for them, and what the jump rule's own lots made while their group had no side
    kinds = ("follow", "flat", "jump", "home", "free")
    sp = dict.fromkeys(kinds, 0.0)
    lots = dict.fromkeys(kinds, 0.0)
    for t, k, q, px in zip(T.tick, T.k, T.quantity, T.price):
        g = grp[k]
        if g >= 7:
            continue
        kind = "jump" if jumped[t] and g in jgroups else {1: "follow", -1: "follow", 2: "home", 3: "flat", 0: "free"}[int(S[t, g])]
        sp[kind] += q * (mid[t, k] - px)
        lots[kind] += abs(q)
    jump_pos = 0.0
    for k in traded:
        g = grp[k]
        m = (S[:-1, g] == 2) & ~np.isnan(HOME[:-1, k])
        jump_pos += ((after[:-1, k] - HOME[:-1, k])[m] * np.diff(mid[:, k])[m]).sum()

    # ---- after a side lapses: is the next side the same way (a round trip if we left), the other way, or none?
    nxt = dict(same=0, other=0, none=0)
    wait_same = []
    for g in range(7):
        col = S[:, g]
        t = 1
        while t < N:
            if col[t - 1] in (1, -1) and col[t] not in (1, -1):
                w0 = col[t - 1]
                later = np.flatnonzero(np.isin(col[t:], (1, -1)))
                if not len(later):
                    nxt["none"] += 1
                    break
                t2 = t + int(later[0])
                if col[t2] == w0:
                    nxt["same"] += 1
                    wait_same.append(t2 - t)
                else:
                    nxt["other"] += 1
                t = t2
            t += 1

    # ---- the clocks: how long after the confidence last stood at or beyond THR did each group go without a side?
    gaps = []
    for g in range(7):
        last = None
        best = 0
        for t in sorted(conf_at):
            s = conf_at[t][g]
            if abs(s) >= THR:
                last = t
            elif last is not None:
                best = max(best, t - last)
        gaps.append(best)

    r = dict(day=d, total=total, spot=fam["spot"], basket=fam["basket"], futures=fam["futures"], pos_set=pos_set, pos_held=pos_held,
             held_left=held_left, held_came=came_rest + came_book, came_rest=came_rest, came_book=came_book, spread=spread, rest=rest,
             mark=mark_part, stale=stale, exits=n_exits, exits_idle=idle, take_lots=float(np.abs(took[:, traded]).sum()),
             identity=pos_set + pos_held + spread + rest + mark_part - total, take_cells=int((took[:, cols] != 0).sum()),
             take_mismatch=len(miss), flat_lots=flat_lots, bad_flat=bad_flat, longest_flat=max([x[2] for x in spells], default=0),
             not_inside=not_inside, knife_reads=len(knife), players=len(players), max_gap=max(gaps), other_takes=other_takes,
             sets=sum(1 for e in events if e[2] == "set"), lapses=sum(1 for e in events if e[2].startswith("lapse")),
             jumps=len({e[0] for e in events if e[2] == "jump-home"}), live_from=-1 if live_from is None else live_from,
             left_early=held_left - left_late, left_late=left_late, early_lot_ticks=early_lot_ticks, late_lot_ticks=late_lot_ticks,
             jump_fired=int((jumped != 0).sum()), jump_pos=jump_pos, exits_bots_on=int(odd["bots_on"]), exits_after_home=int(odd["after_home"]), next_same=nxt["same"], next_other=nxt["other"], next_none=nxt["none"],
             median_wait_same=float(np.median(wait_same)) if wait_same else float("nan"),
             **{f"spread_{c}": sp[c] for c in kinds}, **{f"lots_{c}": lots[c] for c in kinds})
    if trace_dir:
        z = np.load(f"{trace_dir}/day_{d}.npz")
        diff = np.argwhere(z["side"] != S)
        r.update(trace_cells_off=len(diff), live_ticks=int(z["live"].sum()))
        if verbose and len(diff):
            print(f"  day {d}: first state differences (tick, group, trader, mine):", [(int(t), int(g), int(z['side'][t, g]), int(S[t, g])) for t, g in diff[:8]])
    if verbose and len(miss):
        print(f"  day {d}: first take differences (tick, product, logged, predicted):",
              [(int(t), syms[cols[c]], took[t, cols[c]], pred[t, cols[c]]) for t, c in miss[:8]])
    if verbose and knife:
        print(f"  day {d}: reads within 1e-9 of a threshold (tick, group, confidence):", [(t, g, round(s, 12)) for t, g, s in knife[:6]])
    r["_events"], r["_spells"], r["_gaps"], r["_held_by_group"] = events, spells, gaps, by_group_held
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("fills")
    ap.add_argument("--days", required=True)
    ap.add_argument("--out", default="0")
    ap.add_argument("--clock", type=int, default=0)
    ap.add_argument("--thr", type=float, default=0.5)
    ap.add_argument("--trace")
    ap.add_argument("--exit-name", default="none", help="the published row to set beside: none, out1, out1/8, clock100, ...")
    ap.add_argument("--label", default="")
    ap.add_argument("--csv")
    ap.add_argument("--stepwise", action="store_true", help="fade the tallies one multiplication per read, as the trader does")
    a = ap.parse_args()
    days = []
    for part in a.days.split(","):
        lo, _, hi = part.partition("-")
        days += range(int(lo), int(hi or lo) + 1)
    pub = pd.concat([pd.read_csv(f"{PUBLISHED}/exits-live-{x}.csv") for x in ("design", "test", "day37")])
    pub = pub[(pub.THR == a.thr) & (pub.exit == a.exit_name)].set_index("day")
    rows = []
    for d in days:
        r = run(d, a.fills, OUT=eval(a.out), CLOCK=a.clock, THR=a.thr, trace_dir=a.trace, stepwise=a.stepwise)
        ev, sp, gaps = r.pop("_events"), r.pop("_spells"), r.pop("_gaps")
        r.pop("_held_by_group")
        row = dict(label=a.label or a.exit_name, THR=a.thr, **r)
        for c in ("total", "spot", "basket", "futures", "pos_set", "pos_held", "held_left", "held_came", "spread", "rest", "mark", "stale", "exits", "take_lots"):
            row[f"pub_{c}"] = pub.loc[d, c] if d in pub.index else float("nan")
        row["max_abs_diff_money"] = max(abs(row[c] - row[f"pub_{c}"]) for c in ("total", "spot", "basket", "futures", "pos_set", "pos_held", "held_left", "held_came", "spread", "rest", "mark"))
        row["gaps_by_group"] = " ".join(map(str, gaps))
        rows.append(row)
        print(f"day {d} [{row['label']}]: total {r['total']:,.1f} (published {row['pub_total']:,.1f}); set {r['pos_set']:,.1f} ({row['pub_pos_set']:,.1f}); "
              f"held {r['pos_held']:,.1f} ({row['pub_pos_held']:,.1f}) = left {r['held_left']:,.1f} ({row['pub_held_left']:,.1f}) + resting {r['came_rest']:,.1f} + takes {r['came_book']:,.1f}; "
              f"spread {r['spread']:,.1f} ({row['pub_spread']:,.1f}); rest {r['rest']:,.1f} ({row['pub_rest']:,.1f}); mark {r['mark']:,.1f} ({row['pub_mark']:,.1f}); "
              f"stale {r['stale']:,} ({row['pub_stale']:,.0f}); sent flat {r['exits']} ({row['pub_exits']:.0f}), {r['exits_idle']} of them with nothing to move; "
              f"takes not predicted {r['take_mismatch']} of {r['take_cells']}; state cells off {r.get('trace_cells_off', 'n/a')}; flat lots {r['flat_lots']:.0f}, bad {r['bad_flat']}, "
              f"longest going-flat {r['longest_flat']} ticks; longest wait without a side {r['max_gap']} ticks ({row['gaps_by_group']}); knife-edge reads {r['knife_reads']}; "
              f"identity {r['identity']:.3f}; largest money difference {row['max_abs_diff_money']:.2f}\n"
              f"      takes by cause, lots (spread): follow {r['lots_follow']:.0f} ({r['spread_follow']:,.0f}), going flat {r['lots_flat']:.0f} ({r['spread_flat']:,.0f}), "
              f"jump orders {r['lots_jump']:.0f} ({r['spread_jump']:,.0f}), going home {r['lots_home']:.0f} ({r['spread_home']:,.0f}), hand-backs {r['lots_free']:.0f} ({r['spread_free']:,.0f}); "
              f"jump rule fired {r['jump_fired']} times, its lots in sideless groups made {r['jump_pos']:,.0f} before spread; "
              f"after a lapse the next side was the same way {r['next_same']}, the other way {r['next_other']}, none {r['next_none']} (median wait to the same side {r['median_wait_same']:.0f} ticks); "
              f"sent flat while the bots' own confidence set a side {r['exits_bots_on']}, straight after going home {r['exits_after_home']}", flush=True)
    R = pd.DataFrame(rows)
    if a.csv:
        R.round(2).to_csv(a.csv, mode="a", header=not os.path.exists(a.csv), index=False)
