"""Step 5: controls the author did not run, all through review2/engine.py.

MAIN (chosen before running): W1 placebo. B45 stays at weight 1 / half-life 200. The three added voices keep W1's
weights and half-lives (0.544/100, 0.371/50, 0.314/20) and their number of fills per day, but carry no information:
  P1  each of B16, B04, B29 keeps its own fills, moved to another time of the same day (circular shift, 1,000-9,000 ticks);
  P2  the same number of fills per day and product, drawn from the uninformed takers B07, B13, B21, B38.
Expectation written before the run: a placebo ends at or under rule v0 (noise voices only add spread cost). If a
placebo recovers half or more of W1's gain over v0 on both blocks, W1's gain is not evidence that the extra names help.
Also run, as side checks: weights taken from days 30-36 instead; B16's weight set just under the threshold (0.49);
W3 / W4 recalculated; the 14b exits applied to W1 instead of v0.
"""
import numpy as np
import pandas as pd
import engine as E

ref = pd.read_csv(f"{E.RESULTS}/weights-by-day.csv").set_index("day")
R0 = pd.Series({d: E.day_total(d, E.V0) for d in E.DAYS})
W = E.lead_weights("22-29")
W1 = pd.Series({d: E.day_total(d, W) for d in E.DAYS})


def line(label, s, base=R0):
    return dict(variant=label, d22_29=round(s.loc[22:29].mean()), d30_36=round(s.loc[30:36].mean()),
                vs_base_22_29=round((s - base).loc[22:29].mean()), vs_base_30_36=round((s - base).loc[30:36].mean()),
                days_above_base=int((s > base).sum()), worst_day=round(s.min()))


rows = [line("R0 rule v0", R0), line("W1 (weights from days 22-29)", W1)]

# ---- P1: time-shifted voices
DRAWS = 40
rng = np.random.default_rng(2037)
p1 = []
for k in range(DRAWS):
    s = pd.Series({d: E.day_total(d, W, shift={b: int(rng.integers(1000, 9001)) for b in ("B16", "B04", "B29")}) for d in E.DAYS})
    p1.append(s)
P1 = pd.DataFrame(p1)                                   # draws x days
rows.append(line(f"P1 placebo: B16/B04/B29 fills moved in time (mean of {DRAWS} draws)", P1.mean()))
g1 = P1.sub(R0, axis=1)
rows[-1]["draws_above_v0_on_both_blocks"] = f"{int(((g1.loc[:, 22:29].mean(axis=1) > 0) & (g1.loc[:, 30:36].mean(axis=1) > 0)).sum())} of {DRAWS}"
print("P1 per draw, gain over v0: block 22-29 mean %.0f (min %.0f, max %.0f); block 30-36 mean %.0f (min %.0f, max %.0f); draws beating v0 on both blocks: %d of %d; "
      "draws reaching W1's gain on both blocks: %d; days above v0 per draw: %.1f (max %d)" % (
          g1.loc[:, 22:29].mean(axis=1).mean(), g1.loc[:, 22:29].mean(axis=1).min(), g1.loc[:, 22:29].mean(axis=1).max(),
          g1.loc[:, 30:36].mean(axis=1).mean(), g1.loc[:, 30:36].mean(axis=1).min(), g1.loc[:, 30:36].mean(axis=1).max(),
          int(((g1.loc[:, 22:29].mean(axis=1) > 0) & (g1.loc[:, 30:36].mean(axis=1) > 0)).sum()), DRAWS,
          int(((g1.loc[:, 22:29].mean(axis=1) >= (W1 - R0).loc[22:29].mean()) & (g1.loc[:, 30:36].mean(axis=1) >= (W1 - R0).loc[30:36].mean())).sum()),
          (P1.gt(R0, axis=1)).sum(axis=1).mean(), (P1.gt(R0, axis=1)).sum(axis=1).max()))

# ---- P2: same counts drawn from uninformed takers' fills
real_heard = dict(E._fill_cache)


def with_fake(d, r):
    f = real_heard[d]
    keep = f[~f.who.isin(("B16", "B04", "B29"))]
    unin = f[f.who.isin(("B07", "B13", "B21", "B38"))]
    fake = []
    for b in ("B16", "B04", "B29"):
        own = f[f.who == b]
        for prod, n in own.groupby("product").size().items():
            pool = unin[unin["product"] == prod]
            if len(pool) == 0:
                continue
            pick = pool.iloc[r.choice(len(pool), size=min(n, len(pool)), replace=False)].copy()
            pick["who"] = b
            fake.append(pick)
    return pd.concat([keep] + fake, ignore_index=True)


p2 = []
for k in range(DRAWS):
    out = {}
    for d in E.DAYS:
        E._fill_cache[d] = with_fake(d, rng)
        out[d] = E.day_total(d, W)
        E._fill_cache[d] = real_heard[d]
    p2.append(pd.Series(out))
P2 = pd.DataFrame(p2)
rows.append(line(f"P2 placebo: same number of fills from B07/B13/B21/B38 (mean of {DRAWS} draws)", P2.mean()))
g2 = P2.sub(R0, axis=1)
rows[-1]["draws_above_v0_on_both_blocks"] = f"{int(((g2.loc[:, 22:29].mean(axis=1) > 0) & (g2.loc[:, 30:36].mean(axis=1) > 0)).sum())} of {DRAWS}"
print("P2 per draw, gain over v0: block 22-29 mean %.0f (min %.0f, max %.0f); block 30-36 mean %.0f (min %.0f, max %.0f); draws beating v0 on both blocks: %d of %d; days above v0 per draw: %.1f (max %d)" % (
    g2.loc[:, 22:29].mean(axis=1).mean(), g2.loc[:, 22:29].mean(axis=1).min(), g2.loc[:, 22:29].mean(axis=1).max(),
    g2.loc[:, 30:36].mean(axis=1).mean(), g2.loc[:, 30:36].mean(axis=1).min(), g2.loc[:, 30:36].mean(axis=1).max(),
    int(((g2.loc[:, 22:29].mean(axis=1) > 0) & (g2.loc[:, 30:36].mean(axis=1) > 0)).sum()), DRAWS,
    (P2.gt(R0, axis=1)).sum(axis=1).mean(), (P2.gt(R0, axis=1)).sum(axis=1).max()))

# ---- side checks
Wb = E.lead_weights("30-36")
print("weights from days 30-36:", {k: round(v[0], 3) for k, v in Wb.items()})
rows.append(line("W1 with weights from days 30-36", pd.Series({d: E.day_total(d, Wb) for d in E.DAYS})))
Wc = dict(W); Wc["B16"] = (0.49, 100)
rows.append(line("W1 with B16's weight 0.49 (one B16 fill no longer acts alone)", pd.Series({d: E.day_total(d, Wc) for d in E.DAYS})))
Wd = dict(W); Wd["B16"] = (1.0, 100)
rows.append(line("W1 with B16's weight 1.0 (B04, B29 still by lead)", pd.Series({d: E.day_total(d, Wd) for d in E.DAYS})))
W3 = {b: W[b] for b in ("B45", "B16")}
W4 = {"B45": (1.0, 200), "B16": (1.0, 100)}
w3 = pd.Series({d: E.day_total(d, W3) for d in E.DAYS}); w4 = pd.Series({d: E.day_total(d, W4) for d in E.DAYS})
rows.append(line("W3 recalculated (author %d / %d)" % (ref.iloc[:, 3].loc[22:29].mean(), ref.iloc[:, 3].loc[30:36].mean()), w3))
rows.append(line("W4 recalculated (author %d / %d)" % (ref.iloc[:, 4].loc[22:29].mean(), ref.iloc[:, 4].loc[30:36].mean()), w4))
rows.append(line("W1 against W4 as the base", W1, base=w4))
for label, kw in (("exit when quiet", dict(exit_units=0)), ("exit 1 look-ahead after quiet", dict(exit_units=1)),
                  ("exit 2 look-aheads after", dict(exit_units=2)), ("thirds at 1, 2, 3", dict(exit_units=1, tiers=3))):
    rows.append(line(f"W1 entry, {label} (base = W1 held)", pd.Series({d: E.day_total(d, W, **kw) for d in E.DAYS}), base=W1))
T = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(T.to_string(index=False))
T.to_csv("/tmp/review2_step5.csv", index=False)
