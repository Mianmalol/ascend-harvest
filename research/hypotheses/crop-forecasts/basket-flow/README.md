# Does basket trade flow predict the next five ticks in each crop?

**Keep the existing crop quotes.** Neither basket-flow signal met the frozen 2% forecast-error improvement threshold for any of the three crops. Five-tick basket volume helped BROCCOLI the most. Its reduction in mean squared error was 0.149% on days 30–33 and 0.251% on days 34–36. It won two days in each block. Its signed five-tick price movement averaged +0.016 and +0.037 units, respectively. Buying at the ask or selling at the bid and crossing back five ticks later averaged −6.464 and −6.501. The separate official basket-quoting experiment measures a different outcome. [Protocol](../../basket-flow/protocol.md) · [Issue 5](https://github.com/Mianmalol/ascend-harvest/issues/5)

## All six comparisons

The table gives the percent reduction in equal-day mean squared error (MSE) against the same controls-only model. Each cell with two values gives days 30–33 followed by days 34–36. Signed move and one-unit round-trip proceeds are price units per nonzero signal, averaged first by day. Holm probabilities adjust the one-sided whole-day sign-flip comparison for six tests on seven reused days. [Block scores and benchmarks](results/component-summary.csv) · [Per-day errors, side-specific returns and episode diagnostics](results/component-daily.csv)

| Crop | Basket flow | MSE reduction (%) | Days improved | Holm p | Signed move | Crossing proceeds |
|---|---|---:|---:|---:|---:|---:|
| CARROT | Five-tick volume | 0.005 / 0.016 | 2/4, 2/3 | 0.625 | +0.025 / +0.025 | −5.476 / −5.479 |
| CARROT | Decayed pressure | 0.028 / 0.044 | 3/4, 2/3 | 0.531 | +0.024 / +0.036 | −5.476 / −5.462 |
| POTATO | Five-tick volume | 0.030 / 0.023 | 3/4, 2/3 | 0.469 | +0.026 / +0.031 | −4.474 / −4.430 |
| POTATO | Decayed pressure | 0.025 / 0.025 | 3/4, 2/3 | 0.469 | +0.023 / −0.001 | −4.489 / −4.480 |
| BROCCOLI | Five-tick volume | 0.149 / 0.251 | 2/4, 2/3 | 0.531 | +0.016 / +0.037 | −6.464 / −6.501 |
| BROCCOLI | Decayed pressure | 0.007 / 0.040 | 2/4, 2/3 | 0.625 | +0.008 / +0.012 | −6.469 / −6.512 |

| Crop and flow | Day 30 | Day 31 | Day 32 | Day 33 | Day 34 | Day 35 | Day 36 |
|---|---:|---:|---:|---:|---:|---:|---:|
| CARROT, five-tick volume | +0.015% | −0.070% | −0.001% | +0.095% | +0.022% | +0.053% | −0.025% |
| CARROT, decayed pressure | +0.111% | +0.007% | −0.057% | +0.057% | +0.023% | +0.138% | −0.023% |
| POTATO, five-tick volume | +0.067% | +0.042% | −0.057% | +0.065% | −0.010% | +0.045% | +0.035% |
| POTATO, decayed pressure | +0.004% | +0.018% | −0.0001% | +0.077% | −0.029% | +0.071% | +0.035% |
| BROCCOLI, five-tick volume | +0.090% | +0.654% | −0.067% | −0.159% | +0.485% | +0.266% | −0.062% |
| BROCCOLI, decayed pressure | +0.061% | +0.162% | −0.017% | −0.170% | −0.018% | +0.073% | +0.079% |

The augmented models beat zero-change in MSE in both blocks. All except BROCCOLI decayed pressure beat their own 500-tick lag placebo in both blocks. Both BROCCOLI signals slightly worsened mean absolute error against the controls. For BROCCOLI five-tick volume, only 39–53 of 95 clock episodes on each day improved MSE. On day 34 one 100-tick episode contributed 34.9% of the sum of the absolute episode contributions. This dispersion limits what the small average improvement tells us about another day.

## What was available at each decision

- An anonymous trade above or below the public midpoint one tick before its source was treated as buying or selling. Ties contributed zero signed volume. The archive contained 20,968 basket prints in days 22–36, including 225 midpoint ties and three prints without a prior-daytime reference. Those three could not be signed. There were no explicit SUBMISSION records among the four products. A trader's own anonymous prints could still appear in public data. [Source audit](results/component-audit.csv)
- At decision tick *t*, Q5 sums signed basket volume at ticks *t*−5 through *t*−1. H20 divides the half-life-five weighted signed volume by all correspondingly weighted public units in the prior 20 ticks, including ties in the denominator. An empty denominator yields zero. A missing source/reference book invalidates the window. The five-tick volume gave a direction on 5,939 of 13,258 evaluation anchors per crop (44.8%). The decayed signal did so on 12,078 (91.1%).
- Each crop's controls use its own current spread, midpoint minus EMA20, five-tick midpoint change, and five preceding ticks' signed flow. Other inputs use the lagged basket five-tick midpoint change and both other crops' five-tick midpoint changes and flows, all ending by *t*−1. They account for some shared moves. A second model receives the same basket feature 500 additional ticks in arrears, fitted on that lag during training. Mean within-day lag-500 training correlations were −0.011 for Q5 and −0.023 for H20, below the 0.10 magnitude gate for a day-swap diagnostic. [Training checks](results/component-acf.csv) · [Fitted slopes and scaling](results/component-models.csv)
- Each model used identical rows, 1,894 five-tick anchors per day. The first eligible tick was 525. The lagged 20-tick window at tick 520 would have needed a pre-open price to sign source tick zero. The train-only ridge fit used 15,152 anchors per crop on days 22–29, with each day weighted equally. All features were centered and scaled with training weights. The intercept was unpenalized and the ridge penalty was 0.01. One fit per crop and feature was kept through both later blocks.
- For the crossing comparison, a positive fitted raw-unit flow slope times the raw basket feature indicated a long entry at the crop ask and exit at its bid five ticks later. A negative value used the reverse pair. Both leg prices came from the same crop and day. This is an estimate at a displayed one-unit price, before carry, latency or impact. It does not establish passive fills, future independence or a causal relationship. All historical outcomes are offline. No live submission occurred for this experiment.

## Reproduction and review

**Author** — Codex component-study agent. Implementation freeze [e5c79c0](https://github.com/Mianmalol/ascend-harvest/commit/e5c79c0), on base `842e86e`. The lead froze the [reviewed protocol](https://github.com/Mianmalol/ascend-harvest/commit/ef6cae2) before scoring. The code verifies the [historical archive](../../../../README.md) by SHA-256. From the repository root, run the command with Python 3.11+, NumPy and pandas. It writes five CSVs in the output directory.

```sh
python3 research/hypotheses/crop-forecasts/basket-flow/component.py data/raw/ascend_algo_round_3_data.zip --out /tmp/harvest-component-reproduction
```

**Reviewer question.** Can you reproduce BROCCOLI's five-tick-volume baseline, augmented and lag-placebo MSE for day 34 on 1,894 anchors from an independent timestamp join? If results diverge, check that print prices use the midpoint exactly one tick before their source and that the lagged 20-tick signal shares the Q5 model's eligible anchors.
