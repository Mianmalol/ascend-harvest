"""How much of the bots' displayed basket size does a take use?

Per tick and side, the lots printed at or through the bots' best basket quote against the size the bots displayed
there. Reported per day: share of taking ticks that used the whole level-1 size, share that took more than it,
share of prints priced beyond level 1, and the lots printed at the level-1 price beyond its displayed size
(somebody else was resting at the bots' price).

usage: take_size.py   -> results/take-size.csv
"""
from common import *

DAYS = ROUND1 + ROUND2 + (34, 35, 36)

if __name__ == "__main__":
    rows = []
    for day in DAYS:
        t, f, b = prints(day, "VEGGIE_BASKET")
        t = t[t.touch].copy()
        b = b.reset_index(drop=True)
        best = np.where(t.side > 0, b.ask_price_1.reindex(t.tick).values, b.bid_price_1.reindex(t.tick).values)
        t["beyond"] = (t.price.values - best) * t.side.values > 0
        g = t.groupby(["tick", "side"]).agg(lots=("quantity", "sum"), at_l1=("quantity", lambda q: q[~t.loc[q.index, "beyond"]].sum())).reset_index()
        shown = np.where(g.side > 0, b.ask_volume_1.reindex(g.tick).values, b.bid_volume_1.reindex(g.tick).values)
        rows.append(dict(day=day, ticks_with_a_take=len(g), lots=int(g.lots.sum()), mean_size_shown=shown.mean(), mean_lots_taken=g.lots.mean(),
                         share_ticks_whole_size_taken=(g.lots.values >= shown).mean(), share_ticks_more_than_shown=(g.lots.values > shown).mean(),
                         share_prints_priced_beyond_level_1=t.beyond.mean(),
                         share_lots_at_level_1_price_beyond_shown=np.maximum(g.at_l1.values - shown, 0).sum() / g.lots.sum(),
                         share_of_all_size_shown=g.lots.sum() / (b.ask_volume_1.sum() + b.bid_volume_1.sum())))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS, "take-size.csv"), index=False, float_format="%.4f")
    print(out.round(3).to_string())
