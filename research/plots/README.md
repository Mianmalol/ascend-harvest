# Harvest plot gallery

Pick a question to see the full-size plot, its expected pattern, what actually happened and a way to test the explanation. The first four figures use previously studied Round 3 data; the options set adds ten more, the futures-marks figure shows how the exchange scores futures, the options-mm set shows how options are scored and traded, the player-days figure replays both traders on earlier rounds' days with real players, the order-flow set shows where the spread money comes from, how the price moves after a trade, and the flow v1 trader built on it, and the player-day-winners set shows which side of a trade earns on player days, what following the takers would earn, and where the CPU time goes. [Research by hypothesis](../README.md) · [Archive and download instructions](../../README.md#market-history)

| Spot returns | Spot and futures |
|---|---|
| [![One-tick crop return distributions have a step at zero.](spot-returns/spot-returns.png)](spot-returns/README.md) | [![CARROT spot and its day-45 future through day 31, with their price difference.](derivatives/spot-futures.png)](derivatives/README.md#spot-and-futures) |
| [How often does the midpoint stand still?](spot-returns/README.md) **Departure.** The continuous Gaussian reference predicts zero exact ties. On days 22–29, **23.4–27.4%** of one-tick crop returns were exactly zero. | [Does the future stay above spot?](derivatives/README.md#spot-and-futures) **Consistent with a variable basis.** On day 31, CARROT F45's midpoint moved both below and above spot. The gap (*future minus spot*) ranged from **−178.5 to +85.5**. |

| Calls and puts | Weather and spot |
|---|---|
| [![Prices of a matched CARROT call and put plotted against spot and futures prices.](derivatives/calls-puts.png)](derivatives/README.md#calls-and-puts) | [![Daily differences in crop price moves before and after the start of rain or storm.](weather/weather-prices.png)](weather/README.md) |
| [How do option premiums move with their underlying?](derivatives/README.md#calls-and-puts) **Consistent on day 31.** Higher spot prices generally coincided with higher call premiums and lower put premiums. Both tracked the same-expiry CARROT future more closely than spot. | [Do crops rise after rain begins?](weather/README.md) **Inconclusive.** On days 22–36, **238** distinct wet-weather onsets produced mixed daily results. POTATO's next 20-tick move averaged **0.47 price units less** than its preceding move. |

| Options and the forward | Options vs futures |
|---|---|
| [![One future per crop, the one with 6–8 days to expiry, tracks the options-implied forward every day.](options/anchor-futures.png)](options/README.md#2-which-futures-follow-the-options) | [![Futures close part of their gap to the options-implied forward over the next 20–100 ticks.](options/futures-catch-up.png)](options/README.md#3-who-closes-the-gap) |
| [Which futures follow the options?](options/README.md#2-which-futures-follow-the-options) **Departure, mechanical.** On all 45 crop-days the future with 6–8 days left tracked the put–call-parity forward within **0.04–0.24%**; the others wandered 0.15–7%. Ten option figures, days 22–36. | [Who closes the gap?](options/README.md#3-who-closes-the-gap) **Candidate signal.** Wandering futures closed a median **11%** of their gap to the options' forward within 100 ticks; the forward did not move toward them. |

| Futures close marks |
|---|
| [![Futures with 7 or more days to expiry share one close mark per crop and day; their midpoints scatter around it.](futures-marks/close-marks.png)](futures-marks/README.md) |
| [How does the exchange mark futures at the close?](futures-marks/README.md) **Departure.** Far futures (7+ days) of a crop shared one mark within **±4.4** on all 15 days, while their closing midpoints sat **±27** (shared, SD) and **±7** (per contract, SD) away from it. Hybrid v2 trades the per-contract part. |

| Option market making | Option close marks |
|---|---|
| [![Daily official replay P&L of hybrid v2 and options v1 on days 22-36; options v1 is higher on every day.](options-mm/daily-pnl.png)](options-mm/README.md#2-option-market-making-adds-pl-on-every-day) | [![Volatility inside the exchange's option close marks against the market's closing implied vol; dots straddle the diagonal.](options-mm/mark-vol.png)](options-mm/README.md#1-the-close-mark-uses-a-hidden-volatility) |
| [Does quoting options pay?](options-mm/README.md#2-option-market-making-adds-pl-on-every-day) **Consistent, larger than expected.** Quoting every option one tick inside the bots, with larger spot and futures quotes, made **1,815,912** against hybrid v2's **940,588** on days 22–36, ahead on all 15 days. | [How does the exchange mark options?](options-mm/README.md#1-the-close-mark-uses-a-hidden-volatility) **Departure.** Black-76 at the options' own forward with a hidden volatility that sits **±12–14 vol points** from the market's (mean near zero); the market moves toward it overnight (r = 0.66). |

| Player days |
|---|
| [![Daily replay P&L of hybrid v2 and options v1: positive on all 15 bot-only days, mostly negative on six earlier-round player days; on player days most spot volume printed inside the bots' spread.](player-days/stress-test.png)](player-days/README.md) |
| [Do the traders still earn when other players are trading?](player-days/README.md) **Departure (retrospective).** In a local replay of the six earlier-round player days, hybrid v2 lost **64,902–126,795** and options v1 **113,802–216,708** across four fill assumptions, against **+58,491** and **+121,675** a day on bot-only days. On player days **43–89%** of spot volume printed inside the bots' spread. |

| What the bots pay for | What a trade says about the next move |
|---|---|
| [![Lots the bots' takers trade against a quote at each distance from fair value, flat to about 1.5 for the crops, and the daily spread that would earn alone.](order-flow/demand-curve.png)](order-flow/README.md#1-how-much-do-the-bots-trade-at-each-distance-from-fair-value) | [![Fair value move in the taker's direction after a print at the bots' quotes: small on bot days, larger than the half-spread for the basket on player days.](order-flow/event-study.png)](order-flow/README.md#2-does-the-price-keep-moving-after-someone-trades-at-the-bots-quote) |
| [How much do the bots trade at each distance from fair value?](order-flow/README.md#1-how-much-do-the-bots-trade-at-each-distance-from-fair-value) **Departure (retrospective).** On day 36 bot takers traded **0.35–0.58** lots per tick and side in the crops at any quote within about 1.5 of fair value, worth about **60 thousand** a day across spot to a lone maker. | [Does the price keep moving after a trade at the bots' quote?](order-flow/README.md#2-does-the-price-keep-moving-after-someone-trades-at-the-bots-quote) **Departure in size.** Fifty ticks after a basket print the fair value had moved **9.7–11.1** in the taker's direction on player days against **1.7** on bot days and a half-spread of 5.7. |

| A flow forecast across samples | Flow v1 against the live entry |
|---|---|
| [![Correlation of a drift forecast fitted on days 22-29 with the next 50-tick move, similar on later bot days and higher on player days.](order-flow/flow-signal.png)](order-flow/README.md#3-does-a-flow-forecast-fitted-on-bot-days-hold-elsewhere) | [![Local replay P&L per day of hybrid v2, the live entry and flow v1: flow v1 slightly lower on bot days and positive on player days where the other two lose.](order-flow/replay-pnl.png)](order-flow/README.md#4-does-flow-v1-stop-the-player-day-losses-and-at-what-cost-on-bot-days) |
| [Does a flow forecast fitted on bot days hold elsewhere?](order-flow/README.md#3-does-a-flow-forecast-fitted-on-bot-days-hold-elsewhere) **Consistent, stronger on player days.** Fitted on days 22–29, the forecast's correlation with the next 50-tick move was **0.08–0.18** on bot days and **0.14–0.28** on the six player days. | [Does flow v1 stop the player-day losses?](order-flow/README.md#4-does-flow-v1-stop-the-player-day-losses-and-at-what-cost-on-bot-days) **Consistent with the aim (retrospective).** Local replay over six player days: flow v1 **+36k to +108k** against **−114k to −217k** for the live entry; **111k** against **122k** a day on bot days. Settings were chosen with those days visible. |

| Every model, every test day |
|---|
| [![Official bot-only backtest P&L by day for five models on days 22-36, and their local replay on six player days.](order-flow/models-by-day.png)](order-flow/README.md#5-how-do-flow-v1-and-flow-v2-compare-with-every-earlier-model-day-by-day) |
| [How do flow v1 and flow v2 compare with every earlier model, day by day?](order-flow/README.md#5-how-do-flow-v1-and-flow-v2-compare-with-every-earlier-model-day-by-day) **A departure for flow v2 on bot days; the rest retrospective.** Official bot-only totals for days 22–36: options v1 **1,815,912**, flow v1 **1,571,975**, flow v2 **1,388,610**, hybrid v2 **940,588**, speed.py **853,558**. Flow v2 is behind flow v1 on all 15 bot days by **12,224** a day, against 7,600 expected. In the player-day replay under the conservative fill assumption flow v2 is above zero on six of six days (**18.1 thousand** a day against 6.1 for flow v1); hybrid v2 and speed.py are below zero on five of six and options v1 fast on all six. |

| Who wins on player days | Following the takers |
|---|---|
| [![Takers of the bots' basket quotes gained on all six player days while the resting side of prints inside the spread lost on every day.](player-day-winners/who-wins.png)](player-day-winners/README.md#1-which-side-of-a-trade-wins-on-player-days) | [![A simulated follower holding 30 baskets in the direction of one-way trading earns on player days and about nothing on bot-only days.](player-day-winners/follower-sim.png)](player-day-winners/README.md#2-does-following-the-takers-pay) |
| [Which side of a trade wins on player days?](player-day-winners/README.md#1-which-side-of-a-trade-wins-on-player-days) **Consistent, larger than expected.** Takers of the bots' basket quotes gained **72,641** a day after spread (six-day mean, marked 200 ticks later) and the resting side of prints inside the spread lost **34–92 thousand** a day. On bot days the same takers lose. | [Does following the takers pay?](player-day-winners/README.md#2-does-following-the-takers-pay) **Consistent (simulation).** Holding 30 baskets in the direction of one-way flow earned **+16,177** and **+16,344** a day on the two player rounds, **+14,023** and **+10,110** if it loses every race for the bots' quote, and about nothing on bot days. |

| The cheapest product to cross | Where the CPU time goes |
|---|---|
| [![Half-spread divided by the typical 50-tick move for ten product families, lowest for the basket.](player-day-winners/spread-to-move.png)](player-day-winners/README.md#3-which-product-is-cheapest-to-cross) | [![Flow v1's CPU per call split into spot, futures and options.](player-day-winners/cpu-by-family.png)](player-day-winners/README.md#4-where-does-flow-v1s-cpu-time-go) |
| [Which product is cheapest to cross?](player-day-winners/README.md#3-which-product-is-cheapest-to-cross) **Retrospective.** The basket's half-spread is **0.29** of its typical 50-tick move, against **0.46–0.58** for the crops and **0.70–0.95** for options. | [Where does flow v1's CPU time go?](player-day-winners/README.md#4-where-does-flow-v1s-cpu-time-go) **Consistent.** Of **94.6 µs** per call locally, options take half, futures a third and the four spot products a sixth. |

## Adding a figure

1. **Before looking**, write the market question, expected sign or shape, and what would surprise you. Specify the comparator, contracts, time window and days. Label an expectation formed after seeing the plot as retrospective.
2. **Use the existing topic.** Give the figure a descriptive filename under `research/plots/<topic>/`. The topic README displays the figure next to its interpretation. Link the topic here and link the figure from its research note. Keep the same filename on reruns so shared GitHub links keep working.
3. **Describe the observation in numbers.** Include units, sample size and coverage. Classify the result as **consistent with the expectation**, **a departure**, or **inconclusive**. Record a plausible alternative explanation and a specific follow-up that could distinguish it. Keep null findings visible.
4. **Make it reproducible.** Link the input archive or existing results, give the generating command and include alt text. Run into a temporary output directory when comparing changes. Publish the compact figure and useful summaries alongside the code. Run `python3 tools/check_research.py` from the repository root to catch broken links and figures missing from their topic page.

A price relationship seen at one instant can motivate a forecast. A forecast needs a signal available before the price move, and a trading rule needs a comparison after spreads, fills and inventory costs. Days 37–39 are reserved for the existing midpoint comparison. [Frozen forward test](../hypotheses/crop-pricing/full-midpoint/README.md)
