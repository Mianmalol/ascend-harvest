# Order flow and fair value

Five figures from the December 6 diagnosis of why the live entry loses on player days and what a quote tied to fair value and order flow does instead. Player days are Round 1 days 1–3 and Round 2 days 19–21; bot days are Round 3 days 22–36. [Study, tables and limits](../../hypotheses/order-flow/README.md)

## 1. How much do the bots trade at each distance from fair value?

![Left: lots the bots' takers traded against a probe quote per tick and side, flat near 0.45 for the crops until about 1.5 from fair value and then falling, flat near 0.32 for the basket out to 3.25. Right: the spread that flow would earn in a day for a lone market maker, peaking at 13 thousand for CARROT at 1.5, 9 thousand for POTATO at 1.25, 17 thousand for BROCCOLI at 2.0 and still rising at 22 thousand for the basket at 3.25.](demand-curve.png)

**Expected · retrospective.** No expectation was written down before the probe ran. It was designed on the assumption that fill rate falls steadily as the quote moves away from fair value, so that the best distance is a trade-off somewhere inside the bots' spread. A flat section was not anticipated.

**Observed · a departure.** On day 36 (official backtest, one probe trader quoting 15 lots a side in crops and 6 in the basket, distance rotated every 100 ticks, 600 or more quote ticks per point) bot takers traded 0.35–0.58 lots per tick and side in the crops at every distance up to 1.25–1.5 and only then fell away: CARROT 0.25 at 2.0 and 0.06 at 2.75, POTATO 0.13 at 2.0, BROCCOLI 0.41 at 2.0 and 0.20 at 2.5. The basket stayed at 0.29–0.39 out to 3.25. Ten ticks later fair value had not moved against the quote. A lone maker would earn about 60 thousand a day across the four products.

**Possible explanations.** The takers choose a side at random and accept any price up to a reservation distance from fair value. Alternatively the flat section reflects the probe's quote size capping fills rather than demand.

**Test.** Repeat the probe on two other days with half and double the quote size. If lots per tick scale with size inside 1.5, the cap explanation holds.

**Reproduce.** Paste [`p1_demand.py`](../../hypotheses/order-flow/scripts/probes/p1_demand.py) into the exchange backtest for day 36 and save its last log line; [results](../../hypotheses/order-flow/results/probe-demand-day36.csv). Figure: `python3 research/hypotheses/order-flow/scripts/figures.py`.

## 2. Does the price keep moving after someone trades at the bots' quote?

![Four panels, one per product, of the mean fair value move in the taker's direction up to 200 ticks after a print at the bots' quotes. Bot-day lines stay under one quarter of the half-spread. Player-day lines climb to 9.7 and 11.1 for the basket at 50 ticks against a half-spread of 5.7, and to 1.5–3.4 for the crops.](event-study.png)

**Expected · from the player-day stress test.** That study measured basket prints at the bots' quotes on player days with a 50-tick markout of +2 to +7 for the taker, so the expectation was a positive move on player days, mainly in the basket, and near zero on bot days. A move larger than the half-spread would be a surprise.

**Observed · consistent in sign, a departure in size.** At 50 ticks the mean move in the taker's direction was 1.72 (bot days), 9.73 (Round 1) and 11.11 (Round 2) for the basket against a half-spread of 5.7; CARROT 0.41, 1.64, 1.89 (half-spread 2.6); POTATO 0.49, 2.20, 1.45 (2.1); BROCCOLI 0.73, 3.21, 3.42 (3.1). The basket move continues to 14.8 and 13.8 at 200 ticks, builds gradually and does not depend on trade size.

**Possible explanations.** The players who take are informed about the next move. Alternatively their trading pushes the bots' prices, as the exchange says bots react to who is trading. Variance per tick is the same on bot and player days, which does not separate the two.

**Test.** On a live day, compare the move after our own taker-side fills (we know we had no information) with the move after other players' prints. An equal move means impact.

**Reproduce.** `python3 research/hypotheses/order-flow/scripts/event_study.py`, then `figures.py`; [results](../../hypotheses/order-flow/results/event-study.csv).

## 3. Does a flow forecast fitted on bot days hold elsewhere?

![Grouped bars of the correlation between a drift forecast and the next 50-tick fair value change for four products in four samples. The fit sample and the later bot days are close, between 0.08 and 0.18. The two player-day samples are higher, between 0.14 and 0.28.](flow-signal.png)

**Expected · retrospective.** Written after a first attempt in raw lots failed to transfer. With flow divided by its own running standard deviation, the expectation was a similar correlation on days 30–36 and no particular prediction for player days, where flow is three to five times busier.

**Observed · consistent on bot days, stronger than expected on player days.** Fitted on days 22–29 only, the forecast's correlation with the next 50-tick change was 0.112, 0.107, 0.182, 0.249 for CARROT (fit, days 30–36, Round 1, Round 2); 0.178, 0.155, 0.271, 0.246 for POTATO; 0.090, 0.083, 0.140, 0.250 for BROCCOLI; 0.080, 0.092, 0.224, 0.280 for the basket. Samples are 79,600, 69,650, 29,850 and 29,850 ticks per product.

**Possible explanations.** Player flow carries more information per unit of its own variability than bot flow. Alternatively a few long one-way runs on the six player days dominate the correlation.

**Test.** Recompute per day and drop each day's largest run. A correlation that survives in at least five of six days is not a single-run effect.

**Reproduce.** `python3 research/hypotheses/order-flow/scripts/flow_signal.py`, then `figures.py`; [results](../../hypotheses/order-flow/results/flow-signal.csv).

## 4. Does flow v1 stop the player-day losses, and at what cost on bot days?

![Bars of local replay P&L per day for hybrid v2, the live entry options v1 fast and flow v1. On bot days 58, 122 and 111 thousand. On Round 1 player days minus 28, minus 35 and plus 5 thousand. On Round 2 player days minus 15, minus 33 and plus 31 thousand. Whiskers show the range over three fill assumptions.](replay-pnl.png)

**Expected · retrospective.** No expectation was written down before the final replay, and the trader's settings were chosen while watching earlier replays of the same days. The design aim was to give up some bot-day P&L, by quoting wider and standing down under one-way flow, in exchange for losing less than the live entry on player days.

**Observed · consistent with the aim.** Flow v1 replayed at 111.3 thousand a day on bot days against 121.7 for the live entry and 58.5 for hybrid v2. Over the six player days it made +107.9, +35.8 and +36.8 thousand under the three fill assumptions against −205.8, −216.7 and −113.8 for the live entry. It was ahead in all 18 day-and-assumption cells and positive in 13; days 3 and 19 were negative. The +107.9 figure leans on prints at the bots' quotes that would not have reached us, so +36.8 ("inside only") is the one to plan on.

**Possible explanations.** The guard and the flow lean avoid the fills that lose. Alternatively the thresholds are fitted to these six days: they were chosen with the days visible, and the replay cannot show other players reacting.

**Test.** Day 37 onward. Compare flow v1's official bot-only backtest of each new day with the live result of whichever trader is submitted, and split live fills by counterparty.

**Reproduce.** `python3 research/hypotheses/order-flow/scripts/run_replays.py` with the arguments in the [study's handoff](../../hypotheses/order-flow/README.md#handoff), then `figures.py`; [results](../../hypotheses/order-flow/results/replays.csv).

## 5. How do flow v1 and flow v2 compare with every earlier model, day by day?

![Left: official bot-only backtest P&L by day on days 22 to 36; options v1 highest on most days, flow v1 second, flow v2 below flow v1 on every day, hybrid v2 and speed.py lower. Right: local replay on six player days; the three earlier models are mostly below zero under every fill assumption, flow v1's conservative dot is above zero on five of six days and flow v2's on all six.](models-by-day.png)

**Expected · retrospective for the first four models.** Drawn after the results in figure 4 were known, at Marco's request, to put all the models on one page. No new expectation was written for them.

**Expected for flow v2 on the left panel, written before its 12 remaining official runs.** The [flow v2 note](../../hypotheses/player-day-winners/README.md#9-flow-v2-the-basket-taker-built-and-scored) had flow v2 about 7,600 a day behind flow v1 on bot days: 7,609 in the local replay of all 15 days and 7,574 on the three official days run before it was submitted (22, 29 and 36). A gap near that size on the other 12 days would be consistent; a gap twice as large, or flow v2 ahead, would be a surprise. Its player-day replay on the right was already known.

**Observed.** Official bot-only totals for days 22–36: options v1 1,815,912, flow v1 1,571,975, **flow v2 1,388,610**, hybrid v2 940,588, speed.py 853,558. Flow v1 is ahead of options v1 on days 23, 31 and 33 and has the highest worst day (71.7 thousand against 63.1 for flow v2, 60.6, 31.7 and 22.7). In the player-day replay under the conservative assumption, flow v1 makes +8.4, +11.7, +3.0, −3.9, +12.0 and +5.6 thousand on days 1, 2, 3, 19, 20 and 21; hybrid v2 and speed.py are negative on five of six days and options v1 fast on all six. speed.py and hybrid v2 coincide there because they differ only in futures.

**Observed for flow v2 · a departure on the left panel.** Flow v2 is behind flow v1 on all 15 official days, by **12,224 a day** on average (2,017 on day 22 to 20,175 on day 25), not the expected 7,600. It is ahead of options v1 on days 23 and 33 and ahead of hybrid v2 on all 15. The basket leg explains most of it: 847 a day for flow v2 against 10,500 for flow v1. The other three legs together are 2,570 a day lower, from the ticks on which flow v2 sends only its basket order. On the right panel flow v2's conservative dot is above zero on six of six days (+2.4, +20.0, +18.1, +10.5, +19.9 and +37.5 thousand, mean 18.1 against flow v1's 6.1) and above flow v1's on five; day 1 is the exception.

**Possible explanations.** For the first four models, as in figure 4: the flow lean and the guard avoid losing fills, or the settings are fitted to these six days. For flow v2's larger bot-day gap: the local replay credits a basket quote with less of the bots' taking than the exchange does (flow v1's basket leg is 7,301 a day in the replay and 10,500 officially), so it understated what flow v2 gives up; and the three days run first averaged a smaller gap (7,574) than the other twelve (13,387). For flow v2's player-day gain: other traders' one-way basket flow carries information on days with players, or the rule's idea, which came from these six days, fits them by construction.

**Test.** Add each counted Round 3 day to both panels as it runs: the official bot-only backtest of every model and the live result of the submitted one. For flow v2, Day 37's live basket leg is the first number from a day nobody had seen when the rule was written; a live basket leg near zero or negative alongside heavy player flow would count against it.

**Expected for the update of December 7, late evening, written before the new runs.** Marco asked for every side-by-side figure to carry the four newer traders (flow v5, flow v6, listen v1, listen v1 with the jump rule) and to compare all of them on three kinds of day: bot-only days in the exchange's own backtest, the earlier rounds' days with real players in the local replay, and Day 37. Their official results on days 22–36 and the flow traders' player-day replays are already published in their own notes and are only collected here. These cells have not been run:

- *The exchange's bot-only backtest of Day 37* for speed.py, hybrid v2, options v1, flow v1, flow v2, flow v5 and flow v6 (listen v1 made 31,504 there and the jump version 46,573). Day 37's book with bots only is a sixteenth bot day, so each trader should land inside its own range on days 22–36: speed.py 23–76 thousand, hybrid v2 32–77, options v1 61–150, flow v1 72–162, flow v2 63–157, flow v5 73–168, flow v6 75–157. A result outside its range, or options v1 below hybrid v2, would be a surprise.
- *The player-day replay of listen v1 and the jump version* (days 1–3 and 19–21). The tape of those days names nobody, so the trader hears no bot and never follows, and the jump rule cannot fire: the two files should give the same number to the unit. What is left is one lot resting on each side of four products, taken by players and handed back only at the limit. Expected: between −15 and +5 thousand a day under each fill assumption. A day beyond ±20 thousand, or any difference between the two files, would be a surprise.
- *The Day 37 replay with that day's players* for the five earlier traders and, in the same replay, the two listen files (flow v5 at −3.7 thousand and flow v6 at +8.0 thousand under the conservative assumption are published). Expected: hybrid v2 and speed.py below zero; options v1 below hybrid v2, as on every player day so far; flow v1 between −10 and −25 thousand, because it carries flow v5's option quotes without the basket taker; flow v2 within a few thousand of flow v5. In this replay the listen files hear no names, so within ±10 thousand of zero; listen v1's published +5,572 comes from a different replay that feeds it flow v5's real fills with their names.

Nothing is fitted or tuned in this update and no file is changed: every trader runs at its frozen revision.

**Reproduce.** `python3 research/hypotheses/order-flow/scripts/models_by_day.py`, then `figures.py`; [results](../../hypotheses/order-flow/results/models-by-day.csv). Flow v2's rows come from the [official runs](../../hypotheses/player-day-winners/results/flow-v2-official.csv) and [replays](../../hypotheses/player-day-winners/results/flow-v2-replays.csv) in its own study.
