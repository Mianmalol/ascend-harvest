# Which starter fills lose value after execution?

The clearest directional signal came from **VEGGIE_BASKET**. When recent public trade flow aligned with the maker’s side, the next five ticks were 1.69 price units better on actual fills than when flow opposed that side. The difference was positive on all four days. Across comparable posted quotes including nonfills, it was 0.93 units. Basket fills against the flow still earned an average 3.44 units to the five-tick midpoint, after capturing 4.95 units at execution. This finding motivated testing a basket quote-center change. A later study measured three variants on reused days. Each missed its consistency criteria. [Basket quote results](../../hypotheses/basket-flow/README.md) [Issue 4](https://github.com/Mianmalol/ascend-harvest/issues/4)

## Directional tests

Figures are equal-day means in price units per unit traded, combining buy and sell strata. Every contrast takes the flow- or EMA-aligned side minus the opposed side. The directional criterion was at least one unit of separation and at least three agreeing days. Basket flow cleared it on observed fills. All other fill contrasts and all opportunity contrasts fell below one unit.

| Spot | Prior flow, filled drift | Positive days | Prior flow, posted drift | EMA gap, filled drift | Positive days | EMA gap, posted drift |
|---|---:|---:|---:|---:|---:|---:|
| CARROT | +0.32 | 4/4 | +0.31 | +0.16 | 3/4 | +0.21 |
| POTATO | +0.14 | 3/4 | +0.20 | +0.12 | 2/4 | +0.29 |
| BROCCOLI | +0.65 | 4/4 | +0.29 | +0.34 | 3/4 | +0.34 |
| VEGGIE_BASKET | +1.69 | 4/4 | +0.93 | +0.36 | 4/4 | +0.27 |

Basket flow’s daily filled-drift contrasts on days 30–33 were +1.60, +0.09, +3.52 and +1.54. Buy quotes averaged +1.63 with 3/4 positive days. Sell quotes averaged +1.75 with 4/4 positive days. On flow-opposed opportunities, the equal-day signed midpoint drift was −0.31 across posted sides and −1.51 per filled unit. Their matched fill rate was 8.25%, versus 7.51% when aligned. The excess negative drift on executed units is consistent with adverse selection. The trade archive and official bot replay are separate records, and the post-trade horizons overlap.

## Width and inventory

The high-travel width screen failed on each product. All **32** high-travel means, one for each product, side and day, had positive five-tick net markout. They ranged from +1.10 to +5.17. Basket had 11,125 eligible filled units in the high-travel group versus 754 in the low-travel group, limiting comparisons. Reducing quote size or increasing width can change fill frequency and the inventory path. The paired official replays in the [protocol](../../hypotheses/crop-pricing/protocol.md) evaluate portfolio P&L.

| Spot | Posted sides | Filled sides | Units filled | Ticks starting at either limit, out of 40,000 | Closing positions, days 30–33 |
|---|---:|---:|---:|---:|---|
| CARROT | 78,935 | 4,977 | 23,304 | 1,065 | −67, −40, −31, −8 |
| POTATO | 79,610 | 4,581 | 21,249 | 388 | +2, −22, +34, −17 |
| BROCCOLI | 78,797 | 5,302 | 19,322 | 1,203 | −3, −14, +4, −13 |
| VEGGIE_BASKET | 73,993 | 3,810 | 11,904 | 6,007 | −26, −26, −24, +10 |

## Reconstruction and support

Each day starts flat. Update the starter’s unskewed EMA from the current two-sided book, then use the pre-fill position to reconstruct the actual order price and size. All 19,143 spot fill rows matched the posted price exactly. Each side’s combined fills respected its quoted size, and every reconstructed closing-tick position respected its limit. Total portfolio fill counts and CARROT end positions and volume also reconcile to the recorded official results. Out of 311,335 posted sides, 160 lacked a same-day midpoint five ticks later. [Order and position audit](results/execution-audit.csv)

- Public flow sums signed print volume on the prior five ticks. A print above its own tick’s midpoint contributes buying pressure, one below contributes selling pressure, and ties contribute zero. Zero flow is neutral. This is an inferred aggressor direction. EMA groups require a discrepancy of at least one price unit. High travel requires that the five absolute midpoint changes ending at the preceding tick exceed half the current spread.
- Capture is maker side times current midpoint minus fill price, with the difference taken before multiplying. Drift is maker side times the midpoint change to tick +5. Net markout is capture plus drift. Each posted side contributes one opportunity drift regardless of execution. Each executed unit contributes one fill drift and its actual capture.
- Within product and day, match on side, whether that side reduces the pre-trade position, exact spread, and price priority inside, at or behind the same-side public touch. Compare only strata containing filled units in both directional groups. Each stratum gets the smaller group’s filled-unit count as its weight for both group means and both populations. This standardizes the opportunity-reference mix to the filled sample. It cannot identify a counterfactual fill.
- Across basket’s 73,993 posted sides, 33,805 had a defined nonzero flow signal and a five-tick target. Of their 5,573 actual filled units, 5,251 fell in strata with two-sided predictor support. Matching gave each group a total weight of 2,039 units over the four days. The full group export includes neutral exposures and raw high/low width outcomes. [Group counts and markout components](results/execution-groups.csv) · [Daily matched results](results/execution-daily.csv) · [Equal-day summaries](results/execution-aggregate.csv)

## Reproduction and review

Codex execution agent implemented this analysis against starter and design revision `8ad12ce`. It uses official starter fills on reused days 30–33 and the frozen Round 3 history. From the repository root, after downloading the release assets, run the following with the paths to the two ZIPs.

```sh
python3 research/execution/fill-quality/execution.py data/raw/ascend_algo_round_3_data.zip data/raw/ascend-day37-validation-fills.zip --out /tmp/harvest-fill-quality
```

The files are ordered by day, product and test. Within the matched outputs, `first` is aligned for directional screens and low for travel. Positive deltas subtract the second group from the first. Group outputs retain each side individually. The next prospective test is whether basket flow separation persists on previously unseen fills, particularly for sells, after matching book and inventory state. Reviewer question: do the starter order reconstruction and the smaller-group weighting reproduce the four daily basket contrasts and their support? [Frozen design](../../hypotheses/crop-pricing/protocol.md) · [Implementation](execution.py)
