# Twenty-tick spot fair value

Two historical charts give context for the forecast. One shows the distribution of one-tick crop returns and the other measures price moves around the start of wet weather. [Spot returns](../../plots/spot-returns/README.md) · [Weather and crop prices](../../plots/weather/README.md)

None of the nine crop/model comparisons passed the frozen 2% error-reduction threshold on days 30–33. Using the most recent midpoint made a much larger difference than fitting a forecast. Its mean squared error was 10.55 for CARROT, 11.03 for POTATO and 17.43 for BROCCOLI. The starter's unadjusted EMA20 had errors of 15.01, 15.38 and 24.39 respectively. This compares forecast centers before inventory adjustments. The official replays evaluate the orders those centers produce.

The most consistent incremental signal was the other two crops' earlier returns for POTATO. They improved its own-history model on all seven evaluation days. The improvement was 0.85% on the four score days and 0.81% on the three consistency days. Of the 1,976 score anchors, the predicted sign was right 996 times, wrong 864 times and the midpoint finished unchanged 116 times. The average signed movement was +0.258 price units for a round-trip spread cost of 4.532. CARROT weather improved all four score days by 0.32% on average as measured by the ratio of equal-day errors, then lost 0.44% on the consistency block.

## Results by crop

Positive percentages mean lower squared forecast error. For own history, the reference forecasts zero change. For extensions, the reference is the fitted own-history model on identical rows. Parentheses count days with lower mean squared error than that reference. The last three columns use score days and price units per unit traded.

| Crop | Forecast | 30–33 gain vs reference (wins) | 30–33 gain vs midpoint | 34–36 gain vs reference (wins) | 34–36 gain vs midpoint | Signed mid move | Both spreads¹ | Round trip |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| CARROT | Own history | +0.349% (3/4) | +0.349% | +0.018% (2/3) | +0.018% | +0.170 | 5.488 | −5.318 |
| CARROT | + Weather | +0.321% (4/4) | +0.669% | −0.436% (1/3) | −0.418% | +0.185 | 5.488 | −5.303 |
| CARROT | + Peer returns | −0.223% (1/4) | +0.126% | +0.137% (3/3) | +0.154% | +0.157 | 5.488 | −5.331 |
| POTATO | Own history | +0.358% (2/4) | +0.358% | +0.691% (2/3) | +0.691% | +0.228 | 4.532 | −4.304 |
| POTATO | + Weather | +0.049% (3/4) | +0.407% | −0.009% (2/3) | +0.682% | +0.238 | 4.532 | −4.294 |
| POTATO | + Peer returns | +0.849% (4/4) | +1.204% | +0.809% (3/3) | +1.494% | +0.258 | 4.532 | −4.275 |
| BROCCOLI | Own history | +0.261% (2/4) | +0.261% | −0.297% (1/3) | −0.297% | +0.034 | 6.551 | −6.517 |
| BROCCOLI | + Weather | −0.221% (1/4) | +0.040% | −0.058% (1/3) | −0.355% | −0.021 | 6.551 | −6.572 |
| BROCCOLI | + Peer returns | −0.121% (1/4) | +0.140% | −0.128% (0/3) | −0.425% | +0.008 | 6.551 | −6.543 |

¹ One unit at the displayed price, bought at the entry ask and sold at the exit bid for a positive forecast, with the reverse for a negative one. The cost is half the entry spread plus half the exit spread. Figures omit carry, impact and latency. The calculation does not observe passive fills. Component rounding can change the displayed difference by 0.001.

## Specification and coverage

- Predict the difference between a crop's current midpoint and its midpoint 20 exchange ticks later (target = later minus current). Sample ticks 100, 120, …, 9960 separately within each day. All 494 eligible anchors had positive-size, two-sided books and complete inputs in every comparison. Every crop/model had 3,952 training anchors, 1,976 score anchors and 1,482 consistency anchors. Missing-input coverage differences were zero.
- The own-history features are current midpoint minus the starter EMA20 and trailing 20- and 100-tick midpoint changes in price units. EMA20 starts at the first valid midpoint each day and uses the starter's weight of 1/20. The weather extension adds published sunshine, rainfall and soil moisture minus their respective means over t−100 through t−1, plus published pest severity (none=0, low=1, high=2). The peer extension adds each of the other two crops' midpoint at t−1 divided by its midpoint at t−21, minus one. These are two separate extensions.
- Each crop and family has a separate ridge fit on days 22–29. Each training day gets equal total weight. Scale features by weighted training means and standard deviations. Minimize weighted mean squared forecast error plus 0.01 times the sum of squared standardized coefficients, with an unpenalized intercept. Keep the training fit fixed for both evaluation blocks. For each block and baseline, the reported gain is one minus the ratio of the model's mean daily MSE to the baseline's mean daily MSE. For absolute forecast error and daily direction counts, see the [daily measurements](results/spot-daily.csv).
- The gate also requires beating the comparison model on at least three of four score days and beating the current midpoint. All score and consistency days were previously used in the wider research program. Nine comparisons, few days, and possible persistence across neighboring 20-tick moves limit inference. The findings apply to these features and horizon.

## Reproduction and review

Codex spot researcher, tested against protocol revision `8ad12ce`. The [script](spot.py) verifies the input archive checksum. Its SHA-256 is `2080c606b1fa93c7613b4f58bafed20d713c3eeb6c1b67c54ada7f7a2aa8d47d`. Tested with Python 3.13, pandas 2.3.3 and NumPy 2.3.5.

```sh
python3 research/hypotheses/crop-forecasts/spot.py data/raw/ascend_algo_round_3_data.zip --daily /tmp/spot-daily.csv
```

Reviewer question: can an independent fit using strictly lagged peer crops reproduce the POTATO score gains and the drop from a +0.258 signed move to a −4.275 round trip? Check t−1 and t−21 as the peer endpoints and use entry and exit half-spreads.
