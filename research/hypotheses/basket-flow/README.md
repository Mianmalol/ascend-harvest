# Does recent basket order flow help?

**All three basket quote changes missed the selection rule.** Each increased aggregate basket P&L across seven historical days, but none won consistently enough across the two blocks. The crop forecasts also missed the required improvement. This study kept faster-center as the incumbent and restored the starter in the exchange editor after testing. The exchange later accepted its optimized implementation for Day 37. [Faster-center control](../../../strategies/validated/center.py) · [Frozen protocol](protocol.md) · [Submission record](../../../submissions/README.md) · [Issue 5](https://github.com/Mianmalol/ascend-harvest/issues/5)

## Moving basket quotes

Inferred buy flow means that more units printed above the preceding basket midpoint than below it. Prices exactly at that midpoint contribute zero signed units. We look back five completed ticks. For example, if the control would post a bid of 100 and ask of 106 and recent flow is positive, the two-sided rule posts 101 / 107. The exposed-side rule posts 100 / 107. The persistence rule posts 101 / 107 only if two separate ticks show net buying and none show net selling. This is an illustration before any passive price clamp. Each alternative sizes orders like the control. [Runnable implementation](../../../strategies/mixed/basket_policy.py)

The table reports official **basket P&L differences** against the same faster-center trader in standalone bot-only replays. A win is a positive daily increment with at least 20 actual changed quote ticks. Each active arm met the activity minimum on every day. The protocol required positive basket and portfolio sums in both blocks, at least three then two basket wins, and positive basket gain after dropping the best day. [Raw replay cards transcribed as CSV](results/replays.csv) · [Repeat results](results/repeats.csv) · [Selection code](score_quotes.py)

| Basket rule | Days 30–33 | Wins | Days 34–36 | Wins | Seven-day gain | Gain excluding best day |
|---|---:|---:|---:|---:|---:|---:|
| Shift both quotes | +6,096.14 | 3/4 | +412.02 | 1/3 | +6,508.16 | +1,179.02 |
| Move exposed quote outward | +5,548.23 | 3/4 | −137.75 | 2/3 | +5,410.48 | +2,839.17 |
| Require repeated pressure | −62.40 | 2/4 | +474.99 | 2/3 | +412.59 | −11.63 |

Portfolio increments for the two blocks were +6,095.48 / +400.27, +5,546.43 / −141.71, and −59.08 / +471.84, respectively. All three pooled totals were positive. For the two-sided shift, day 33 contributed +5,329.14 of the +6,508.16 basket gain, or 82%. The late block still made +412.02 because a single +1,858.18 beat two losing days in aggregate.

### Where did P&L come from?

Each fill can earn an execution gain relative to the public midpoint, and the inventory it leaves can subsequently gain or lose with that midpoint. For example, buying at 100 against a midpoint of 102 earns two units of execution gain. Carrying that unit through a move from 102 to 105 adds a further three. The realized path depends on how much was bought and how long it was held. Our decomposition sums those contributions, then reconciles to the exchange's official close. [Fill-by-fill accounting method](fill_audit.py) · [Daily attribution](results/fill-attribution.csv)

| Seven-day increment over control | Execution gain at fill | Gains while holding inventory | Official mark/carry residual | Official basket P&L |
|---|---:|---:|---:|---:|
| Shift both | −8,547.00 | +15,067.50 | −12.34 | +6,508.16 |
| Move exposed quote | −7,844.50 | +13,260.50 | −5.52 | +5,410.48 |
| Require repeated pressure | −609.00 | +1,021.50 | +0.09 | +412.59 |

Every alternative earned less aggregate execution gain than the control on every day. Each carried a different sequence of positions through basket price moves. Those paths explain the higher seven-day P&L. They leave open whether the result would recur on new paths. For the exposed-side rule, volume fell from 20,804 to 19,070 units, while end-of-tick time at a position limit fell from 8,829 ticks to 6,883. All four policies reached a basket limit on every day.

## Forecasting the individual crops

We fitted models on days 22–29 and scored 13,258 five-tick, nonoverlapping anchors per crop on days 30–36. Each model already knew about the crop's own book and recent price/flow, basket returns and the other crops. We then added either the five-tick signed volume or a 20-tick, recency-weighted measure of buying pressure. The six comparisons reduced mean squared error by 0.005% to 0.251% across the two blocks, against a required 2% in each. The strongest case, five-tick volume for BROCCOLI, improved error by 0.149% then 0.251%. Following that signal by crossing in and out five ticks later averaged −6.46 and −6.50 price units. The forecast analysis uses the archived market tape. The official trader saw fewer prints. [Full six-model comparison, controls and execution assumptions](../crop-forecasts/basket-flow/README.md)

## Verification and limitations

- Each official run included 10,000 ticks. The three alternatives actually changed orders on 22,928, 20,583 and 1,964 ticks across seven days, respectively. No passive clamp activated. For the exposed-side rule, position limits left no exposed-side order to move on 2,361 otherwise signaled ticks. The largest observed state was 1,948 characters. Across the primary runs, maximum per-call CPU was 4.42 ms (5.45 ms including repeats), within the competition's 400 ms limit. Player queue effects are absent from bot-only replay.
- Control tape contained 6,205 basket prints across seven days. Every basket print in all primary runs arrived one tick after its source, and both IDs appeared anonymous. The first day contained 866 prints for the control, 924 for the two-sided rule and 1,352 in the market archive. Hence a policy change can change the sequence of trades the replay trader next observes. P&L differences measure the full policy in the simulated market. An archive-only replay would use different input. [Runtime counters](results/replays.csv) · [Archive counts](results/basket-tape.csv)
- All seven control fill exports matched the earlier faster-center exports byte-for-byte. Four additional day-30 repeats, one per arm, matched their first runs byte-for-byte. Export rows, volumes, positions, and all 32 checksums were verified. The reviewer tested all four policies on 700 synthetic ticks and independently reproduced 168 daily forecast errors from the original archive using a separate ridge implementation. Claude reviewed the study design before measurement. [Quote reference](independent_quotes.py) · [Forecast reference](../crop-forecasts/basket-flow/independent_forecast.py)
- Day 30–36 data and the baseline had already influenced earlier research. There are only seven market paths here, regardless of how many individual quotes or forecasts they generated. None of the basket or crop rules qualified for this study’s forward confirmation on days 37–39. [Prospective criteria](protocol.md#fresh-evidence)

Claude also reviewed the daily increments and crop scores after testing. It agreed that all three quote rules failed and that Monday's choice should remain the incumbent. It flagged the difference between archived and replay tape and suggested tracking the two-sided shift on genuinely new days. The cause of the tape difference and its effect on a live score are unknown. We used the computed CSV total of +474.99 for the final three persistence-rule days. The after-study review used summary data, while the separate agent's reproductions used the frozen archive and official exports.

## Reproduce

Download the frozen market archive and `ascend-basket-flow-fills.zip` into `data/raw` from the [private data release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs). The 32-export archive SHA-256 is `a4e2247e0ce9ea335751a46af9805f1c2cfd5dac13eff4f0103a78278957d0af`. Primary files use `{arm}/day_{day}.csv`; repeats are in `repeat/{arm}/day_30.csv`. In the exchange editor select the desired MODE in the runnable trader. SHA-256 fingerprints of official editor downloads had prefixes `9fdb4d5e`, `42f3f0a4`, `f17fc2ce`, and `f2f6558a` for control, translate, retreat and confirmed, respectively. [Source freeze](https://github.com/Mianmalol/ascend-harvest/commit/9979297)

```sh
python3 research/hypotheses/basket-flow/score_quotes.py research/hypotheses/basket-flow/results/replays.csv --daily
python3 research/hypotheses/basket-flow/score_quotes.py research/hypotheses/basket-flow/results/replays.csv
python3 research/hypotheses/basket-flow/fill_audit.py data/raw/ascend_algo_round_3_data.zip data/raw/ascend-basket-flow-fills.zip research/hypotheses/basket-flow/results/replays.csv /tmp/attribution.csv
python3 research/hypotheses/crop-forecasts/basket-flow/component.py data/raw/ascend_algo_round_3_data.zip --out /tmp/crop-forecast
python3 research/hypotheses/crop-forecasts/basket-flow/independent_forecast.py data/raw/ascend_algo_round_3_data.zip
python3 research/hypotheses/basket-flow/independent_quotes.py data/raw/ascend_algo_round_3_data.zip
```
