# Who wins on player days

Four figures from the December 6–7 study of where the money goes when other players are trading and what we are missing. Player days are Round 1 days 1–3 and Round 2 days 19–21; bot days are Round 3 days 22–36. [Study, tables, protocol and limits](../../hypotheses/player-day-winners/README.md)

## 1. Which side of a trade wins on player days?

![Bars for each of the six player days. Takers of the bots' basket quotes gained 14 to 128 thousand a day, takers of the bots' crop quotes gained 8 to 30 thousand on five days and lost 43 thousand on one, and the resting side of prints inside the spread lost 34 to 92 thousand on every day.](who-wins.png)

**Expected.** Written before the split was computed: takers at the bots' quotes gain on player days, because the earlier [order-flow study](../../hypotheses/order-flow/README.md) had shown the price continuing after such prints. The size, the product split and the resting side's result were not predicted.

**Observed · consistent, larger than expected and concentrated in the basket.** Takers of the bots' basket quotes gained 72,641 a day after spread (six-day mean, marked 200 ticks later; 67,551 at the close) on 8,472 lots a day. Crop takers gained 11 thousand a day between them. The resting side of prints inside the spread lost 34–92 thousand on every day. On bot days 30–36 basket takers lose 16,658 a day.

**Possible explanations.** The takers hold a signal that is not in the order book. Or their own buying moves the bots' prices, so part of the move after a print is caused by the print. Or fair value estimated from the book lags, which would flatter any taker; this last one cannot explain gains that persist to the close on five days of six.

**Test.** The fixed-schedule impact probe in the study's section 6: if the bots' prices follow a scheduled taker with no signal, the second explanation holds.

**Reproduce.** `python3 research/hypotheses/player-day-winners/scripts/money_flow.py`, then `figures.py` in the same folder; [table](../../hypotheses/player-day-winners/results/money-flow-spot.csv).

## 2. Does following the takers pay?

![Left: on six player days a simulated follower holding 30 baskets earns 6 to 26 thousand a day, 21 to minus 1 thousand if it loses every race for the bots' quote, against flow v1's replay of minus 4 to plus 12 thousand. Right: on fifteen bot-only days the same rule averages plus 0.6 thousand.](follower-sim.png)

**Expected.** Written before the simulation: positive on player days and about zero on bot days, because the flow score explained more of the next move on player days. No size was predicted. The threshold was to be picked on Round 1 and Round 2 scored with it.

**Observed · consistent.** +16,177 a day on Round 1 and +16,344 on Round 2, positive on all six days; +3,163 and −2,369 on the two bot-day blocks. Losing every same-tick race to the takers already in the file leaves +14,023 and +10,110 (day 19 turns to −1 thousand). A version with every number fitted on bot days earned +13,419 and +9,634.

**Possible explanations.** The follower rides the same moves as the takers one tick late. Or the result leans on the simulation's assumptions: no effect of our orders on prices, and the bots' displayed size being available to us. The table for both rounds was printed together, so Round 2 was not a blind hold-out.

**Test.** Live fills on Day 37 onward for a frozen follower, compared with its official bot-only backtest on the same day, which should be near zero.

**Reproduce.** `python3 research/hypotheses/player-day-winners/scripts/follower_sim.py` and `book_signal.py`; [table](../../hypotheses/player-day-winners/results/follower-sim.csv).

## 3. Which product is cheapest to cross?

![Horizontal bars of the half-spread divided by the typical 50-tick move for ten product families: 0.29 for the basket, 0.37 for CARROT and BROCCOLI futures, 0.46 to 0.58 for the crops and POTATO futures, 0.70 to 0.95 for options.](spread-to-move.png)

**Expected · retrospective.** Drawn after the money-flow split had already pointed at the basket, to ask whether the basket is simply the cheapest product to take.

**Observed.** On bot days 34–36 the basket's half-spread is 6.0 against a typical 50-tick move of 20.8 (ratio 0.29). The crops are at 0.46–0.58, CARROT and BROCCOLI futures at 0.37, options at 0.70–0.95. The basket's exposure bought through the crops costs a half-spread of 15.5.

**Possible explanations.** The bots quote the basket with a spread narrower than the sum of its parts. Or the basket's moves are inflated by its premium wandering (SD 10–12), which a taker cannot hedge away.

**Test.** Repeat the ratio at 200 ticks and after removing the premium's own movement; if the basket's advantage disappears, it was premium noise.

**Reproduce.** `python3 research/hypotheses/player-day-winners/scripts/structure.py`; [table](../../hypotheses/player-day-winners/results/spread-to-move.csv).

## 4. Where does flow v1's CPU time go?

![One stacked bar of flow v1's local CPU per call: 16 microseconds for the four spot products, 32 for fifteen futures, 48 for forty-six options.](cpu-by-family.png)

**Expected.** Written before timing: options dominate, because 46 of the 65 products are options. The futures' share was not predicted.

**Observed · consistent.** 94.6 µs per call locally with all 65 products, 47.0 without options, 15.5 with spot only. Options take half, futures a third, spot a sixth.

**Possible explanations.** Time scales with the number of products handled (about 1.3 µs per derivative). Removing a family also removes its fills and bookkeeping, so a family's share includes work that a cached-order design would still need on refresh ticks.

**Test.** Time a prototype that refreshes options every fourth tick and re-sends remembered orders in between, on the exchange, and compare with the 59 µs the arithmetic predicts.

**Reproduce.** `python3 research/hypotheses/player-day-winners/scripts/cpu_by_family.py`; [table](../../hypotheses/player-day-winners/results/cpu-by-family.csv).
