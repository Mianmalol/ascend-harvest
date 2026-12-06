# Do other markets improve a five-tick futures quote center?

The gallery traces CARROT spot and its F45 future through one session and shows how their price difference changes. [Spot and futures figure](../../plots/derivatives/README.md#spot-and-futures)

Codex derivatives researcher owns this experiment under the [frozen protocol](../crop-pricing/protocol.md) at `8ad12ce`. The test below was specified before fitting. The target is the change in the future's two-sided midpoint from t to t+5, sampled every five ticks within each product and day. Days 22–29 fit the models. Days 30–33 and 34–36 are two already-used evaluation periods.

For each crop fit ordinary least squares with an intercept, pooling active futures by relative availability across expiries and giving each training day equal total weight. Fit each extended and own-history model on exactly the same rows from training and compare on the same scoring rows. Scale features only on those training rows. Use the current midpoint (zero change) as a second benchmark. Own predictors are midpoint minus its EMA20, five-tick change and 20-tick change. Use the starter's recursive EMA with weight 1/20 and initialize it each day.

- **Curve.** Add the spot five-tick return, mean five-tick return among other active futures of the same crop (at least one), and the target futures-minus-spot basis deviation from its trailing EMA20. All cross-product inputs, including the target price in the basis, end at t−1.
- **Options.** Add the median change in call minus put across eligible strikes over the five ticks from t−6 to t−1. Require identical crop, strike and explicitly numbered expiry on both option legs and the target future. A pair must have valid two-sided books on at least 80% of all ticks on each training day when listed. At each endpoint both legs must have a valid book and show at least one bid or ask price change over the preceding five one-tick transitions. No extrapolation to mismatched or unlabelled expiries. Report coverage when a model cannot be fit.
- **Maker OI.** Add the visible signed level and the five-tick change in published maker OI for this future. Differencing resets each day. The current published observation already contains the exchange's two-tick reporting lag.

Report mean squared forecast error (MSE), squared-price units, RMSE relative to the mean quoted spread, nonoverlapping anchor counts, and coverage. Average contract rows within a crop/day, then give each day equal weight; crops are assessed separately. Advancement on days 30–33 requires at least 2% lower equal-day MSE versus own history, a strict improvement on at least three days and lower aggregate MSE than current midpoint. Score days 34–36 without refitting. Midpoint forecasts do not measure queue position, fill probability, adverse selection on actual orders, inventory risk or scored profit.

## Results

Keep the starter's futures quotes for these signals. The curve model won one of the four scoring days for each crop and slightly increased equal-day MSE for all three. Published maker OI also missed the 2% hurdle for every crop. The largest gain over own history on days 34–36 was 0.030%, for the POTATO curve. Each crop had five futures available every day. Both estimable comparisons used 79,800 training rows per crop and all 9,975 eligible rows per crop per scoring day (1,995 nonoverlapping five-tick returns per contract after warm-up).

| Crop | Extension | MSE improvement vs own, 30–33 | Days won | Improvement vs current mid, 30–33 | Mean spread | Model RMSE / spread | MSE improvement vs own, 34–36 |
|---|---|---:|---:|---:|---:|---:|---:|
| CARROT | Curve | −0.017% | 1/4 | +0.131% | 6.15 | 0.475 | −0.001% |
| POTATO | Curve | −0.007% | 1/4 | +0.385% | 5.13 | 0.368 | +0.030% |
| BROCCOLI | Curve | −0.024% | 1/4 | +0.473% | 6.71 | 0.436 | −0.011% |
| CARROT | Maker OI | −0.004% | 2/4 | +0.144% | 6.15 | 0.475 | −0.001% |
| POTATO | Maker OI | +0.002% | 2/4 | +0.395% | 5.13 | 0.368 | +0.004% |
| BROCCOLI | Maker OI | −0.012% | 1/4 | +0.486% | 6.71 | 0.436 | −0.005% |

Per-day figures below are relative MSE improvements over own history in percent. Positive values mean lower forecast error. The [daily results](results/curve-daily.csv) also give MSEs for both benchmarks, common-row counts, spread and contract counts. The [stage summary](results/curve-summary.csv) gives the full-precision comparisons rounded to nine significant digits.

| Crop | Extension | Day 30 | 31 | 32 | 33 | 34 | 35 | 36 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| CARROT | Curve | −0.031 | −0.103 | −0.010 | +0.140 | +0.042 | −0.024 | −0.034 |
| POTATO | Curve | −0.014 | −0.053 | −0.027 | +0.081 | +0.006 | +0.106 | −0.049 |
| BROCCOLI | Curve | −0.013 | +0.003 | −0.062 | −0.028 | −0.041 | +0.004 | +0.013 |
| CARROT | Maker OI | +0.001 | −0.004 | −0.014 | +0.004 | −0.005 | −0.001 | +0.005 |
| POTATO | Maker OI | −0.014 | +0.011 | −0.005 | +0.006 | +0.004 | +0.008 | −0.002 |
| BROCCOLI | Maker OI | −0.027 | −0.015 | −0.017 | +0.004 | +0.000 | −0.017 | +0.000 |

**Option-implied changes could not be evaluated.** All 23 explicit same-strike pairs passed the training-day two-sided book filter, but zero training futures had the corresponding expiry. CARROT F45 first appeared on day 31, POTATO F49 on day 35, and BROCCOLI F53 had no match. After the freshness and history filters, CARROT supplied 0 / 1,795 / 1,766 / 1,796 common rows on days 30–33, then 1,709 / 1,736 / 1,665 on 34–36. POTATO supplied 1,263 and 1,190 on days 35 and 36, respectively. All other crop-days had zero matches. Using these rows to fit a model would consume the evaluation window. The option-price signal remains untested. [Matched contracts by day](results/curve-expiries.csv) · [Book and price-change coverage by strike](results/curve-option-pairs.csv)

**Interpretation and limits.** The curve and OI tests cover a linear five-tick forecast. Gains over current mid in this sample came predominantly from the future's own prices. Same-crop futures share shocks, so five contracts within a tick do not give five independent day-level tests. The public option data record best prices. A fresh quantity update or same-price quote replacement can leave both prices unchanged. Changes in the applicable discount factor could also move call-minus-put prices independently of the forward. Reused days, shared crop factors and overlapping decision contexts across models limit inference. This experiment made no derivative replay or live submission.

**Reproduction.** Run the following from the project root using Python with NumPy and pandas. The measured run used NumPy 2.3.5 and pandas 2.3.3, the archive with SHA-256 `dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04`, and the protocol at `8ad12ce`.

```sh
OPENBLAS_NUM_THREADS=1 python3 research/hypotheses/derivatives/curve.py data/raw/ascend_algo_round_3_data.zip --out research/hypotheses/derivatives/results
```

**Question for the reviewer.** Independently reconstruct the CARROT F45 expiry matches and the day-31 expiry-filtered anchor count. Do you find 1,795 rows when both option legs must exhibit a price change in the five ticks leading into each of the two option endpoints and the futures own-history features are available?
