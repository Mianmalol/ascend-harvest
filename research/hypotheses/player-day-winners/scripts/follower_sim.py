"""Research simulation, not a trader: follow one-way taking in the basket by taking the bots' basket quotes.

Signal: flow v1's scaled slow flow of the basket (signed prints of the last ~33 ticks divided by the flow's own
running size, capped at 3; a tick's prints are seen one tick later). Rule: at a score of +threshold or more hold
+30 baskets, at -threshold or less hold -30, otherwise keep the position. Orders take the bots' best quote, at most
its displayed size per tick (times `share`, to stand in for other takers competing for the same quote). The day is
marked at its last two-level fair. No effect of our own orders on prices is modelled.

"Losing every race": on a tick where the tape already shows somebody taking the bots' quote on our side, we get only
what that taker left (usually nothing, they take the whole displayed size about nine times in ten).

Protocol: the threshold is picked on Round 1 (days 1-3) from five values; Round 2 (days 19-21) is scored once with
it; the bot days show what the rule does when no players are present.

usage: follower_sim.py   -> results/follower-sim.csv
"""
from common import *

LIMIT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}
_cache = {}


def data(day, prod):
    if (day, prod) not in _cache:
        d = quotes(day, prod)
        d["score"] = frame(day, prod)[0].slow.values
        t = prints(day, prod)[0]
        t = t[t.touch]
        for side, key in ((1, "taken_ask"), (-1, "taken_bid")):
            d[key] = t[t.side == side].groupby("tick").quantity.sum().reindex(range(10000)).fillna(0).values
        _cache[day, prod] = d
    return _cache[day, prod]


def run(day, threshold, prod="VEGGIE_BASKET", delay=0, share=1.0, score=None, lose_races=False):
    d = data(day, prod)
    z = d["score"] if score is None else score
    lim, pos, cash, lots = LIMIT[prod], 0, 0.0, 0
    av, bv = d["av"], d["bv"]
    if lose_races:
        av, bv = np.maximum(av - d["taken_ask"], 0), np.maximum(bv - d["taken_bid"], 0)
    for t in range(50 + delay, 10000):
        s = z[t - delay]
        target = lim if s >= threshold else -lim if s <= -threshold else pos
        if target > pos:
            q = min(target - pos, int(av[t] * share))
            cash -= q * d["ask"][t]; pos += q; lots += q
        elif target < pos:
            q = min(pos - target, int(bv[t] * share))
            cash += q * d["bid"][t]; pos -= q; lots += q
    return cash + pos * d["fair"][-1], lots


def all_four(day):
    return sum(data(day, p)["score"] for p in SPOT)


if __name__ == "__main__":
    days = ROUND1 + ROUND2 + BOT_FIT + BOT_CHECK
    rows = []

    def add(name, **kw):
        for day in days:
            if "combined" in name:
                kw["score"] = all_four(day)
            pnl, lots = run(day, **kw)
            rows.append(dict(variant=name, day=day, pnl=round(pnl, 1), lots=lots))

    for th in (1.0, 1.5, 2.0, 2.5, 3.0):
        add(f"basket, score {th}", threshold=th)
    add("basket, score 2.0, one tick later", threshold=2.0, delay=1)
    add("basket, score 2.0, three ticks later", threshold=2.0, delay=3)
    add("basket, score 2.0, half the bots' size", threshold=2.0, share=0.5)
    add("basket, score 2.0, a quarter of the bots' size", threshold=2.0, share=0.25)
    add("basket, score 2.0, losing every race", threshold=2.0, lose_races=True)
    add("basket, score 2.0, losing every race, half of what is left", threshold=2.0, lose_races=True, share=0.5)
    for p in ("CARROT", "POTATO", "BROCCOLI"):
        add(f"{p} on its own flow, score 2.0", threshold=2.0, prod=p)
    for th in (2, 3, 4, 5, 6):
        add(f"basket on the combined score of all four, {th}", threshold=float(th))
    R = pd.DataFrame(rows)
    R.to_csv(f"{RESULTS}/follower-sim.csv", index=False)
    R["sample"] = np.select([R.day <= 3, R.day <= 21, R.day <= 29], ["Round 1 (pick)", "Round 2 (hold-out)", "bot 22-29"], "bot 30-36")
    g = R.groupby(["variant", "sample"], sort=False)
    out = pd.DataFrame({"per_day": g.pnl.mean().round(0), "days_up": g.pnl.apply(lambda x: f"{(x > 0).sum()}/{len(x)}"), "lots": g.lots.mean().round(0)})
    print(out.unstack("sample").to_string())
