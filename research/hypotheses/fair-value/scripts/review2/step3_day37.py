"""Step 3: section 14a recomputed from my37.pkl and the Day 37 price cache, without scorecard.py / luck37.py.

x for one fill = (their side) x (price h ticks later - price at the fill) / half-spread at the fill.
  options: price = mean mid of the crop's futures with 7+ days left, half-spread = mean half-spread of the same
           futures, h = 500, side = +1 for buying a call or selling a put;
  basket / crops: the product's own mid and half-spread, h = 100;  futures: own mid and half-spread, h = 500.
Clusters: "chain" = the name's fills in the family less than h apart are linked (first run of the note);
          "block" = (crop, tick // h) for options and futures (post hoc run of the note); basket and crops keep the chain.
Sign-flip p by cluster is exact (all 2^k sign patterns, meet in the middle) up to k = 40.
"""
import os
import re
import sys
from bisect import bisect_left

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import col, futs  # noqa: E402

DAY = 37
CROPS = ("CARROT", "POTATO", "BROCCOLI")
raw = pd.read_pickle(os.environ.get("HARVEST_NPZ", "/home/user/data/npz") + "/my37.pkl")
we_buy = (raw["buyer"] == "SUBMISSION").values
F = pd.DataFrame({"tick": raw["timestamp"].values // 100, "sym": raw["symbol"].values,
                  "who": np.where(we_buy, raw["seller"], raw["buyer"]), "their": np.where(we_buy, -1, 1),
                  "price": raw["price"].values, "qty": raw["quantity"].abs().values})


def crop_of(sym):
    for c in CROPS:
        if sym.startswith(c + "_") or sym == c:
            return c
    return None


def fam_of(sym):
    if sym == "VEGGIE_BASKET":
        return "basket"
    if sym in CROPS:
        return "crops"
    if re.fullmatch(r"[A-Z]+_F\d+", sym):
        return "futures"
    if re.search(r"_[CP]\d*_\d+$", sym):
        return "options"
    return "other"


F["fam"] = F["sym"].map(fam_of)
F["crop"] = F["sym"].map(crop_of)
H = {"basket": 100, "crops": 100, "futures": 500, "options": 500}
_far = {}


def far_series(c):
    if c not in _far:
        syms = [s for e, s in futs(DAY, c) if e + 1 - DAY >= 7]
        mids = np.array([col(DAY, s) for s in syms])
        halves = np.array([(col(DAY, s, "a1") - col(DAY, s, "b1")) / 2 for s in syms])
        _far[c] = (np.nanmean(mids, axis=0), np.nanmean(halves, axis=0), syms)
    return _far[c]


xs, sides = np.full(len(F), np.nan), F["their"].values.astype(float).copy()
for i, (tk, sym, fam, c, s) in enumerate(zip(F["tick"], F["sym"], F["fam"], F["crop"], F["their"])):
    if fam not in H:
        continue
    h = H[fam]
    if tk + h > 9999:
        continue
    if fam == "options":
        if c is None:
            continue
        m, half, _ = far_series(c)
        s = s * (1 if re.search(r"_C\d*_", sym) else -1)
        sides[i] = s
    else:
        m, half = col(DAY, sym), (col(DAY, sym, "a1") - col(DAY, sym, "b1")) / 2
    xs[i] = s * (m[tk + h] - m[tk]) / half[tk]
F["x"], F["side"] = xs, sides
# was the counterparty the one who crossed? we sold at/above... compare our fill price with the bots' quotes at that tick
bb = np.array([col(DAY, s, "b1")[t] for s, t in zip(F["sym"], F["tick"])])
ba = np.array([col(DAY, s, "a1")[t] for s, t in zip(F["sym"], F["tick"])])
F["we_crossed"] = np.where(F["their"] == -1, F["price"] >= ba, F["price"] <= bb)     # we bought at the bots' ask / sold at their bid
S = F.dropna(subset=["x"]).copy()


def exact_signflip(cs):
    """P(sum of +-cs >= sum cs) over all sign patterns."""
    cs = np.asarray(cs, float)
    k, target = len(cs), cs.sum() - 1e-9
    if k > 40:
        r = np.random.default_rng(1)
        return float(((r.choice([-1.0, 1.0], size=(200000, k)) * cs).sum(axis=1) >= target).mean())
    a, b = cs[: k // 2], cs[k // 2:]

    def sums(v):
        out = np.zeros(1)
        for z in v:
            out = np.concatenate([out + z, out - z])
        return out
    sa, sb = np.sort(sums(a)), sums(b)
    cnt = (len(sa) - np.searchsorted(sa, target - sb, side="left")).sum()
    return float(cnt) / (2.0 ** k)


def clusters(g, how):
    g = g.sort_values("tick")
    h = H[g["fam"].iloc[0]]
    if how == "block" and g["fam"].iloc[0] in ("options", "futures"):
        key = g["crop"].astype(str) + "/" + (g["tick"] // h).astype(str)
    else:
        key = pd.Series(np.concatenate([[0], np.cumsum(np.diff(g["tick"].values) >= h)]), index=g.index).astype(str)
    return g["x"].groupby(key).sum().values, g


def line(name, fam, pool=None):
    g = S[(S.who == name) & (S.fam == fam)]
    out = dict(name=name, family=fam, fills_all=int(((F.who == name) & (F.fam == fam)).sum()), scored=len(g), mean_x=round(g["x"].mean(), 3),
               first_half=round(g[g.tick < 5000]["x"].mean(), 2), second_half=round(g[g.tick >= 5000]["x"].mean(), 2),
               we_crossed_share=round(float(g["we_crossed"].mean()), 2))
    for how in ("chain", "block"):
        cs, _ = clusters(g, how)
        out[f"{how}_clusters"] = len(cs)
        out[f"{how}_score"] = round(cs.sum() / np.sqrt((cs ** 2).sum()), 2)
        out[f"{how}_p_signflip"] = exact_signflip(cs)
    return out


rows = [line("Susie", "options"), line("Attis", "basket"), line("Susie", "basket"), line("Thomas", "basket"),
        line("Thomas", "futures"), line("Attis", "futures"), line("Attis", "crops"), line("Susie", "crops")]
for b in ("B13", "B21", "B07", "B38", "B02"):
    rows.append(line(b, "basket"))
R = pd.DataFrame(rows)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
print(R.to_string(index=False))
R.to_csv("/tmp/review2_step3.csv", index=False)

print("\nBasket fills on Day 37, by counterparty (100 ticks, half-spreads):")
B = S[S.fam == "basket"]
t = B.groupby("who").agg(fills=("x", "size"), mean_x=("x", "mean"), we_crossed=("we_crossed", "mean"), lots=("qty", "sum")).sort_values("fills", ascending=False)
t["se_iid"] = B.groupby("who")["x"].std() / np.sqrt(t["fills"])
print(t.round(2).to_string())
players = ("Susie", "Thomas", "Attis", "Frank")
informed = ("B45", "B16", "B04", "B29")
nb = B[B.who != "B02"]
for label, sel in (("all takers except B02", nb), ("... and not the three seeded players", nb[~nb.who.isin(players)]),
                   ("... bots other than B45/B16/B04/B29", nb[~nb.who.isin(players + informed)]),
                   ("B07 and B38 together", nb[nb.who.isin(("B07", "B38"))]),
                   ("fills where our price was inside the bots' quotes, all names incl. B02", B[~B.we_crossed]),
                   ("B02 fills where we did NOT cross", B[(B.who == "B02") & ~B.we_crossed])):
    print(f"{label}: fills {len(sel)}, mean {sel['x'].mean():.2f}, se(iid) {sel['x'].std() / np.sqrt(max(len(sel), 1)):.2f}")

# Null C in my own words: move the whole series by one offset, wrap inside the scorable part of the day
def null_c(name, fam, draws=5000, seed=5):
    g = S[(S.who == name) & (S.fam == fam)]
    h = H[fam]
    L = 10000 - h
    fwd = {}
    for sym in g["sym"].unique():
        if fam == "options":
            m, half, _ = far_series(crop_of(sym))
        else:
            m, half = col(DAY, sym), (col(DAY, sym, "a1") - col(DAY, sym, "b1")) / 2
        fwd[sym] = (m[h:] - m[:-h]) / half[:-h]
    r = np.random.default_rng(seed)
    obs = g["x"].mean()
    stack = np.array([fwd[s] for s in g["sym"]])                 # fills x L
    idx0, sd = g["tick"].values, g["side"].values
    # identity check: offset 0 must give back the observed mean
    ident = np.nanmean(sd * stack[np.arange(len(g)), idx0])
    offs = r.integers(h, L - h, size=draws)
    vals = np.array([np.nanmean(sd * stack[np.arange(len(g)), (idx0 + o) % L]) for o in offs])
    every = np.array([np.nanmean(sd * stack[np.arange(len(g)), (idx0 + o) % L]) for o in range(h, L - h)])
    return obs, ident, float((vals >= obs).mean()), float((every >= obs).mean()), float(every.mean()), int((every >= obs).sum())


print("\nNull C (time shift), my implementation: observed, offset-0 identity, p from 5,000 random offsets, p over EVERY offset, null mean, offsets as good")
for name, fam in (("Susie", "options"), ("Susie", "basket"), ("Attis", "basket"), ("Thomas", "basket")):
    print(name, fam, [round(v, 4) for v in null_c(name, fam)])
