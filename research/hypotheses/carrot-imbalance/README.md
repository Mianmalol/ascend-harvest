# Does carrot order-book imbalance pay for crossing the spread?

**Status:** The five-tick crossing rule failed on both sides in exploration. The lead reran the non-overlap check. [Issue 1](https://github.com/Mianmalol/ascend-harvest/issues/1)

**Hypothesis.** When CARROT has at least three times as much size at its best bid as at its best ask, buying one unit at the ask and selling five ticks later at the bid has positive average proceeds before carry. Test the reverse trade after strong sell-side imbalance.

**Proposed split.** Explore on days 22–29, validate on 30–33 and reserve 34–36 for a final evaluation after freezing the rule.

**First comparison.** On complete, two-sided books, compare the five-tick midpoint change and the executable one-unit proceeds by imbalance group and day. Use the same horizons for roughly balanced books. Report counts, spreads and results by side. The next step for a candidate signal is an official backtest against a strategy with that signal disabled.

**First handoff.** The implementer should leave a command and a small daily results table here. The reviewer should check whether overlapping five-tick trades or a few unusual periods account for the result, then repeat the test using non-overlapping entries. A positive midpoint move alone does not establish profitable trading.

### Exploration protocol, fixed before measuring outcomes

Use CARROT spot books on days 22–29 only. A best-bid size at least three times the best-ask size signals a buy. The reciprocal signals a sell. The balanced control has a bid-to-ask size ratio from 0.8 to 1.25 inclusive and is scored in both directions. Use a complete, positive-size top of book at the entry and exactly five exchange ticks later within the same day. Report the signed midpoint change, entry spread, and one-unit proceeds from crossing at both ends. Each eligible entry counts once in its group. A side advances if its pooled mean proceeds are strictly positive and exceed its same-direction balanced control. Report daily means to show whether any effect persists across days. The official replay would test whether a qualifying signal improves scored P&L when position limits, queue priority and carry apply.

### Exploration results

Both signals anticipated a small midpoint move in their direction on all eight days. Crossing the spread twice lost an average of 5.32 per buy signal and 5.38 per sell signal before carry. Each side beat its balanced control in the pooled comparison, but both lost money on every day. Retire this five-tick crossing rule at exploration. This rule stopped before validation. The separate passive-quote study used days 30–33 for validation and ran its selected starter on days 34–36. [Passive-quote results](passive-quotes/decision.md)

The table reports mean entry spread, signed midpoint change and one-unit round-trip proceeds in price units. Buy proceeds equal the exit bid minus the entry ask. Sell proceeds equal the entry bid minus the exit ask. Pooled means weight each eligible entry equally.

| Day | Buy N | Spread | Mid Δ | Proceeds | Sell N | Spread | Mid Δ | Proceeds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 22 | 136 | 5.88 | +0.49 | −5.13 | 114 | 5.91 | +0.17 | −5.47 |
| 23 | 115 | 5.96 | +0.55 | −5.24 | 123 | 5.89 | +0.39 | −5.33 |
| 24 | 153 | 5.91 | +0.47 | −5.21 | 137 | 6.07 | +0.30 | −5.47 |
| 25 | 123 | 5.93 | +0.52 | −5.13 | 130 | 5.98 | +0.10 | −5.60 |
| 26 | 134 | 5.78 | +0.25 | −5.37 | 146 | 6.02 | +0.18 | −5.57 |
| 27 | 119 | 6.06 | +0.37 | −5.46 | 128 | 5.99 | +0.65 | −5.09 |
| 28 | 153 | 5.93 | +0.13 | −5.59 | 142 | 5.90 | +0.63 | −5.14 |
| 29 | 129 | 5.86 | +0.35 | −5.36 | 139 | 5.90 | +0.30 | −5.37 |
| **Pooled** | **1,062** | **5.91** | **+0.38** | **−5.32** | **1,059** | **5.96** | **+0.34** | **−5.38** |

The balanced control scores both directions on the same books. Its sell-side midpoint change is the negative of its buy-side change.

| Day | Balanced N per side | Spread | Buy mid Δ | Buy proceeds | Sell proceeds |
|---|---:|---:|---:|---:|---:|
| 22 | 3,682 | 5.48 | −0.02 | −5.52 | −5.49 |
| 23 | 3,708 | 5.52 | +0.09 | −5.43 | −5.61 |
| 24 | 3,617 | 5.50 | +0.02 | −5.49 | −5.54 |
| 25 | 3,610 | 5.45 | −0.04 | −5.51 | −5.44 |
| 26 | 3,601 | 5.46 | −0.04 | −5.51 | −5.43 |
| 27 | 3,601 | 5.48 | −0.03 | −5.51 | −5.46 |
| 28 | 3,637 | 5.49 | −0.14 | −5.63 | −5.36 |
| 29 | 3,637 | 5.47 | +0.06 | −5.43 | −5.54 |
| **Pooled** | **29,093** | **5.48** | **−0.01** | **−5.50** | **−5.48** |

### Implementation handoff

Codex implemented the comparison on repository base `5b544fd`, with tested script Git blob `19980c0f4e963648b8a8d07a85dbfe0aeca00dee`. Run from the repository root with Python 3 and the initial ZIP whose SHA-256 is in the README.

```sh
python3 research/hypotheses/carrot-imbalance/carrot_imbalance.py data/raw/ascend_algo_round_3_data.zip
```

Each day had 10,000 distinct, complete CARROT books at timestamps 0, 100, …, 999900 and 9,995 eligible pairs separated by exactly 500 timestamp units. Five trailing entries per day have no same-day exit. Overlapping entries can share price movements. The paired quotes assume fills against displayed one-unit liquidity, omit interest and storage, and do not account for a player's orders changing subsequent books. These numbers describe entry opportunities, not scored portfolio returns.

**Reviewer question.** Does the negative mean on each side persist across the eight days after discarding overlapping entries? Rerun the command with `--non-overlapping`, which allows a new entry at the previous exit tick and samples each group separately. If a few periods appear influential, break the day into consecutive 1,000-tick blocks and recompute after leaving each block out.

**Lead check, December 5.** Running the supplied script with `--non-overlapping` gave 928 buy entries averaging −5.3362 and 943 sell entries averaging −5.4136. The pooled loss survives this sensitivity check. This rerun used the implementer's code.
