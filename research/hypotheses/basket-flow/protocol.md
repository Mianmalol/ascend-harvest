# Basket flow in quotes and crop prices

Frozen after Claude Code's pre-experiment review and before either study was scored. Base revision `842e86e`, input archive and data provenance in the [repository overview](../../../README.md). [Issue 5](https://github.com/Mianmalol/ascend-harvest/issues/5).

## Shared timing

Within each day, sign each anonymous public print by price minus the public midpoint one tick **before its source timestamp**. Multiply by positive fill quantity. A midpoint tie contributes zero signed volume. The stricter timestamp makes the decision reproducible even if publication order within a timestamp is unknown. It differs from the exploratory same-stamp signing rule. Only flow from completed source ticks may inform a decision. No day wraps. Exclude explicit SUBMISSION fills, use market_trades separately from own_trades, and acknowledge that anonymous self-overlap cannot be independently detected. On replay, ingest the first received batch for each source stamp with its internal multiplicities intact. Ignore subsequent repeats, future and expired prints. Missing source reference means no sign assigned.

## Official basket replays

Control is the previously selected faster-center strategy with the same tape observer installed. Change VEGGIE_BASKET quotes only. Keep baseline quantity, position, rounding and spread rules. Net buy flow raises quotes. Net sell flow lowers quotes. At zero flow use the control. From the preceding five source ticks test:

| Priority | Mechanism | Price change |
|---|---|---|
| A | Shift both quotes | Bid and ask move one price unit together with net flow. |
| B | Move the exposed side | On buy pressure raise only the ask. On sell pressure lower only the bid. This applies at every inventory level. |
| C | Require repeated pressure | Apply A only when at least two distinct ticks have the same nonzero net sign and none have the opposite sign. |

Clamp to stay passive after adjustment. Count effective order changes against the unshifted orders the same trader would post **at that tick's own inventory**. An eligible day requires at least 20 such ticks. An ineligible day and a tie count as non-wins. First run all arms on all seven days, with a repeat for each arm on day 30 as a deterministic check and cross-check seven control totals with the prior uninstrumented run. If parity or determinism fails, diagnose before using results. Record average and maximum CPU, telemetry/state size where accessible, basket volume, fills, end and peak inventory, time at limits, spread capture, inventory price movement and residual versus official close. Exact fill model and seed are unavailable.

Score all alternatives against the same control in advance-set order A, B, C. Shortlist only the first arm with positive total portfolio **and** basket increments in each block, basket day wins on at least 3/4 of days 30–33 and 2/3 of 34–36, and positive pooled basket gain after removing its best day. Report every arm even on failure. Use the official closing P&L. Do not credit an advantage confined to closing inventory as a spread-capture improvement. Additional reverse/lagged quoting arms are deferred. A profitable basket quote can depend on basket-specific fill selection without predicting any individual crop.

## Five-tick crop forecasts

At nonoverlapping five-tick anchors, predict the next five-tick midpoint change separately for CARROT, POTATO and BROCCOLI. Each has two fixed extensions to a controls-only ridge model. Q5 is total signed volume in the prior five ticks. H20 is signed over total absolute volume across 20 prior ticks with five-tick half-life and a zero value for an empty denominator. Controls include the crop's current spread, midpoint gap from EMA20, recent own return/flow, lagged basket return and the two peers' lagged returns/flows. Use identical rows across candidates, controls, zero-change and a 500-extra-tick lag placebo. Fit on 22–29, with training-only feature scaling, equal-weight training days, unpenalized intercept and fixed mean-loss ridge of 0.01. Fit placebo on its own training feature, with no cross-day wrap. Report lag-500 autocorrelation on training. If absolute lag correlation exceeds 0.10, add a descriptive day-swap control.

Score the two later blocks untouched by this fit, previously used in other research. Per crop/feature, require at least 2% lower equal-day MSE than controls in both blocks, beat zero and its lag placebo, win against controls on at least 3/4 then 2/3 days, and pass a pooled one-sided whole-day sign-flip check with Holm correction over all six comparisons at 5%. With seven days the minimum raw one-sided probability is 1/128. Reused, possibly dependent days limit inferential meaning. Report MAE, counts and direction from fitted flow slope times raw feature as diagnostics. Approximate a one-unit crossing trade with actual opposite quotes at entry and exit five ticks later. Report signed midpoint and crossing returns separately. No parameter, direction or threshold tuning. No substitution of secondary metrics for a failed primary metric.

## Fresh evidence

These seven evaluation days and the selected baseline have already been seen. Even a passing result is a shortlist. Freeze code and defer forward confirmation to the uninspected days 37–39, examined together after all three exist. For a passing basket arm, require positive paired basket and portfolio sums, wins on at least two eligible days and positive basket sum after deleting its best day. For a passing crop model, retain training parameters and require the same 2% improvement, superiority to both comparators and wins on two of three days. Report all and label failures. Do not select a new winner from these three days. The live submission decision belongs to Marco.

## Claude review and implementation ownership

Claude requested stricter book timing, exclusion of own trades, batch-level deduplication, fixed priority/tie/coverage rules, passive clamping, cost and inventory attribution, common row support and a written forward gate. We adopted those changes. A fixed replicate day per arm and seven prior baseline totals check repeatability within the replay budget. MAE is the robust secondary error metric. We evaluate the basket and crop claims independently because their targets differ. The basket agent owns runnable policies, the component agent owns forecasting, and a separate agent audits fills. The lead maintains the official replay record and the decision.
