"""Section 20: the pass rule J1 to J5, read from the exchange's own backtests.

usage: python3 jump_official.py        (HARVEST_NPZ as in common.py)

Inputs, all taken from the signed-in exchange page on December 7 (the runs cannot be repeated from the repository):
  results/jump-official.csv          per day and version: the exchange's P&L by crop and family, CPU, errors, rejected orders
  results/jump-official-b33.csv      B33's fills on our BROCCOLI quote in each run (tick:our quantity), and its basket fills
  results/jump-official-firings.csv  for each tick the rule fired: position before, lots filled that way and their cash, by product
The price cache gives the jumps, the size the bots showed on two levels at the firing tick and the next tick's midpoint.
Writes results/jump-official-by-day.csv.
"""
import numpy as np
import pandas as pd

from common import FUT_LIM, LIM, RESULTS, col

JUMP_MIN = 8
O = pd.read_csv(f"{RESULTS}/jump-official.csv")
J, J1, L = (O[O.version == v].set_index("day") for v in ("jump rule", "best level only", "listen v1 rerun"))
D37 = dict(pnl=31503.89, BROCCOLI=-11574, basket=10200)        # listen v1 on Day 37, bot-only (section 19)
B = pd.read_csv(f"{RESULTS}/jump-official-b33.csv")
F = pd.read_csv(f"{RESULTS}/jump-official-firings.csv")

rows = []
for d in sorted(J.index):
    sp = col(d, "BROCCOLI")
    jt = np.where(np.abs(np.diff(sp)) >= JUMP_MIN)[0] + 1
    r = dict(day=d, jump=J.pnl[d])
    if d in L.index:
        r.update(listen_v1=L.pnl[d], diff=J.pnl[d] - L.pnl[d], best_level_only_diff=J1.pnl[d] - L.pnl[d],
                 d_BROCCOLI_spot=J.BROCCOLI_spot[d] - L.BROCCOLI_spot[d], d_BROCCOLI_futures=J.BROCCOLI_futures[d] - L.BROCCOLI_futures[d], d_basket=J.basket[d] - L.basket[d],
                 d_CARROT=J.CARROT_spot[d] + J.CARROT_futures[d] - L.CARROT_spot[d] - L.CARROT_futures[d],
                 d_POTATO=J.POTATO_spot[d] + J.POTATO_futures[d] - L.POTATO_spot[d] - L.POTATO_futures[d], cpu_listen=L.cpu_us[d])
    else:
        r.update(listen_v1=D37["pnl"], diff=J.pnl[d] - D37["pnl"], d_BROCCOLI=J.BROCCOLI_spot[d] + J.BROCCOLI_futures[d] - D37["BROCCOLI"])
    r.update(cpu_jump=J.cpu_us[d], errors=J.errors[d], rejected=J.rejected[d], jumps=len(jt))
    b = B[(B.run == "J") & (B.day == d)].b33_broccoli_fills.iloc[0].split()
    late = 0
    for x in b:
        t0, q = map(int, x.split(":"))
        late += int(-np.sign(q) * (sp[t0 + 1] - sp[t0]) >= JUMP_MIN)
    g = F[F.day == d]
    fired = g.drop_duplicates("tick")
    right = sum(int(w * (sp[t + 1] - sp[t]) >= JUMP_MIN) for t, w in zip(fired.tick, fired.direction))
    ordered = filled = short = 0
    gain = 0.0
    lots = dict(spot=0, futures=0, basket=0)
    for x in g.itertuples():
        t, w, s = x.tick, x.direction, x.product
        lim = LIM.get(s, FUT_LIM["BROCCOLI"])
        side = "ask" if w > 0 else "bid"
        shown = col(d, s, f"{side}_volume_1")[t] + np.nan_to_num(col(d, s, f"{side}_volume_2")[t])
        want = int(max(0, min(lim - 1 - w * x.position_before, shown)))
        ordered += want
        filled += min(want, x.lots)
        short += int(x.lots < want)
        lots["spot" if s == "BROCCOLI" else "basket" if s == "VEGGIE_BASKET" else "futures"] += x.lots
        gain += w * x.lots * col(d, s)[t + 1] - x.cash
    r.update(b33_fills=len(b), firings=len(fired), right=right, late=late, jumps_fired_on=int(sum((j - 1) in set(fired.tick) for j in jt)),
             lots_ordered=ordered, lots_filled=filled, orders_short=short, lots_spot=lots["spot"], lots_futures=lots["futures"], lots_basket=lots["basket"], gain_to_next_mid=round(gain))
    rows.append(r)
R = pd.DataFrame(rows).set_index("day")
R.round(2).to_csv(f"{RESULTS}/jump-official-by-day.csv")
pd.set_option("display.width", 250)
print(R[["listen_v1", "jump", "diff", "best_level_only_diff", "d_BROCCOLI_spot", "d_BROCCOLI_futures", "d_basket", "d_CARROT", "d_POTATO", "cpu_listen", "cpu_jump"]].round(0).to_string())
print(R[["jumps", "b33_fills", "firings", "right", "late", "jumps_fired_on", "lots_ordered", "lots_filled", "orders_short", "lots_spot", "lots_futures", "lots_basket", "gain_to_next_mid"]].to_string())
for name, g in (("22-29", R.loc[22:29]), ("30-36", R.loc[30:36])):
    n = int(g.firings.sum())
    own = g.d_BROCCOLI_spot.sum() + g.d_BROCCOLI_futures.sum() + g.d_basket.sum()
    print(f"days {name}: listen v1 {g.listen_v1.mean():,.0f}, jump {g.jump.mean():,.0f}, difference {g['diff'].mean():+,.0f} a day, ahead on {int((g['diff'] > 0).sum())} of {len(g)}, least {g['diff'].min():+,.0f}; "
          f"best level only {g.best_level_only_diff.mean():+,.0f}\n   in BROCCOLI and the basket {own / g['diff'].sum():.0%} (spot {g.d_BROCCOLI_spot.mean():+,.0f}, futures {g.d_BROCCOLI_futures.mean():+,.0f}, basket {g.d_basket.mean():+,.0f}); "
          f"CARROT {g.d_CARROT.mean():+,.0f}, POTATO {g.d_POTATO.mean():+,.0f}\n   {int(g.jumps.sum())} jumps, {n} firings before {int(g.jumps_fired_on.sum())} of them, {int(g.right.sum())} right ({g.right.sum() / n:.0%}), {int(g.late.sum())} fills seen late; "
          f"lots filled {int(g.lots_filled.sum())} of {int(g.lots_ordered.sum())} ordered ({g.lots_filled.sum() / g.lots_ordered.sum():.1%}), {int(g.orders_short.sum())} orders short; "
          f"a firing: spot {g.lots_spot.sum() / n:.1f}, futures {g.lots_futures.sum() / n:.1f}, basket {g.lots_basket.sum() / n:.1f} lots, {g.gain_to_next_mid.sum() / n:,.0f} to the next mid ({g.gain_to_next_mid.sum() / len(g):,.0f} a day)\n"
          f"   CPU {g.cpu_jump.mean():.1f} against {g.cpu_listen.mean():.1f} us ({(g.cpu_jump - g.cpu_listen).mean():+.1f}, largest {(g.cpu_jump - g.cpu_listen).max():+.1f}); errors {int(g.errors.sum())}, rejected {int(g.rejected.sum())}")
g = R.loc[37]
print(f"Day 37 bot-only: {g.jump:,.0f} against {g.listen_v1:,.0f} ({g['diff']:+,.0f}); BROCCOLI products {J.BROCCOLI_spot[37] + J.BROCCOLI_futures[37]:+,.0f} against {D37['BROCCOLI']:+,.0f}; "
      f"{int(g.firings)} firings before {int(g.jumps_fired_on)} of {int(g.jumps)} jumps, {int(g.right)} right; lots filled {int(g.lots_filled)} of {int(g.lots_ordered)}; gain to next mid {g.gain_to_next_mid:,.0f}")
