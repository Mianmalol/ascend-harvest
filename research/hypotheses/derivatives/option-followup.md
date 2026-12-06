# Does a same-expiry option signal improve the CARROT F45 forecast?

**Supplemental protocol frozen before scoring.** The original training period ended before any future shared an explicit expiry with a listed option pair. CARROT F45 has matching contracts on six later days. Fit once on days 31–33 and assess on 34–36. These are reused historical days from a single crop and maturity. The decision concerns investigation of this signal. A forecast test provides no direct evidence of executable profit. [Original derivative study](curve.md)

**Inputs and estimator.** Use the archived Day 37 ZIP verified by SHA-256. Reuse the original derivative extractor and weighted least-squares estimator unchanged. Both models have an intercept, training-only standardization and equal total weight per training day. The derivative estimator has zero ridge penalty. Each model uses the same training rows and each daily comparison uses the same test rows. Predict the future's price midpoint at t+5 minus its current midpoint on fixed, nonoverlapping five-tick anchors. Own predictors are the midpoint minus its EMA20 and the five- and 20-tick changes. The zero-change forecast supplies the second control.

The extended model adds the median change in C−P from t−6 to t−1 across same-strike CARROT calls and puts with numbered expiry 45. Each leg needs a valid two-sided book and a visible bid or ask price change during the five one-tick transitions ending at each endpoint. Both legs must have valid books together for at least 80% of ticks on each fit day when listed. Contracts must have appeared in training. No forward-fill or maturity substitution. Daily counts include own-eligible anchors, strict common anchors and mean count of fresh matched pairs.

**Decision.** Require more than 2% lower equal-day MSE versus the own-only fit and a strict win on at least two of three evaluation days. Also require lower equal-day MSE than current midpoint and wins against it on at least two days. Use one minus the ratio of the equal-day MSEs for percent improvement. All four criteria must hold. There are no fitted hyperparameters, tuning runs or alternative gates.

**Uncertainty.** Compute the paired difference in squared errors, own minus extended, on each common anchor. Partition each 10,000-tick day into 40 fixed 250-tick blocks. Resample 40 whole blocks with replacement within each of the three dates, preserving pairing, the time order within each block and each date's weight. Within each resampled date average over its usable anchors, then average the three date means equally. Report 2.5th and 97.5th percentiles of 10,000 resamples, NumPy RNG seed 453136. This descriptive interval conditions on these three dates and cannot measure uncertainty across new market regimes. The bootstrap is outside the decision gate.

Codex derivatives researcher owns the test. Shared [derivatives source](curve.py) SHA-256 is `6eff91b85f9d13a616a9a2412f7aaf8de23832bc5506e86b8e51f57bfadd3cd0`. The original data window and decision for the broader market-making study remain in its [protocol](../crop-pricing/protocol.md).

```sh
OPENBLAS_NUM_THREADS=1 python3 research/hypotheses/derivatives/option_followup.py data/raw/ascend_algo_round_3_data.zip
```

**Reviewer question.** On the six predetermined days, can you reproduce the change in equal-day MSE from adding only the option feature and the number of daily wins against the current-midpoint forecast on common rows?
