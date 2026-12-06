# Do crop midpoints move like a smooth random walk?

![Empirical one-tick spot return distributions versus a smooth Gaussian reference. All three crops show a step at zero, with unchanged midpoints on 23 to 27 percent of ticks.](spot-returns.png)

**Expected under the benchmark.** Under a simple constant-volatility geometric Brownian motion, log returns over equal time intervals are Gaussian. A uniform reference would apply to the percentiles assigned by a correctly specified continuous return model. Here we plot the returns themselves, assume zero one-tick drift and fit one volatility per crop and day. A continuous Gaussian return has zero probability of being exactly zero. The exchange publishes bid and ask prices on a discrete grid, which can leave their midpoint unchanged for multiple ticks.

**Observed.** The vertical step at zero is the share of ticks on which the midpoint stayed still. Each crop contributed 9,999 adjacent pairs on each of eight days. [Counts and volatility by day](spot-returns-daily.csv)

| Spot crop | Unchanged midpoints / pairs | Share | Lowest–highest daily share |
|---|---:|---:|---:|
| CARROT | 19,206 / 79,992 | 24.0% | 23.2–25.2% |
| POTATO | 18,707 / 79,992 | 23.4% | 22.8–24.3% |
| BROCCOLI | 21,938 / 79,992 | 27.4% | 26.8–28.1% |

**Interpretation.** All three depart from the smooth reference at one tick. Integer price quotes put their midpoint on a half-unit grid. Order-book volumes can also change while the best prices stay put. These mechanisms can produce exact ties even if the underlying fair value moves continuously. A tie alone gives no direction for the next move.

**Next test.** Round a simulated continuous price path to the same half-unit midpoint grid and compare its zero-return frequency with the observations. Repeat at 5 and 20 ticks on a nonoverlapping grid within each day. Try previous-day volatility on a separate historical block to preserve changes in volatility across days. A trading test would need an observable predictor of a subsequent move, an order rule and a comparison after the spread.

### Reproduce

Codex used the eight development days 22–29 from the frozen Round 3 archive. For each pair of adjacent valid books, the return is the natural log of the current midpoint divided by the prior midpoint. The horizontal axis divides that return by its crop-day root-mean-square return. The curve for each crop pools its eight standardized days. The plot shows the central ±3 on this scale and uses all observations for the cumulative percentages. Full-day scaling removes differences in overall volatility between days and uses observations from later in the day. A live feature would need a scale known at the time of the quote. [Archive and checksum](../../../README.md#market-history) · [Spot study and book filters](../../hypotheses/crop-forecasts/spot.md)

From the repository root, with Python 3.11+, pandas, NumPy and Matplotlib installed:

```sh
python3 research/plots/spot-returns/plot.py data/raw/ascend_algo_round_3_data.zip --out-dir /tmp/harvest-spot-returns
```

The command writes the PNG and daily CSV. For a separate arithmetic check, count successive equal bid-plus-ask values directly in the raw books, by crop and day. That calculation reproduced all 24 unchanged counts and all pair counts.
