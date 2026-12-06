# Does the basket trade toward the recent value of its components?

**Status.** Exploration complete. The primary rule failed its gate. A separate Codex reviewer reproduced the trades with an independent pandas calculation. Author: Codex basket researcher. The protocol below was recorded before computing primary results. This experiment used only the price files for days 22–29. It stopped before validation. Later studies used days 30–36. [Subsequent crop-pricing study](../crop-pricing/README.md) [Issue 2](https://github.com/Mianmalol/ascend-harvest/issues/2)

**Hypothesis.** When the difference between the basket midpoint and the weighted component midpoints moves unusually far from its recent level, the basket moves back within ten ticks by enough to pay both spreads. Weight CARROT, POTATO and BROCCOLI by 2, 3 and 1 as a candidate predictor based on the storage recipe. No conversion or known fair-price relationship is assumed.

**Comparison.** On a fixed ten-tick grid starting at tick 100, calculate the gap relative to the mean of the immediately preceding 100 intraday gaps. Require synchronized, two-sided, positive-size quotes for all four products throughout this lookback and at entry. Buy one basket at the ask when the centered gap is at or below minus twice the current full basket spread. Sell one at the bid when it is at or above twice the spread. Flatten at the opposite best quote ten ticks later within the same day. The matched baseline chooses long or short with equal probability on the same entries, with its expected proceeds calculated exactly. As diagnostics, report signed basket midpoint movement and the change in the basket/component gap in the predicted direction. The latter can come entirely from the components.

**Success criterion.** Advance to an independent review and possible validation only if round-trip proceeds are positive and exceed the matched baseline on at least six of eight days and on a pooled per-trade basis. Report counts on both sides. This is an exploration gate before carry and official replay.

**Additional diagnostic, specified after the primary run.** The two-spread cutoff fired three times. To distinguish scarce extreme events from broad gap adjustment, measure the same outcomes at every grid entry with a nonzero centered gap, taking the direction opposite its sign. Use the original grid, lookback and horizon. This descriptive calculation was selected after seeing the primary sample size. The primary gate and decision stay fixed.

## Results

Each day had 989 eligible grid entries. All entries used by either comparison had a quoted exit. Amounts below are mean seashells per one-unit round trip, before carry. A dash denotes zero trades. Positive signed gap change means movement toward the entry-time mean in the initially predicted direction.

| Day | Primary longs / shorts | Primary proceeds | Matched baseline | All-gap trades | Signed gap change | Signed basket change | All-gap proceeds |
|---|---:|---:|---:|---:|---:|---:|---:|
| 22 | 0 / 0 | — | — | 989 | 1.24 | 0.58 | -11.42 |
| 23 | 0 / 0 | — | — | 989 | 1.35 | 0.59 | -11.29 |
| 24 | 0 / 0 | — | — | 989 | 1.24 | 0.80 | -11.20 |
| 25 | 0 / 0 | — | — | 988 | 1.40 | 0.28 | -11.65 |
| 26 | 1 / 0 | -17.00 | -11.00 | 989 | 1.29 | -0.10 | -12.11 |
| 27 | 0 / 0 | — | — | 989 | 1.38 | 0.87 | -11.06 |
| 28 | 0 / 1 | -15.00 | -9.50 | 989 | 1.35 | 0.47 | -11.49 |
| 29 | 1 / 0 | -4.00 | -12.00 | 989 | 1.46 | 0.48 | -11.37 |
| Pooled | 2 / 1 | -12.00 | -10.83 | 7,911 | 1.34 | 0.50 | -11.45 |

**Decision.** Retire this ten-tick basket-crossing rule at exploration. It made three losses. In the all-gap diagnostic, the basket moved an average 0.50 seashells in the predicted direction, while the expected cost of crossing at entry and exit was 11.94. Weighted component movement accounted for the other 0.84 of signed gap change. The daily mean proceeds were negative on all eight days.

**Limitations.** Three triggered trades give little information about extreme events. The all-gap estimate describes adjacent ten-tick periods within eight days. Its count overstates the number of independent market conditions, and unstable recipe weights or a different horizon could change the relationship. The quote calculation assumes the displayed one-unit price is available when trading. It omits carry, latency, market impact and exchange replay. It measures an unhedged basket trade.

## Reproduction and handoff

The tested implementation is `research/hypotheses/basket-relative-value/basket.py`, SHA-256 `b3b642fd7e7c9fd2178407f2ec3e51885a126bf08f93f7779775bcaa88d3cc7b`, developed on base `5b544fda3b9e4517a795e2c48be10107d7336a7c`. The archive matched the README checksum. From the repository root, with Python 3.10+ (tested 3.13.9), run both commands.

```sh
python3 research/hypotheses/basket-relative-value/basket.py data/raw/ascend_algo_round_3_data.zip
python3 research/hypotheses/basket-relative-value/basket.py data/raw/ascend_algo_round_3_data.zip --all-gaps
```

**Reviewer question.** Can an independent join of the four timestamped books reproduce the three primary trades and their executable proceeds on days 26, 28 and 29? If the counts differ, check whether the entry tick was included in the 100-tick reference mean and whether ten ticks were treated as 1,000 timestamp units.

**Independent review, December 5.** A separate pandas timestamp join found 989 eligible entries each day and three trades. On day 26 the long entered at tick 5010 at 7010 and exited at 6993. On day 28 the short entered at tick 7670 at 6027 and covered at 6042. On day 29 the long entered at tick 4470 at 5927 and exited at 5923. All exits occurred ten ticks after entry. The pooled proceeds and matched comparison reproduced.
