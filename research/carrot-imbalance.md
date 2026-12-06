# Does carrot order-book imbalance pay for crossing the spread?

**Status:** Proposed. No experiment or backtest has run.

**Hypothesis.** When CARROT has at least three times as much size at its best bid as at its best ask, buying one unit at the ask and selling five ticks later at the bid has positive average proceeds before carry. Test the reverse trade after strong sell-side imbalance.

**Proposed split.** Explore on days 22–29, validate on 30–33 and reserve 34–36 for a final evaluation after freezing the rule.

**First comparison.** On complete, two-sided books, compare the five-tick midpoint change and the executable one-unit proceeds by imbalance group and day. Use the same horizons for roughly balanced books. Report counts, spreads and results by side. The next step for a candidate signal is an official backtest against a strategy with that signal disabled.

**First handoff.** The implementer should leave a command and a small daily results table here. The reviewer should check whether overlapping five-tick trades or a few unusual periods account for the result, then repeat the test using non-overlapping entries. A positive midpoint move alone does not establish profitable trading.
