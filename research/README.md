# Harvest research

**Start with the [plot gallery](plots/README.md)** to explore how spot, futures, options and weather relate. Each figure links to its method and the hypothesis it informs.

The next pricing decision is whether the three spot crops should quote at the current midpoint or halfway between it and the 20-tick EMA. The 50/50 blend is the accepted Day 37 entry. The full midpoint won seven of eight historical comparisons. Days 37–39 supply the first prospective test. [Frozen comparison and advancement rule](hypotheses/crop-pricing/full-midpoint/README.md) · [Submission ledger](../submissions/README.md)

## Findings by trading question

| Question | What the evidence supports |
|---|---|
| How quickly should crop quotes move? | The 50/50 blend beat the starter on all seven bot-only days 30–36. Moving the center while holding quote width fixed kept only 18.8% of the four-day gain. Widening after price movement lost on all seven days. [Matched replays and width control](hypotheses/crop-pricing/README.md) |
| Can CARROT book imbalance pay for a trade? | Crossing in and out after five ticks lost on both buys and sells despite anticipating the direction. A separate passive quote adjustment trailed the starter by 523.38 in four-day validation. [Crossing test](hypotheses/carrot-imbalance/README.md) · [Passive replay](hypotheses/carrot-imbalance/passive-quotes/decision.md) |
| Does the basket follow a gap to its components? | The ten-tick crossing rule fired three times and lost on all three. That retires this entry rule while leaving broader basket relative value unresolved. [Gap test](hypotheses/basket-relative-value/README.md) |
| Does basket trade flow improve basket quotes? | Three rules increased pooled basket P&L. Each missed a prespecified consistency requirement. Gains came from holding different inventories through price moves. [Replay, repeat runs and attribution](hypotheses/basket-flow/README.md) |
| Can other observations forecast a crop? | At 20 ticks, peer returns helped POTATO on seven days but fell below the 2% error-reduction threshold. Weather also missed. At five ticks, all six basket-flow comparisons missed their threshold and all spread-crossing proxies lost. [History, weather and peers](hypotheses/crop-forecasts/spot.md) · [Basket-flow forecasts](hypotheses/crop-forecasts/basket-flow/README.md) |
| Do related contracts forecast futures? | The futures curve and reported maker open interest missed the forecast threshold. The initial options fit had no matching training expiries. A later CARROT F45 test improved error by 0.0295% against a 2% threshold. POTATO and BROCCOLI lacked sufficient matched history. A December 6 visual study found that the *level* of the options-implied forward, not its recent change, is where futures drift back to, and that one future per crop is locked to it. [Curve and coverage](hypotheses/derivatives/curve.md) · [Matched-options follow-up](hypotheses/derivatives/option-followup-results.md) · [Options figures](plots/options/README.md) |
| How are futures scored, and can the futures quotes use it? | The exchange marks every future with 7+ days left at one shared level per crop and day, while their midpoints scatter around it. Quoting those futures around their crop's mean midpoint beat speed.py by +87,030 on days 22–36 (12 of 15 days). Quoting them around the options forward lost 44,568, and same-expiry conversions netted +1,755 on days 31–36 with large daily swings. [Close marks and component tests](hypotheses/derivatives/futures-curve/README.md) · [Figure](plots/futures-marks/README.md) |
| How are options scored, and does trading them pay? | The exchange marks options with Black-76 at the options' own forward and a hidden volatility that differs from the market's by 12–14 vol points (CARROT, POTATO) or 4.5 (BROCCOLI) with no lasting bias, so selling rich options has no edge. Quoting every option one tick inside the bots, with triple-size spot, basket and futures quotes, made 1,815,912 against hybrid v2's 940,588 on days 22–36 (+875,324, ahead on all 15 days, in-sample). [Marks and market making](hypotheses/derivatives/options-mm/README.md) · [Figures](plots/options-mm/README.md) |

## Execution and reproduction

- **Fill quality.** Starter basket fills showed the largest difference in subsequent price movement between sides aligned with and opposed to prior flow. This observation motivated the basket quote experiment. [Order and fill reconstruction](execution/fill-quality/execution.md)
- **Runtime.** The optimized trader reproduced all ordered quotes across 150,000 archived ticks. Its official fill exports and P&L matched the original on days 29 and 36. [Strategy walkthrough and timing](execution/runtime/README.md) · [Independent review](execution/runtime/review.md)
- **Hybrid v2 runtime.** Caching the 19 traded symbols, keeping memory on the instance and writing the traderData backup every 10th tick cut exchange CPU from 65–72 to 36–39 µs per call with identical orders and P&L (about 42 µs with the futures curve). [Changes and checks](execution/runtime/hybrid.md)
- **Queue priority.** A stress test measures how losing inside-spread fills would affect historical five-tick markout. Live players can also change which orders fill and the inventory carried into subsequent ticks. [Queue assumptions and results](execution/queue-priority/README.md)
- **Player days.** A local replay of the earlier rounds' six counted days, when real players traded, lost money for hybrid v2 (−64,902 to −126,795) and options v1 (−113,802 to −216,708) under four fill assumptions, against steady profits on bot-only days in the same replay. Other players quoted inside the bots' spread, mostly ahead of our one-tick-inside quotes, and the orders that reached our price were followed by prices moving against us. [Replay, limits and what players did](execution/player-days/README.md) · [Figure](plots/player-days/README.md)

For a new run, use the existing trading question or execution topic. Record the comparator, days and selection rule before measuring. Keep the reproduction command, compact results and review with that topic. Runnable trader files are indexed by outcome. [Strategy index](../strategies/README.md) · [Working instructions](../AGENTS.md)

## Which days can answer the next question?

| Days | How the research has used them |
|---|---|
| 22–29 | Forecast development, early strategy exploration, then the retrospective full-midpoint comparison. |
| 30–33 | The initial CARROT validation used these days. Later crop-pricing, execution, basket-flow and forecast studies reused them. |
| 34–36 | The initial starter evaluation used these days. Later comparisons used them as a second historical block. |
| 37–39 | Reserved for the frozen full-midpoint versus faster-center decision. Record any exploratory reuse explicitly. The exchange result for Marco’s submitted trader is a separate observation. |
| Round 1 days 1–3, Round 2 days 19–21 | Earlier rounds' counted days with real players. Used once, unchanged traders, for the [player-day stress test](execution/player-days/README.md) on December 6. Different products and bots from Round 3. |

Raw market data and official fills come from the private release. Each study identifies its inputs. An offline forecast measures prediction error, an official replay measures one trader against bots, and a live result includes the other submitted traders. [Archive guide](../README.md#market-history) · [Frozen forward rule](hypotheses/crop-pricing/full-midpoint/README.md)
