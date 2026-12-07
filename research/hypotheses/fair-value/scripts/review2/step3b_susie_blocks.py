"""Step 3 follow-up. (a) Is the post hoc sign-flip p for Susie's options (note: 0.0006 from 5,000 draws) stable? Exact
value, a large Monte Carlo check, and how it moves with where the fixed 500-tick block grid starts, with crops merged,
and with longer blocks. (b) Null B for the three players' basket fills against bots only."""
import contextlib
import io

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    import step3_day37 as D

S, exact = D.S, D.exact_signflip
g = S[(S.who == "Susie") & (S.fam == "options")].sort_values("tick")
print("Susie option fills scored:", len(g), "by crop:", g.groupby("crop").size().to_dict(), "| crop sides (+1 buy):", g.groupby("crop")["side"].mean().round(2).to_dict())
print("mean x by crop:", g.groupby("crop")["x"].mean().round(2).to_dict())


def blocks(g, width, start=0, by_crop=True):
    key = ((g["tick"] - start) // width).astype(str)
    if by_crop:
        key = g["crop"].astype(str) + "/" + key
    return g["x"].groupby(key).sum().values


cs = blocks(g, 500)
p0 = exact(cs)
r = np.random.default_rng(11)
hits, n = 0, 0
for _ in range(20):
    sg = r.choice([-1.0, 1.0], size=(200000, len(cs)))
    hits += int(((sg * cs).sum(axis=1) >= cs.sum() - 1e-9).sum()); n += 200000
print(f"note's blocks (crop, tick // 500): {len(cs)} blocks, exact p {p0:.6f}, Monte Carlo {hits}/{n} = {hits / n:.6f}; x 20 looks = {20 * p0:.4f}, x 21 = {21 * p0:.4f}")
# how many of those blocks sit next to another block of the same crop (their 500-tick outcome windows can overlap)?
keys = sorted({(c, int(t) // 500) for c, t in zip(g["crop"], g["tick"])})
adj = sum(1 for c, b in keys if (c, b - 1) in keys or (c, b + 1) in keys)
print(f"blocks with a neighbouring block of the same crop: {adj} of {len(keys)}")
rows = []
for label, kw in (("500 wide, by crop", dict(width=500)), ("500 wide, crops merged", dict(width=500, by_crop=False)),
                  ("1,000 wide, by crop", dict(width=1000)), ("1,000 wide, crops merged", dict(width=1000, by_crop=False))):
    ps, ks, zs = [], [], []
    for start in range(0, kw["width"], 25):
        c = blocks(g, start=start - kw["width"], **kw)        # shift the grid; start - width keeps indices non-negative-free
        ps.append(exact(c)); ks.append(len(c)); zs.append(c.sum() / np.sqrt((c ** 2).sum()))
    ps = np.array(ps)
    rows.append(dict(blocks=label, grid_starts=len(ps), clusters=f"{min(ks)}-{max(ks)}", score=f"{min(zs):.2f}-{max(zs):.2f}",
                     p_min=ps.min(), p_median=np.median(ps), p_max=ps.max(), share_p_x20_under_0_01=float((ps * 20 < 0.01).mean())))
print(pd.DataFrame(rows).to_string(index=False))
# chain definition per crop (the first-run definition, but not linking fills of different crops)
cc = []
for c, gc in g.groupby("crop"):
    gc = gc.sort_values("tick")
    k = np.concatenate([[0], np.cumsum(np.diff(gc["tick"].values) >= 500)])
    cc += list(gc["x"].groupby(k).sum().values)
cc = np.array(cc)
print(f"chain-linked within each crop: {len(cc)} clusters, score {cc.sum() / np.sqrt((cc ** 2).sum()):.2f}, exact p {exact(cc):.4f}")

print("\n(b) basket, 100 ticks: each player against takers that are bots (B02 left out), fills shuffled as in the note's null B")
B = S[(S.fam == "basket") & (S.who != "B02")]
players = ["Susie", "Thomas", "Attis"]
informed = ["B45", "B16", "B04", "B29"]
r = np.random.default_rng(3)
for name in players:
    own = B[B.who == name]["x"].values
    for label, others in (("note's pool: every other taker", B[B.who != name]),
                          ("bots only", B[~B.who.isin(players + ["Frank", "Arien"])]),
                          ("bots without B45/B16/B04/B29", B[~B.who.isin(players + ["Frank", "Arien"] + informed)])):
        pool = np.concatenate([own, others["x"].values])
        draws = np.array([r.choice(pool, size=len(own), replace=False).mean() for _ in range(20000)])
        print(f"{name:7s} mean {own.mean():.2f} | {label}: others' mean {others['x'].mean():.2f} (n {len(others)}), p {float((draws >= own.mean() - 1e-12).mean()):.4f}")
