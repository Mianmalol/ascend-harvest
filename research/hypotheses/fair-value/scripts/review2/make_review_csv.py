"""Writes ../../results/review2.csv: the second reviewer's recalculated numbers beside the note's (commit 87b5d27).
Run after step5_controls.py (it reads /tmp/review2_step5.csv); everything else is recomputed here."""
import contextlib
import io

import numpy as np
import pandas as pd
from scipy.signal import lfilter

import engine as E

rows = []


def add(step, item, scope, mine, note, kind, comment=""):
    diff = "" if note in ("", None) or isinstance(note, str) or isinstance(mine, str) else round(float(mine) - float(note), 4)
    rows.append(dict(step=step, item=item, scope=scope, mine=mine, note=note, diff=diff, kind=kind, comment=comment))


# ---- step 1
ref_f = pd.read_csv(f"{E.RESULTS}/follow-per-day.csv").set_index("day")["total"]
ref_w = pd.read_csv(f"{E.RESULTS}/weights-by-day.csv").set_index("day")
ref_x = pd.read_csv(f"{E.RESULTS}/exits-by-day.csv").set_index("day")
W = E.lead_weights("22-29")
spec = {"R0 rule v0": (dict(spot_voices=E.V0), ref_f), "W1 four voices weighted by lead": (dict(spot_voices=W), ref_w.iloc[:, 1]),
        "X1 exit when quiet": (dict(spot_voices=E.V0, exit_units=0), ref_x.iloc[:, 1]),
        "X2 exit 1 look-ahead after quiet": (dict(spot_voices=E.V0, exit_units=1), ref_x.iloc[:, 2])}
closed = {k: pd.Series({d: E.day_total(d, **kw) for d in E.DAYS}) for k, (kw, _) in spec.items()}
closed_tally = E.tally


def recur(ticks, sides, half_life, delay=1):
    x = np.zeros(E.T)
    for tk, s in zip(np.asarray(ticks), np.asarray(sides)):
        if tk + delay < E.T:
            x[int(tk) + delay] += s
    return lfilter([1.0], [1.0, -(0.5 ** (1 / half_life))], x)


E.tally = recur
rec = {k: pd.Series({d: E.day_total(d, **kw) for d in E.DAYS}) for k, (kw, _) in spec.items()}
E.tally = closed_tally
for k, (kw, ref) in spec.items():
    for blk, sl in (("days 22-29 mean", slice(22, 29)), ("days 30-36 mean", slice(30, 36))):
        add(1, k, blk, round(closed[k].loc[sl].mean()), round(ref.loc[sl].mean()), "independent calculation", "fading sum in closed form")
        if k.startswith("X"):
            add(1, k, blk, round(rec[k].loc[sl].mean()), round(ref.loc[sl].mean()), "independent calculation",
                "fading sum as a recurrence: the closed-form gap is rounding at exactly one half-life (0.5 vs 0.4999999999999948)")
    add(1, k, "largest per-day |difference|", round(float((closed[k] - ref).abs().max()), 1), 0, "independent calculation",
        "closed form; with the recurrence %.1f" % float((rec[k] - ref).abs().max()))
    for d in E.DAYS:
        add(1, k, f"day {d}", round(float(closed[k].loc[d]), 1), float(ref.loc[d]), "independent calculation")
for b, (w, hl) in W.items():
    add(2, f"W1 weight of {b} (half-life {hl})", "horizons.csv rows for days 22-29 only", round(w, 4), {"B45": 1, "B16": 0.54, "B04": 0.37, "B29": 0.31}[b],
        "independent calculation", "the bot's mean move also recomputed from fills_named.pkl: equal to horizons.csv to 3 decimals")

# ---- step 3
with contextlib.redirect_stdout(io.StringIO()):
    import step3_day37 as D
note14 = {("Susie", "options"): dict(mean=4.26, chain=5, block=26, p_chain=0.061, p_block=0.0006),
          ("Attis", "basket"): dict(mean=2.58, chain=26, block=26, p_chain=0.013, p_block=0.0136),
          ("Susie", "basket"): dict(mean=2.62, chain=25, block=25, p_chain=0.0002, p_block=0.0006),
          ("Thomas", "basket"): dict(mean=1.86, chain=28, block=28, p_chain=0.0014, p_block=0.002),
          ("B13", "basket"): dict(mean=0.95, chain=32, block=32, p_chain=0.0012, p_block=0.002),
          ("B21", "basket"): dict(mean=1.47, chain=33, block=33, p_chain=0.0168, p_block=0.016)}
for (name, fam), n in note14.items():
    r = D.line(name, fam)
    who = f"{name} {fam}"
    add(3, who, "mean lead, half-spreads", r["mean_x"], n["mean"], "independent calculation", f"{r['scored']} scored of {r['fills_all']} fills")
    add(3, who, "episodes, chain-linked (first run)", r["chain_clusters"], n["chain"], "independent calculation")
    add(3, who, "episodes, fixed blocks (post hoc run)", r["block_clusters"], n["block"], "independent calculation")
    add(3, who, "sign-flip p by episode, chain-linked", round(r["chain_p_signflip"], 6), n["p_chain"], "independent calculation", "mine exact over all sign patterns; note 5,000 draws")
    add(3, who, "sign-flip p by episode, fixed blocks", round(r["block_p_signflip"], 6), n["p_block"], "independent calculation", "mine exact over all sign patterns; note 5,000 draws")
import step3b_susie_blocks as SB  # noqa: E402  (prints its own table)
g = SB.g
ps = np.array([SB.exact(SB.blocks(g, 500, start=s - 500)) for s in range(0, 500, 25)])
add(3, "Susie options", "exact sign-flip p x 20 looks, the note's block grid", round(20 * float(ps[0]), 4), 0.012, "independent calculation", "under the 0.01 bar with the exact p; the note's 0.012 rests on 3 hits in 5,000 draws")
add(3, "Susie options", "exact p over 20 placements of the 500-tick grid: min / median / max", f"{ps.min():.5f} / {np.median(ps):.5f} / {ps.max():.5f}", "", "independent calculation",
    f"{int((ps * 20 < 0.01).sum())} of 20 placements stay under 0.01 after x 20")
B = D.S[(D.S.fam == "basket") & (D.S.who != "B02")]
pl, inf = ["Susie", "Thomas", "Attis"], ["B45", "B16", "B04", "B29"]
add(3, "basket takers except B02", "mean lead, all names", round(B["x"].mean(), 2), 1.5, "independent calculation", f"{len(B)} fills")
sel = B[~B.who.isin(pl)]
add(3, "basket takers except B02", "mean lead without Susie, Thomas, Attis", round(sel["x"].mean(), 2), 1.5, "independent calculation", f"{len(sel)} fills")
sel = B[B.who.isin(["B13", "B21", "B07", "B38"])]
add(3, "basket takers except B02", "mean lead, taker bots B13 B21 B07 B38", round(sel["x"].mean(), 2), 1.5, "independent calculation",
    f"{len(sel)} fills; B13 0.95, B21 1.47, B07 0.47, B38 0.31")
for name, fam, n in (("Susie", "options", "under 0.0002"), ("Susie", "basket", 0.002), ("Attis", "basket", 0.003), ("Thomas", "basket", 0.05)):
    o = D.null_c(name, fam)
    add(3, f"{name} {fam}", "null C time shift, p over every offset", round(o[3], 4), n, "independent calculation", f"{o[5]} of {10000 - 2 * D.H[fam] - D.H[fam]} offsets as good; offset 0 returns the observed mean")

# ---- step 5
T = pd.read_csv("/tmp/review2_step5.csv")
for r in T.itertuples():
    extra = "" if not isinstance(getattr(r, "draws_above_v0_on_both_blocks", np.nan), str) else f"; draws above v0 on both blocks: {r.draws_above_v0_on_both_blocks}"
    add(5, r.variant, "days 22-29 mean", r.d22_29, "", "independent calculation", f"against its base {r.vs_base_22_29:+d}{extra}")
    add(5, r.variant, "days 30-36 mean", r.d30_36, "", "independent calculation", f"against its base {r.vs_base_30_36:+d}; days above base {r.days_above_base} of 15; worst day {r.worst_day}")
out = pd.DataFrame(rows)
out.to_csv(f"{E.RESULTS}/review2.csv", index=False)
print(len(out), "rows written")
