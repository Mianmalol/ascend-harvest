"""Section 15a: do the look-ahead bots lead as well when they sell as when they buy? Split fixed in the note before the run.

usage: sides.py              (reads HARVEST_NPZ; writes ../results/sides.csv, sides-by-crop.csv)

Fills pooled over the saved official runs of days 22-36. Move = (mid h ticks after the fill - mid at the fill) x the
bot's side, at the bot's own stopping tick, on the product traded. Standard errors treat each day as one observation.
"""
import numpy as np
import pandas as pd

from common import RESULTS, col, named_fills

CASES = [("B45", "spot", 200), ("B45", "basket", 200), ("B16", "spot", 100), ("B04", "spot", 50), ("B29", "spot", 20),
         ("B47", "futures", 1000)]
F = named_fills()
rows, crops = [], []
for bot, kind, h in CASES:
    g = F[(F.counterparty == bot) & (F.kind == kind)].reset_index(drop=True)
    mv, half = np.full(len(g), np.nan), np.full(len(g), np.nan)
    for (d, sym), q in g.groupby(["day", "product"]):
        m, tk, s = col(d, sym), q["tick"].values, q["bot_side"].values
        ix = g.index.get_indexer(q.index)
        ok = tk + h <= 9999
        v = np.full(len(q), np.nan); v[ok] = s[ok] * (m[tk[ok] + h] - m[tk[ok]])
        mv[ix] = v
        half[ix] = (col(d, sym, "a1")[tk] - col(d, sym, "b1")[tk]) / 2
    g["move"], g["half"] = mv, half
    g = g.dropna(subset=["move"])
    g["block"] = np.where(g.day <= 29, "22-29", "30-36")
    g["bot_did"] = np.where(g.bot_side > 0, "bought", "sold")
    for side, a in g.groupby("bot_did"):
        for blk, b in list(a.groupby("block")) + [("22-36", a)]:
            dm = b.groupby("day")["move"].mean()
            rows.append(dict(bot=bot, kind=kind, horizon=h, bot_did=side, days=blk, fills=len(b), mean_move=round(b.move.mean(), 2),
                             se_by_day=round(dm.std(ddof=1) / np.sqrt(len(dm)), 2), share_right=round((b.move > 0).mean(), 3),
                             days_positive=f"{int((dm > 0).sum())}/{len(dm)}", half_spread=round(b.half.mean(), 2)))
        for c, b in a.groupby("crop"):
            for blk, e in b.groupby("block"):
                crops.append(dict(bot=bot, kind=kind, horizon=h, bot_did=side, crop=c, days=blk, fills=len(e),
                                  mean_move=round(e.move.mean(), 2), share_right=round((e.move > 0).mean(), 3)))
R, C = pd.DataFrame(rows), pd.DataFrame(crops)
R.to_csv(f"{RESULTS}/sides.csv", index=False); C.to_csv(f"{RESULTS}/sides-by-crop.csv", index=False)
pd.set_option("display.width", 250)
print(R.to_string(index=False))
print(C.pivot_table(index=["bot", "kind", "crop", "days"], columns="bot_did", values="mean_move").to_string())
