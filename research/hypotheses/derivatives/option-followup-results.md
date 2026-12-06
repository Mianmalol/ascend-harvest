# Matched CARROT options added little to the F45 forecast

The gallery shows how a matched CARROT call and put were priced against spot and the F45 future on day 31. The forecast results below test whether options add information about a later price. [Calls and puts figure](../../plots/derivatives/README.md#calls-and-puts)

Adding the recent change in call-minus-put prices reduced five-tick forecast MSE by **0.0295%** versus the future's own history. The rule required more than 2%. The option forecast beat the own-history forecast on two of three days and beat the current midpoint on all three. Keep the existing futures quote strategy. [Frozen specification](option-followup.md) · [Issue 4](https://github.com/Mianmalol/ascend-harvest/issues/4)

| Scoring day | Common anchors / own eligible | Mean futures spread | Current-mid MSE | Own-history MSE | With options MSE | Gain over own, price² |
|---|---:|---:|---:|---:|---:|---:|
| 34 | 1,709 / 1,995 | 6.51 | 10.85957 | 10.79930 | 10.79617 | +0.00312 |
| 35 | 1,736 / 1,995 | 6.47 | 11.47048 | 11.45274 | 11.45701 | −0.00427 |
| 36 | 1,665 / 1,995 | 6.33 | 7.20450 | 7.18186 | 7.17203 | +0.00983 |
| Equal-day mean | 5,110 / 5,985 total | 6.44 | 9.84485 | 9.81130 | 9.80841 | +0.00289 |

Training days 31, 32 and 33 provided 1,795, 1,766 and 1,796 common anchors (5,357 total). All nine expiry-45 strikes qualified on training coverage. At usable evaluation anchors an average of 2.73–2.86 strikes per day also passed the price-change filter on both legs and both endpoints. The extension's equal-day MSE gain versus current midpoint was 0.3702%. The descriptive middle 95% of 10,000 paired 250-tick block resamples for the gain over own history was **−0.01086 to +0.01725 price²**. This interval conditions on the three observed days. It includes effects of either sign. [Daily measurements](results/option-followup-daily.csv) · [Equal-day results and uncertainty](results/option-followup-summary.csv)

The first training split, days 22–29, had zero matching futures. This follow-up used a later training period specifically to study the only crop and explicit expiry with three training days and three subsequent scoring days. The dates had been used in other studies. A true unchanged-price quote refresh cannot be distinguished from a stale quote in these data, and call-minus-put changes can reflect variation in discounting. One maturity over three reused scoring days gives limited evidence about other listed contracts or future regimes. There were no orders, replay or live submission for this diagnostic.

**Reproduction.** Codex derivatives researcher ran the [frozen source at revision bcc049b](https://github.com/Mianmalol/ascend-harvest/blob/bcc049b9d7e22de319f54676c2dd568d0ead88c8/research/edge-study/option_followup.py) after publication to GitHub. NumPy 2.3.5 and pandas 2.3.3 produced the CSVs. The script verifies the frozen Day 37 ZIP hash. The question for independent review is whether strict matched-strike freshness and equal-day fitting reproduce the observed +0.0295% improvement and all three wins versus current midpoint.

```sh
OPENBLAS_NUM_THREADS=1 python3 research/hypotheses/derivatives/option_followup.py data/raw/ascend_algo_round_3_data.zip
```

**Later visual study, December 6.** Across days 22–36, the gap between the options-implied forward and the future mid predicted the future's later move, while the forward did not move toward the future. The test above used five-tick *changes* in call minus put; the gap *level* is a separate signal that is still untested as a trading rule. [Options figures](../../plots/options/README.md#3-who-closes-the-gap)
