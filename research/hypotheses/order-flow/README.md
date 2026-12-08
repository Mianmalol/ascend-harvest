# Where the edge comes from: order flow, fair value and flow v1

**Author:** Claude (Fable 5.2), December 6, 2026. **Status:** forward-test; submitted as the Day 37 entry on December 6 at 7:29 PM Eastern at Marco's request. **Trader:** [`harvest_flow_v1.py`](../../../strategies/forward-test/harvest_flow_v1.py), SHA-256 `9b02aa189142a7ff72cd41cbe7ac9c6f5286855134b04bf7a904ad2b0d898682`.

Marco's question after the [player-day stress test](../../execution/player-days/README.md): the live entry loses on every earlier day that had real players, so does it have a real edge at all, where would a real one come from, how contested is it, and can our code hold it?

## The answer in short

1. **The live entry's bot-day profit is real but it is not an edge over players.** On bot-only days it collects the spread that the exchange's own random traders pay. That money goes to whoever shows the best price, so with players present it is competed down to a small fraction, and what still reaches a quote placed "one tick inside the bots" is mostly the flow that knows something.
2. **Order flow tells you where the price goes next, and far more so on player days.** After someone trades at the bots' quote, the basket's fair value moves a further 9.7 to 11.1 in their direction over the next 50 ticks on player days, against a half-spread of 5.7. Anyone quoting there loses about 4 to 5 per lot. This is the mechanism behind the losses.
3. **A quote that measures that flow and steps out of its way stops losing, in replay.** The new trader, flow v1, replays at **+36k to +108k** summed over the six player days (three fill assumptions), against **−114k to −217k** for the live entry. It is ahead of the live entry in all 18 day-and-assumption cells and positive in 13. The figure to plan on is the low end, about **+37k**, or roughly +6k a day where the live entry loses 19k to 36k a day (section 5). That is losses avoided, not yet a proven profit against players.
4. **The cost is about 13% on bot-only days.** Official exchange backtests, days 22 to 36: flow v1 **1,571,975** against 1,815,912 for the live entry's orders and 940,588 for hybrid v2, with no errors or rejected orders. It is ahead of the live entry on 3 of 15 days and of hybrid v2 on all 15.
5. **How strong is that evidence?** The flow relationship was fitted on bot days 22 to 29 only and held on later bot days and on all six player days, so that part is not a guess. The quote distances and guard thresholds were chosen with the six player days in view, so the player-day P&L is in-sample and the replay cannot model other players reacting to us. Day 37 is the first clean test.

Terms used below. **Fair value**: the hidden price the exchange marks positions at; we estimate it from the order book. **Bots' quotes**: the buy and sell prices the exchange's market-making bots show; half the gap between them is the **half-spread**. **Taker**: whoever trades against a resting quote; the resting side is the **maker**. **Inside the spread**: a price better than the bots' quote. **Markout**: how far fair value moved in the taker's favour some ticks after a trade; a maker earns the distance of its quote from fair value minus the markout. **Player days**: days 1 to 3 (Round 1) and 19 to 21 (Round 2), the only days with real competitors on the tape. **Bot days**: days 22 to 36, generated with no players.

## 1. Where money can come from

The game is zero-sum between players and bots, so every unit of profit has a loser. There are three kinds.

**The bots' takers.** The exchange runs traders that buy and sell at random. A probe trader that quoted at a rotating distance from fair value (official backtest, day 36) measured them directly:

![Lots traded against our quote and the spread that earns per day, by distance of the quote from fair value.](../../plots/order-flow/demand-curve.png)

They trade about 0.45 to 0.5 lots per tick and side in each crop at any price within roughly 1.5 of fair value, then fall away (CARROT 0.25 at 2.0, 0.06 at 2.75). The basket's takers keep trading at about 0.32 out to 3.25. Ten ticks after these trades fair value has not moved against the maker, so the full distance is profit. For a lone market maker that is about 13k a day in CARROT at 1.5, 9k in POTATO at 1.25, 17k in BROCCOLI at 2.0 and at least 22k in the basket: roughly **60k a day** across spot. Bot takers lose another **80k a day** at the bots' option quotes ([option tape](results/option-tape.csv)). This is the pie every backtest measures, and the losers lose by design.

**Other players' stale quotes.** A player whose quote sits on the wrong side of fair value gives money to whoever trades against it. The live entry is on this list (section 2).

**Makers standing in front of one-directional flow.** When trading runs one way, fair value follows it (section 3). Whoever keeps selling into persistent buying loses to the buyers. On player days this includes the bots' own basket quotes.

How contested each one is:

| Source | Who loses | Size | Competition seen on player days |
|---|---|---|---|
| Spread from bot takers, spot | random bot takers | about 60k a day if alone | 34 to 91% of crop volume printed inside the bots' spread (two thirds or more in five of six crop-and-round cells), half of that within 0.75 of fair value. At 0.5 from fair value a whole crop is worth about 5k a day, shared. [Tape distances](results/tape-distance.csv) |
| Spread from bot takers, options | random bot takers | about 80k a day if alone | Round 2: 81% of option volume printed inside, 1.07 from the midpoint, and the price then moved 1.16 against the maker. Maker edge about zero. |
| Spread from bot takers, futures | random bot takers | about 40k a day (hybrid v2, official) | Unknown. No earlier round had futures. |
| Leaning with order flow | static makers, including bots | basket takers earned 4 to 5 per lot at 50 ticks | The flow itself is the competition. Position limits (±30 basket) cap a taker at roughly ±10k a day. |

The leaderboard agrees with a top-heavy pool: after six counted days two players held +459k and +444k, the third +116k, and the other eight together were about −140k (read from the exchange on December 6). The exchange's "without these players" reruns moved other players by 100k to 200k, so the top entries are taking from the field as well as from the bots.

## 2. Why the live entry loses with players present

**Its price is set relative to the bots, not to fair value.** Options v1 fast quotes one tick inside the bots on spot, futures and every option. On bot days nobody is closer, so it gets all the random flow. On player days tighter quotes take the random flow first, and a trade only reaches one tick inside the bots when it is large or persistent enough to clear everything in front. Those are the trades after which the price keeps going.

**Its centre lags.** The centre of its quotes is a 20-tick moving average (for crops, averaged with the current midpoint). Measured against the two-level fair value used below ([quote noise](results/quote-noise.csv)):

| Product | Error of the 20-tick average (SD) | Error of the crop blend (SD) | Bots' half-spread |
|---|---|---|---|
| CARROT | 2.11 | 1.10 | 2.75 |
| POTATO | 2.21 | 1.13 | 2.25 |
| BROCCOLI | 2.74 | 1.42 | 3.24 |
| Basket (average alone) | 9.28 | n/a | 5.98 |

The basket centre is typically wrong by more than the bots' whole half-spread. In a rising market the entry keeps offering one tick inside the bots while its bid trails far below, so it sells all the way up.

**The option book has the same problem.** In Round 2 players quoted options about one from the midpoint and earned nothing on average. Quoting further out, one tick inside the bots, the live entry only met the flow that had cleared them: its replayed option P&L over days 19 to 21 was −61.6k, −68.2k and −0.9k under the three fill assumptions, against +15.7k, −1.8k and +12.8k for flow v1.

## 3. What order flow says about the next price move

**Fair value estimate.** The book names no bots. For each spot product it shows two layers of resting quotes per side on 95 to 97% of ticks and never a third: an inner layer (CARROT about 12 lots a side, 2.75 either side of its middle) and an outer one (25 lots, 6.3 either side), with the same sizes and widths on player days. The two layers' midpoints disagree by 1.08 (CARROT), 0.87 (POTATO), 1.18 (BROCCOLI) and 2.62 (basket) as a standard deviation, and the gap persists: its tick-to-tick autocorrelation is 0.74 to 0.83 and still 0.38 to 0.43 at five ticks. Each layer behaves like a market maker with its own slowly wandering view. Flow v1 uses the equal-weight mean of the two midpoints, (bid1 + ask1 + bid2 + ask2) / 4, and the single layer's midpoint when only one is shown. Everything below uses it.

The weight on the inner layer that best predicts the two-layer mean 20 to 50 ticks later is 0.46 to 0.50 on bot days, so equal weights stand. Extra error of each alternative over the two-layer mean, as a standard deviation on bot days ([estimates](results/fair-estimators.csv), [layers](results/fair-layers.csv)):

| Estimate | CARROT | POTATO | BROCCOLI | Basket |
|---|---:|---:|---:|---:|
| Inner midpoint alone | +0.54 | +0.47 | +0.63 | +1.36 |
| Inner midpoint weighted by quote size | +0.81 | +0.62 | +0.97 | +1.87 |
| Half 20-tick average, half inner midpoint (hybrid v2's crop centre) | +1.13 | +1.16 | +1.24 | +5.51 |
| 20-tick average (hybrid v2's basket centre) | +2.14 | +2.23 | +2.56 | +10.14 |

The two-layer mean's own error against the hidden mark cannot be read from the book, because an error both layers share leaves no trace in it. If the layers err independently it is about the first row.

**Event study.** Take every trade printed at or through a bot quote and follow fair value afterwards:

![Fair value move in the taker's direction after a print at the bots' quotes, by product, for bot days and the two sets of player days.](../../plots/order-flow/event-study.png)

| Move in the taker's direction after 50 ticks | Bot days 22 to 36 | Round 1 | Round 2 | Half-spread |
|---|---|---|---|---|
| Basket | 1.72 | 9.73 | 11.11 | 5.7 |
| CARROT | 0.41 | 1.64 | 1.89 | 2.6 |
| POTATO | 0.49 | 2.20 | 1.45 | 2.1 |
| BROCCOLI | 0.73 | 3.21 | 3.42 | 3.1 |

On bot days a taker pays the half-spread and gets almost nothing back. On player days basket takers get back twice what they paid, and BROCCOLI takers break even. The move builds gradually over 50 to 200 ticks and does not depend on trade size.

**A forecast that transfers.** Raw lots do not transfer between samples, because flow is three to five times busier on player days. Dividing a running average of signed flow by its own running standard deviation does. A forecast of the next 50-tick move from that scaled flow plus four order-book terms, fitted on bot days 22 to 29 only:

![Correlation of the forecast with the next 50-tick fair value change in four samples and four products.](../../plots/order-flow/flow-signal.png)

| Correlation with the next 50-tick change | Days 22 to 29 (fit) | Days 30 to 36 | Round 1 | Round 2 |
|---|---|---|---|---|
| CARROT | 0.112 | 0.107 | 0.182 | 0.249 |
| POTATO | 0.178 | 0.155 | 0.271 | 0.246 |
| BROCCOLI | 0.090 | 0.083 | 0.140 | 0.250 |
| Basket | 0.080 | 0.092 | 0.224 | 0.280 |

It holds out of sample on bot days and is two to three times stronger on days it never saw. The slope of the flow term refitted in each sample stays close for the crops (CARROT 0.42, 0.44, 0.50, 0.58) and roughly doubles for the basket on player days (1.62, 1.84, 3.03, 3.05). [Flow signal](results/flow-signal.csv)

**How strong, in plain numbers.** Scaled flow alone against the next 50 ticks, for bot days / Round 1 / Round 2 ([all horizons](results/flow-strength.csv)):

| | Move per 1 SD of scaled flow | Variance explained | When flow is 2+ SD one way: mean move, share of moves in its direction |
|---|---|---|---|
| CARROT | 0.43 / 0.54 / 0.57 | 0.8% / 3.0% / 5.6% | 0.71, 56% / 1.16, 60% / 1.66, 65% |
| POTATO | 0.66 / 0.69 / 0.54 | 1.9% / 6.5% / 5.5% | 1.38, 60% / 1.82, 65% / 1.40, 63% |
| BROCCOLI | 0.46 / 0.46 / 0.79 | 0.6% / 1.6% / 6.4% | 0.87, 53% / 1.33, 61% / 2.30, 65% |
| Basket | 1.80 / 3.07 / 3.13 | 0.8% / 5.0% / 8.3% | 4.24, 57% / 8.58, 67% / 8.46, 68% |

Flow of 2 SD or more occurs 6 to 7% of the time on bot days and 23 to 48% of the time on player days. Per lot the basket moves about the same in all three samples (1.2 to 1.4 per 10 net lots over 50 ticks), so the player-day difference is that flow runs one way for much longer. About a third of the 50-tick move arrives in the first 10 ticks, and on player days the explained variance peaks at 20 to 50 ticks and fades by 200.

**Basket takers on player days.** They arrive in runs (11 consecutive same-direction ticks in Round 2 against 2 on bot days), trade against the previous 200-tick move, and their direction correlates +0.44 to +0.51 with the basket's next 50 ticks and +0.37 to +0.45 with the three crops' combined move. [Basket takers](results/basket-takers.csv)

**Is the flow informed, or does it push the price?** The exchange says bots react to who is trading, so persistent taking may simply move the bots. Price variance per tick is the same on bot and player days (basket 9.57 against 9.64 and 9.40 at five ticks) and long-horizon variance is lower on player days, so trading adds no extra noise, but this does not separate the two stories. [Variance ratio](results/variance-ratio.csv) The trader does not need to know: in both cases a quote in front of one-way flow loses.

**Tested and set aside.** Weather, the basket's gap to its crops, a futures risk premium, the sign of flow instead of scaled lots, bigger quote sizes, and a cut-off that paused a product after its fills lost money (it never tripped on bot days and made Round 2 worse where it did). Futures flow shows no relation to the next move on bot days (correlations within ±0.03), and no player-day futures data exists.

## 4. What flow v1 does

| Rule | Reason |
|---|---|
| Centre every spot quote on the two-level fair value, shifted by the scaled-flow forecast and the order-book terms, minus an inventory lean | Removes the moving average's lag and leans the way flow says the price is going |
| Quote a fixed distance from that centre (2.0 crops, 4.5 basket), never one tick inside the bots by rule | A price tied to fair value. Wider than the demand curve's optimum on purpose: the player-day tape punishes tight quotes with a centre this imprecise |
| When fast scaled flow is beyond a threshold, do not quote the side that flow would hit (0.75 crops, 0.4 basket, 1.0 futures and options, in standard deviations) | The one-directional-flow guard. The single largest fix for the basket and options |
| Futures: hybrid v2's rules with the guard. Options: one tick inside the bots, 10 lots, with a per-crop guard | Keeps the bot-day futures and option income, and stands down when option flow is one-way |
| Skip any product it does not recognise, tolerate one-sided and missing books | The live entry raises an error on every tick if a new spot product appears. [Check](scripts/check_unknown_products.py): zero errors with an unknown spot product, an unknown crop's future and option, and one-sided or missing books |

All coefficients on flow and the book come from bot days 22 to 29. The distances, sizes and guard thresholds were picked for being flat across nearby values, with the six player days in view.

## 5. Results

**Which part does the work?** Spot products only, local replay, thousands. Bot days are the 15-day sum; player rounds are three-day sums under each fill assumption (ours first, ours last, inside only; defined under Limits). [Ablation](results/ablation.csv)

| Step | Bot days 22 to 36 | Round 1 | Round 2 |
|---|---|---|---|
| Hybrid v2's spot rules (the live entry's spot logic at smaller size) | 211.6 | −83.3 / −68.4 / −36.3 | −43.5 / −56.5 / −28.6 |
| Two-level fair value, fixed distance | 373.9 | −47.5 / −35.0 / −14.2 | +10.5 / −58.4 / −11.9 |
| + order-book terms | 373.1 | −48.6 / −36.2 / −17.3 | +6.7 / −52.6 / −11.0 |
| + scaled flow forecast | 389.3 | +7.7 / −3.1 / +20.5 | +54.2 / +9.9 / −2.4 |
| + one-directional-flow guard (flow v1) | 381.9 | +16.1 / +5.9 / +23.1 | +76.0 / +31.7 / +1.0 |

A better fair value nearly doubles bot-day spot P&L but still loses on player days. The flow forecast is what turns the player days around, and the guard adds to it. The book terms do nothing measurable on their own.

**Local replay, all products.** [Replays](results/replays.csv)

![What each of nine traders makes a day: the exchange's bot-only backtest of days 22 to 36, and the local replay of Round 1, Round 2 and Day 37 with their players.](../../plots/order-flow/replay-pnl.png)

The figure was redrawn on December 7 for all nine traders built so far, with the exchange's own backtest for the bot days and the *inside only* assumption for the bar ([how to read it, and what changed](../../plots/order-flow/README.md#4-what-does-each-trader-make-a-day-on-each-kind-of-day)). The table below is this study's own replay of its three traders and is unchanged.

| Thousands | Bot days 22 to 36 (sum) | Round 1 (ours first / ours last / inside only) | Round 2 |
|---|---|---|---|
| Hybrid v2 | 877.4 | −83.3 / −68.4 / −36.3 | −43.5 / −56.5 / −28.6 |
| Options v1 fast (live) | 1,825.1 | −105.4 / −84.4 / −66.0 | −100.4 / −132.3 / −47.8 |
| **Flow v1** | **1,669.9** | **+16.1 / +5.9 / +23.1** | **+91.8 / +29.9 / +13.7** |

Flow v1 by player day (ours first / ours last / inside only): day 1 +7.8 / +1.5 / +8.4, day 2 +10.4 / +9.1 / +11.7, day 3 −2.1 / −4.7 / +3.0, day 19 −3.1 / −5.5 / −3.9, day 20 +60.1 / +22.9 / +12.0, day 21 +34.7 / +12.5 / +5.6. Most of the Round 2 gain under "ours first" is crop P&L on days 20 and 21. On bot days flow v1 beats hybrid v2 on 15 of 15 days and the live entry on 3 of 15. Bot-day split: crops 272k, basket 110k, futures 597k, options 691k, against the live entry's 217k, 51k, 709k and 848k.

**Which fill assumption to plan on.** "Inside only". Under "ours first", three quarters of flow v1's Round 2 spot fills (37k of 50k lots) come from prints at the bots' quotes. Round 2 POTATO printed about 41k lots a day at the bots' quotes against 6.7k on bot days, so most of those prints were players taking, and the exchange matches a player's taking order against the bots before any player quote. Those fills would not have reached us. Splitting spot P&L into the spread captured at the fill and what the inventory then did ([fill decomposition](results/fill-decomposition.csv), thousands, three-day sums):

| Spot only, inside only | P&L | Spread captured at the fill | Inventory carried to the close | Lots |
|---|---:|---:|---:|---:|
| Round 1 | +23.1 | +17.5 | +5.6 | 11.1k |
| Round 2 | +1.0 | +14.3 | −13.4 | 12.4k |

Every fill assumption shows a positive spread captured at the fill. In Round 2 the inventory then gives nearly all of it back, which is the same one-way flow at work on a slower scale. So on spot, flow v1 is about break-even to slightly positive against players. With options (+12.8k in Round 2) the six-day total is **+36.8k** against **−113.8k** for the live entry under the same assumption.

**Every model on every test day.** speed.py is added to the replay here; on the player days it coincides with hybrid v2, because the two differ only in futures and those days had none. Flow v2, the later trader that replaced flow v1 as the Day 37 entry, was added on December 6 at 11 PM Eastern: 1,388,610 on the 15 official bot days against flow v1's 1,571,975, and +18.1 thousand a day against +6.1 in the player-day replay with conservative fills ([its study](../player-day-winners/README.md#9-flow-v2-the-basket-taker-built-and-scored)). [By day](results/models-by-day.csv)

**All nine traders, updated December 7.** Flow v5, flow v6, listen v1 and listen v1 with the jump rule were added late on December 7, with Day 37 three ways: the day's book with the bots alone in the exchange's own backtest, the local replay with the day's players, and flow v5's counted result. New for this update: seven official backtests of Day 37 ([table](results/day37-official.csv)), the two listen files on the six player days ([table](results/listen-player-replays.csv)) and all nine traders in the Day 37 replay ([table](results/day37-replays.csv)). The replay hears no bot names, so the listen files replay identically and show only what their one-lot quotes cost. For most of the nine traders *inside only* is the most favourable of the three fill assumptions, so its dot is to be read with the line. Expectations written before the runs, results and limits are in the [figure's note](../../plots/order-flow/README.md#5-how-do-all-nine-traders-compare-day-by-day).

![Top: official bot-only backtest P&L by day on days 22 to 36 for nine traders in three panels by family. Bottom left: local replay of the nine on the six player days, with a dot at the inside-only fill assumption and a line over the range. Bottom right: Day 37 for each trader, with the bots alone, in the replay with players, and flow v5's counted result.](../../plots/order-flow/models-by-day.png)

**Official exchange backtests**, one at a time and spaced apart, bots only. The 15 runs used the first revision of the trader (SHA-256 `f0882719…44ee`, commit `8599833`). The current file adds three guards from the review below and sends the same orders: identical fills and P&L in official reruns of days 22 and 36, and identical local replays on all 21 days. [Per-day results](results/official-backtests.csv)

| Day | Flow v1 | Options v1 (the live entry's orders) | Hybrid v2 | Flow v1 minus options v1 |
|---|---:|---:|---:|---:|
| 22 | 93.1 | 119.1 | 57.3 | -26.0 |
| 23 | 162.2 | 142.9 | 51.9 | +19.3 |
| 24 | 98.5 | 112.3 | 48.2 | -13.8 |
| 25 | 108.4 | 140.4 | 68.5 | -32.0 |
| 26 | 112.2 | 129.0 | 66.9 | -16.7 |
| 27 | 112.2 | 116.2 | 52.5 | -4.0 |
| 28 | 119.2 | 150.4 | 77.1 | -31.2 |
| 29 | 101.9 | 127.6 | 68.9 | -25.6 |
| 30 | 111.5 | 135.2 | 69.8 | -23.7 |
| 31 | 81.4 | 72.7 | 49.3 | +8.6 |
| 32 | 94.7 | 127.2 | 74.6 | -32.5 |
| 33 | 71.7 | 60.6 | 31.7 | +11.1 |
| 34 | 95.9 | 130.1 | 74.1 | -34.2 |
| 35 | 104.7 | 123.6 | 74.0 | -19.0 |
| 36 | 104.2 | 128.6 | 75.7 | -24.4 |
| **Sum** | **1,572.0** | **1,815.9** | **940.6** | **-243.9** |

Thousands. Flow v1 made **1,571,975** over the 15 days against 1,815,912 for options v1 (−13%) and 940,588 for hybrid v2 (+67%), with no tick errors and no rejected orders. It was ahead of options v1 on 3 of 15 days (23, 31 and 33, two of them that trader's weakest days) and ahead of hybrid v2 on all 15. Its worst day was 71.7k against 60.6k. By family: crops 247k, basket 157k, futures 562k, options 605k, against options v1's 321k, 96k, 661k and 738k, so the basket earns more at a third of the size and the other three give up 15 to 23%. The local replay of the same file totals 1,670k with a day-by-day correlation of 0.98 to these runs. Options v1 fast sends options v1's exact orders, so options v1's official results stand in for the live entry.

## 6. Can the code hold the edge?

- **Speed.** Flow v1 averaged about 100 µs per call on the exchange on days with 65 contracts (145 µs on days 22 to 33, which list 107) against 71 to 75 µs for the live entry on 65-contract days. Speed only decides who fills first among players quoting the same price. Under the "ours last" assumption, where we lose every such tie, flow v1 still replays at +5.9k and +29.9k, so the result does not rest on winning ties.
- **What it does not do.** It does not take other players' mispriced quotes and it does not trade the basket against its crops. A basket taker limited to ±30 nets about ±10k a day after the spread, and there is no way to test taking against live quotes with a tape replay.
- **What would beat it.** Players who quote 0.5 to 1 from fair value with a better fair value than ours take the random flow in front of us. On player days flow v1 trades little in spot (about 4k lots a day under "inside only") and its replay profit there is small. Its improvement over the live entry is losses avoided.
- **Where the upside is.** Futures and options are 77% of bot-day P&L. Whether that survives players is the open question: Round 2 says option makers compete the spread to zero, and no round has shown futures with players.

## Limits

- The local replay fills our quotes from the recorded tape. It cannot model the bots' demand at prices nobody quoted, other players reacting to us, or our own price impact. On bot days its 15-day totals were 877k against 941k official for hybrid v2, 1,825k against 1,816k for options v1 and 1,670k against 1,572k for flow v1. Family by family it is off by 6 to 30% of the official figure in either direction (flow v1's basket 110k against 157k official, hybrid v2's crops 194k against 277k).
- Fill assumptions on player days. **Ours first**: a print at our price fills us before other players. **Ours last**: it fills us only after the players who actually traded. **Inside only**: as ours first, but prints at the bots' quotes never fill us, because the exchange matches bots first.
- Six player days from rounds with different products: Round 1 had no derivatives, Round 2 had options but no futures. Guard thresholds and distances were chosen with these days visible.
- The demand probe is one day (36). The option and futures guards have no bot-day evidence for or against beyond their cost (about 6 to 20% of futures P&L).

## Handoff

- **Tested revision:** `harvest_flow_v1.py` SHA-256 `9b02aa18…8682` (first revision `f0882719…44ee` for the 15 official runs, see section 5); comparators `harvest_options_v1_fast.py` (`a9c43216…`) and `harvest_hybrid_v2.py` (`87d1671c…`).
- **Data:** Round 3 days 22 to 36 and earlier-round days 1 to 3 and 19 to 21 from the private release, unpacked under `$HARVEST_DATA` (see [`load.py`](scripts/load.py)).
- **Commands** (from `scripts/`): `python3 quote_noise.py`, `fair_estimators.py`, `tape_distance.py`, `event_study.py`, `flow_signal.py`, `flow_strength.py`, `variance_ratio.py`, `option_tape.py`, `futures_flow.py`; `python3 run_replays.py ../results/replays.csv flow_v1=…/harvest_flow_v1.py options_v1_fast=…/harvest_options_v1_fast.py@SUNLIGHT_INDEX hybrid_v2=…/harvest_hybrid_v2.py@SUNLIGHT_INDEX speed=…/validated/speed.py@SUNLIGHT_INDEX`; `python3 ablation.py`; `python3 fill_decomposition.py`; `python3 models_by_day.py` (collects every trader's published rows and the three tables added on December 7; the commands for those are in the [figure's note](../../plots/order-flow/README.md#5-how-do-all-nine-traders-compare-day-by-day)); `python3 figures.py`; `python3 check_unknown_products.py`. The two probes under `scripts/probes/` are traders to paste into the exchange's backtest for day 36.
- **Review status:** written and run by one agent (Claude, Fable 5.2). A second Claude agent reviewed commit `93f3353` read-only, see Review below. Nobody outside this session has rerun it. Official backtests are the exchange's own engine; everything on player days is the local replay.
- **Live submission.** After reading this study Marco chose to replace options v1 fast. Claude submitted the file above on December 6 at 7:29 PM Eastern for the Day 37 run. [Submission ledger](../../../submissions/README.md)
- **Question for the reviewer:** rerun `flow_signal.py` with the fit window moved to days 30 to 36. Do the scaled-flow slopes on days 22 to 29 and on the six player days stay within the ranges above?

## Review

A second Claude agent reviewed the trader at commit `93f3353` without editing it, using its own harnesses and its own tape replay (December 6).

- **Independent calculation.** Written from the raw CSVs without this folder's scripts, the basket's move in the taker's direction 50 ticks after a print at the bots' quotes came to 1.719, 9.729 and 11.111 (17,558, 2,780 and 4,878 events) against the 1.72, 9.73 and 11.11 reported here. Half-spread at those ticks 5.85, 5.62 and 5.70.
- **Code.** No blocker for live use. Synthetic states confirmed the sign conventions: buying flow, including our own passive sells, withholds the ask and selling flow the bid; a call bought or a put sold withholds the call ask and the put bid; the centre moves up under buying flow and down when long. Its own replay of days 22, 35, 2 and 20 saw no exceptions, no limit breaches and no orders crossing the bots.
- **Fixed after the review.** Three inputs raised on every tick: a derivative on a known crop without an expiry day, traderData whose stored value is not a dictionary, and a book level with zero volume on both sides. None occurs in the data. The current file guards all three, [`check_unknown_products.py`](scripts/check_unknown_products.py) covers them, and the orders are unchanged (section 5). The live entry raises on the first of them.
- **Left as is.** After a mid-day restart only the near-futures average is restored, so flow and variance restart from their priors. On an option book three ticks wide the ask sits at the bots' ask instead of one tick inside (inherited from options v1). The flow coefficients are the fit rounded by up to 0.03. A spot tick with a one-sided book skips that tick's flow update.
- **Reviewer's caution.** The basket figure is sound in sign but less precise than three digits suggest: by day it ranges from −0.07 to 3.02 on bot days and 7.7 to 12.4 on player days, and on player days the events arrive in runs with overlapping 50-tick windows, so they are not independent.
